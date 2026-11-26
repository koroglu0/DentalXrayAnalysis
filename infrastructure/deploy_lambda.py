"""
Backend'i AWS Lambda'ya (container imajı + Lambda Web Adapter) dağıtır. Tekrar çalıştırılabilir.

Yaptıkları:
  1. ECR deposu (son 3 imaj tutulur) + docker build/push
  2. IAM yürütme rolü (DentalAI-Backend politikası + CloudWatch log yetkisi)
  3. Lambda fonksiyonu (ortam değişkenleri backend/.env'den; AWS anahtarları aktarılmaz)
  4. Herkese açık Function URL (yetkilendirmeyi Flask/JWT yapar)
  5. Log saklama süresi ve aylık bütçe alarmı (--budget-email verilirse)

Örnek:
  python infrastructure/deploy_lambda.py --profile dental-admin \
      --cors-origin http://localhost:5173 --budget-email a@example.com --budget-email b@example.com
"""
import argparse
import base64
import json
import os
import secrets
import subprocess
import sys
import time

import boto3
from botocore.exceptions import ClientError
from dotenv import dotenv_values

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, 'backend')

# backend/.env'den Lambda'ya aktarılacak değişkenler (AWS_* anahtarları Lambda'da rolden gelir)
PASS_THROUGH = [
    'DYNAMODB_ENDPOINT', 'USE_COGNITO', 'COGNITO_REGION', 'COGNITO_USER_POOL_ID',
    'COGNITO_APP_CLIENT_ID', 'COGNITO_DOMAIN', 'S3_BUCKET_NAME', 'GEMINI_API_KEY',
    'GEMINI_MODELS', 'GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET', 'ADMIN_INVITE_CODE',
]


def log(msg):
    print(f'• {msg}', flush=True)


def run(cmd, **kw):
    log(' '.join(cmd))
    subprocess.run(cmd, check=True, **kw)


def ensure_ecr(ecr, repo):
    try:
        uri = ecr.describe_repositories(repositoryNames=[repo])['repositories'][0]['repositoryUri']
    except ecr.exceptions.RepositoryNotFoundException:
        uri = ecr.create_repository(
            repositoryName=repo,
            imageTagMutability='MUTABLE',
            encryptionConfiguration={'encryptionType': 'AES256'},
        )['repository']['repositoryUri']
        log(f'ECR deposu oluşturuldu: {uri}')
    ecr.put_lifecycle_policy(repositoryName=repo, lifecyclePolicyText=json.dumps({'rules': [{
        'rulePriority': 1,
        'description': 'Depolama ücretini düşük tutmak için son 3 imajı sakla',
        'selection': {'tagStatus': 'any', 'countType': 'imageCountMoreThan', 'countNumber': 3},
        'action': {'type': 'expire'},
    }]}))
    return uri


def build_and_push(ecr, uri, skip_build):
    tag = time.strftime('%Y%m%d-%H%M%S')
    if not skip_build:
        run(['docker', 'build', '--platform', 'linux/amd64', '--provenance=false',
             '-f', 'Dockerfile.lambda', '-t', 'dental-ai-backend:latest', '.'], cwd=BACKEND)
    auth = ecr.get_authorization_token()['authorizationData'][0]
    user, password = base64.b64decode(auth['authorizationToken']).decode().split(':', 1)
    log('docker login (ECR)')
    subprocess.run(['docker', 'login', '--username', user, '--password-stdin', auth['proxyEndpoint']],
                   input=password.encode(), check=True, capture_output=True)
    run(['docker', 'tag', 'dental-ai-backend:latest', f'{uri}:{tag}'])
    # Büyük katmanlar bağlantı kopmasına takılabilir; yüklenen katmanlar tekrar gönderilmez
    for attempt in range(1, 6):
        try:
            run(['docker', 'push', f'{uri}:{tag}'])
            break
        except subprocess.CalledProcessError:
            if attempt == 5:
                raise
            log(f'push başarısız, yeniden deneniyor ({attempt}/5)')
            time.sleep(5)
    digest = ecr.describe_images(repositoryName=uri.split('/', 1)[1],
                                 imageIds=[{'imageTag': tag}])['imageDetails'][0]['imageDigest']
    return f'{uri}@{digest}'


def ensure_role(iam, account, region, role_name):
    trust = {'Version': '2012-10-17', 'Statement': [{
        'Effect': 'Allow',
        'Principal': {'Service': 'lambda.amazonaws.com'},
        'Action': 'sts:AssumeRole',
        'Condition': {'StringEquals': {'aws:SourceAccount': account}},
    }]}
    created = False
    try:
        arn = iam.get_role(RoleName=role_name)['Role']['Arn']
    except iam.exceptions.NoSuchEntityException:
        arn = iam.create_role(RoleName=role_name, AssumeRolePolicyDocument=json.dumps(trust),
                              Description='Dental AI backend Lambda yurutme rolu')['Role']['Arn']
        created = True
        log(f'IAM rolü oluşturuldu: {role_name}')
    for policy in (f'arn:aws:iam::{account}:policy/DentalAI-Backend',
                   'arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'):
        iam.attach_role_policy(RoleName=role_name, PolicyArn=policy)
    if created:
        time.sleep(12)  # IAM yayılımı
    return arn


def build_env(lam, function, cors_origins):
    env_file = dotenv_values(os.path.join(BACKEND, '.env'))
    env = {k: env_file[k] for k in PASS_THROUGH if env_file.get(k)}
    existing = {}
    try:
        existing = lam.get_function_configuration(FunctionName=function).get('Environment', {}).get('Variables', {})
    except lam.exceptions.ResourceNotFoundException:
        pass
    # Mevcut SECRET_KEY korunur; yoksa yenisi üretilir (yereldeki anahtar kullanılmaz)
    env['SECRET_KEY'] = existing.get('SECRET_KEY') or secrets.token_hex(32)
    env['FLASK_ENV'] = 'production'
    env['CORS_ORIGINS'] = ','.join(cors_origins)
    return env


def wait_ready(lam, function):
    for _ in range(90):
        cfg = lam.get_function_configuration(FunctionName=function)
        if cfg['State'] == 'Active' and cfg.get('LastUpdateStatus') in (None, 'Successful'):
            return cfg
        if cfg['State'] == 'Failed' or cfg.get('LastUpdateStatus') == 'Failed':
            sys.exit(f"Lambda hatası: {cfg.get('StateReason') or cfg.get('LastUpdateStatusReason')}")
        time.sleep(5)
    sys.exit('Lambda hazır olmadı (zaman aşımı)')


def ensure_function(lam, function, image_uri, role_arn, env, memory, timeout):
    common = dict(Role=role_arn, Timeout=timeout, MemorySize=memory,
                  Environment={'Variables': env}, Description='Dental AI Flask backend')
    try:
        lam.get_function(FunctionName=function)
        exists = True
    except lam.exceptions.ResourceNotFoundException:
        exists = False

    if not exists:
        for attempt in range(6):
            try:
                lam.create_function(FunctionName=function, PackageType='Image', Code={'ImageUri': image_uri},
                                    Architectures=['x86_64'], **common)
                break
            except ClientError as e:
                if 'cannot be assumed' in str(e) and attempt < 5:
                    time.sleep(10)
                    continue
                raise
        log(f'Lambda oluşturuldu: {function}')
    else:
        wait_ready(lam, function)
        lam.update_function_configuration(FunctionName=function, **common)
        wait_ready(lam, function)
        lam.update_function_code(FunctionName=function, ImageUri=image_uri)
        log(f'Lambda güncellendi: {function}')
    wait_ready(lam, function)


def ensure_url(lam, function):
    try:
        url = lam.get_function_url_config(FunctionName=function)['FunctionUrl']
    except lam.exceptions.ResourceNotFoundException:
        url = lam.create_function_url_config(FunctionName=function, AuthType='NONE',
                                             InvokeMode='BUFFERED')['FunctionUrl']
        log('Function URL oluşturuldu')
    perms = [
        dict(StatementId='PublicFunctionUrl', Action='lambda:InvokeFunctionUrl', Principal='*',
             FunctionUrlAuthType='NONE'),
        dict(StatementId='PublicFunctionUrlInvoke', Action='lambda:InvokeFunction', Principal='*',
             InvokedViaFunctionUrl=True),
    ]
    for p in perms:
        try:
            lam.add_permission(FunctionName=function, **p)
        except lam.exceptions.ResourceConflictException:
            pass
        except Exception as e:  # eski botocore InvokedViaFunctionUrl'u tanımayabilir
            log(f"Uyarı: izin eklenemedi ({p['StatementId']}): {e}")
    return url.rstrip('/')


def ensure_log_retention(logs, function, days=14):
    name = f'/aws/lambda/{function}'
    try:
        logs.create_log_group(logGroupName=name)
    except logs.exceptions.ResourceAlreadyExistsException:
        pass
    logs.put_retention_policy(logGroupName=name, retentionInDays=days)


def ensure_budget(budgets, account, emails, amount):
    name = 'DentalAI-Monthly'
    budget = {
        'BudgetName': name,
        'BudgetLimit': {'Amount': str(amount), 'Unit': 'USD'},
        'TimeUnit': 'MONTHLY',
        'BudgetType': 'COST',
        # Krediler hariç: kredi bitmeden de gerçek harcama artışı fark edilsin
        'CostTypes': {'IncludeCredit': False, 'IncludeRefund': False},
    }
    notifications = [
        {'Notification': {'NotificationType': t, 'ComparisonOperator': 'GREATER_THAN',
                          'Threshold': 100.0, 'ThresholdType': 'PERCENTAGE'},
         'Subscribers': [{'SubscriptionType': 'EMAIL', 'Address': e} for e in emails]}
        for t in ('ACTUAL', 'FORECASTED')
    ]
    try:
        budgets.create_budget(AccountId=account, Budget=budget, NotificationsWithSubscribers=notifications)
        log(f"Bütçe alarmı kuruldu: aylık {amount} $ ({', '.join(emails)})")
    except budgets.exceptions.DuplicateRecordException:
        budgets.update_budget(AccountId=account, NewBudget=budget)
        log('Bütçe zaten var, limit güncellendi')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--profile')
    ap.add_argument('--region', default='eu-north-1')
    ap.add_argument('--function', default='dental-ai-backend')
    ap.add_argument('--repo', default='dental-ai-backend')
    ap.add_argument('--role', default='DentalAI-Lambda-Role')
    ap.add_argument('--memory', type=int, default=2048)
    ap.add_argument('--timeout', type=int, default=180)
    ap.add_argument('--cors-origin', action='append', default=[],
                    help='İzin verilen frontend adresi (tekrarlanabilir)')
    ap.add_argument('--budget-email', action='append', default=[],
                    help='Bütçe alarmı e-postası, tekrarlanabilir (verilmezse alarm kurulmaz)')
    ap.add_argument('--budget-amount', type=float, default=1.0)
    ap.add_argument('--skip-build', action='store_true', help='Yereldeki dental-ai-backend:latest imajını kullan')
    args = ap.parse_args()

    s = boto3.Session(profile_name=args.profile, region_name=args.region)
    account = s.client('sts').get_caller_identity()['Account']
    lam = s.client('lambda')

    uri = ensure_ecr(s.client('ecr'), args.repo)
    image = build_and_push(s.client('ecr'), uri, args.skip_build)
    role_arn = ensure_role(s.client('iam'), account, args.region, args.role)
    env = build_env(lam, args.function, args.cors_origin)
    ensure_log_retention(s.client('logs'), args.function)
    ensure_function(lam, args.function, image, role_arn, env, args.memory, args.timeout)
    url = ensure_url(lam, args.function)
    if args.budget_email:
        ensure_budget(s.client('budgets', region_name='us-east-1'), account, args.budget_email, args.budget_amount)

    print('\n✅ Dağıtım tamam')
    print(f'   API adresi : {url}')
    print(f'   Sağlık     : {url}/api/health')
    print(f'   Web .env   : VITE_API_BASE_URL={url}')
    print(f'   Mobil .env : EXPO_PUBLIC_API_URL={url}')


if __name__ == '__main__':
    main()
