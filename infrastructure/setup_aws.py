"""
Yeni bir AWS hesabında Dental AI altyapısını kurar:
  - S3 bucket (public erişim kapalı, şifreli, CORS ayarlı)
  - Cognito User Pool + App Client + Hosted UI domain
  - (opsiyonel) Cognito'da Google ile giriş
  - Uygulama IAM kullanıcısı için en az yetkili policy dosyası

DynamoDB tabloları bu script ile değil, backend ilk açıldığında otomatik oluşturulur.

Script, AWS CLI'daki yönetici profilini kullanır (aws configure). Tekrar çalıştırılabilir:
var olan kaynaklar yeniden oluşturulmaz.

Kullanım (proje kök dizininden):
    python infrastructure/setup_aws.py --bucket dental-ai-xrays-<benzersiz> --domain-prefix dental-ai-<benzersiz> \
        --frontend-url https://<vercel-domaininiz>

    Google girişi de kurmak için --google ekleyin. GOOGLE_CLIENT_ID ve GOOGLE_CLIENT_SECRET
    backend/.env dosyasından okunur.
"""
import argparse
import json
import os
import sys

import boto3
from botocore.exceptions import ClientError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POOL_NAME = 'DentalAI-Users'
CLIENT_NAME = 'DentalAI-Web'
TABLE_PREFIX = 'DentalAI_'


def load_backend_env():
    """backend/.env dosyasını os.environ'u değiştirmeden oku."""
    values = {}
    path = os.path.join(ROOT, 'backend', '.env')
    if not os.path.exists(path):
        return values
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def setup_bucket(s3, bucket, region, origins):
    try:
        s3.head_bucket(Bucket=bucket)
        print(f"ℹ️  S3 bucket zaten var: {bucket}")
    except ClientError as e:
        code = e.response['Error']['Code']
        if code in ('403', 'AccessDenied'):
            sys.exit(f"❌ '{bucket}' adı başka bir hesapta kullanılıyor, farklı bir isim seçin.")
        params = {'Bucket': bucket}
        if region != 'us-east-1':
            params['CreateBucketConfiguration'] = {'LocationConstraint': region}
        s3.create_bucket(**params)
        print(f"✅ S3 bucket oluşturuldu: {bucket}")

    s3.put_public_access_block(
        Bucket=bucket,
        PublicAccessBlockConfiguration={
            'BlockPublicAcls': True,
            'IgnorePublicAcls': True,
            'BlockPublicPolicy': True,
            'RestrictPublicBuckets': True,
        },
    )
    s3.put_bucket_encryption(
        Bucket=bucket,
        ServerSideEncryptionConfiguration={
            'Rules': [{'ApplyServerSideEncryptionByDefault': {'SSEAlgorithm': 'AES256'}}]
        },
    )
    s3.put_bucket_cors(
        Bucket=bucket,
        CORSConfiguration={
            'CORSRules': [{
                'AllowedHeaders': ['*'],
                'AllowedMethods': ['GET', 'HEAD'],
                'AllowedOrigins': origins,
                'ExposeHeaders': ['ETag', 'Content-Length', 'Content-Type'],
                'MaxAgeSeconds': 3000,
            }]
        },
    )
    print(f"✅ S3 güvenlik ve CORS ayarları uygulandı ({', '.join(origins)})")


def find_pool(cognito):
    paginator = cognito.get_paginator('list_user_pools')
    for page in paginator.paginate(MaxResults=60):
        for pool in page['UserPools']:
            if pool['Name'] == POOL_NAME:
                return pool['Id']
    return None


def setup_user_pool(cognito):
    pool_id = find_pool(cognito)
    if pool_id:
        print(f"ℹ️  Cognito User Pool zaten var: {pool_id}")
        return pool_id

    resp = cognito.create_user_pool(
        PoolName=POOL_NAME,
        UsernameAttributes=['email'],
        AutoVerifiedAttributes=['email'],
        UsernameConfiguration={'CaseSensitive': False},
        Policies={'PasswordPolicy': {
            'MinimumLength': 8,
            'RequireUppercase': True,
            'RequireLowercase': True,
            'RequireNumbers': True,
            'RequireSymbols': False,
        }},
        AccountRecoverySetting={'RecoveryMechanisms': [{'Priority': 1, 'Name': 'verified_email'}]},
        Schema=[
            {'Name': 'email', 'AttributeDataType': 'String', 'Required': True, 'Mutable': True},
            {'Name': 'role', 'AttributeDataType': 'String', 'Mutable': True,
             'StringAttributeConstraints': {'MinLength': '1', 'MaxLength': '20'}},
            {'Name': 'organizationId', 'AttributeDataType': 'String', 'Mutable': True,
             'StringAttributeConstraints': {'MinLength': '1', 'MaxLength': '100'}},
        ],
        VerificationMessageTemplate={'DefaultEmailOption': 'CONFIRM_WITH_CODE'},
    )
    pool_id = resp['UserPool']['Id']
    print(f"✅ Cognito User Pool oluşturuldu: {pool_id}")
    return pool_id


def setup_domain(cognito, pool_id, prefix):
    desc = cognito.describe_user_pool(UserPoolId=pool_id)['UserPool']
    if desc.get('Domain'):
        print(f"ℹ️  Cognito domain zaten var: {desc['Domain']}")
        return desc['Domain']
    try:
        cognito.create_user_pool_domain(Domain=prefix, UserPoolId=pool_id)
    except ClientError as e:
        sys.exit(f"❌ Cognito domain oluşturulamadı ('{prefix}' alınmış olabilir): {e.response['Error']['Message']}")
    print(f"✅ Cognito domain oluşturuldu: {prefix}")
    return prefix


def setup_google(cognito, pool_id, env):
    client_id = os.getenv('GOOGLE_CLIENT_ID') or env.get('GOOGLE_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CLIENT_SECRET') or env.get('GOOGLE_CLIENT_SECRET')
    if not client_id or not client_secret:
        sys.exit('❌ --google için GOOGLE_CLIENT_ID ve GOOGLE_CLIENT_SECRET backend/.env içinde olmalı.')

    details = {
        'client_id': client_id,
        'client_secret': client_secret,
        'authorize_scopes': 'openid email profile',
    }
    mapping = {'email': 'email', 'name': 'name', 'username': 'sub'}
    try:
        cognito.create_identity_provider(
            UserPoolId=pool_id, ProviderName='Google', ProviderType='Google',
            ProviderDetails=details, AttributeMapping=mapping,
        )
        print('✅ Google kimlik sağlayıcısı eklendi')
    except ClientError as e:
        if e.response['Error']['Code'] != 'DuplicateProviderException':
            raise
        cognito.update_identity_provider(
            UserPoolId=pool_id, ProviderName='Google',
            ProviderDetails=details, AttributeMapping=mapping,
        )
        print('ℹ️  Google kimlik sağlayıcısı güncellendi')


def setup_client(cognito, pool_id, callback_urls, logout_urls, providers):
    settings = dict(
        UserPoolId=pool_id,
        ClientName=CLIENT_NAME,
        ExplicitAuthFlows=['ALLOW_USER_PASSWORD_AUTH', 'ALLOW_REFRESH_TOKEN_AUTH', 'ALLOW_USER_SRP_AUTH'],
        SupportedIdentityProviders=providers,
        CallbackURLs=callback_urls,
        LogoutURLs=logout_urls,
        AllowedOAuthFlows=['code'],
        AllowedOAuthScopes=['email', 'openid', 'profile'],
        AllowedOAuthFlowsUserPoolClient=True,
        PreventUserExistenceErrors='ENABLED',
    )
    existing = cognito.list_user_pool_clients(UserPoolId=pool_id, MaxResults=60)['UserPoolClients']
    for c in existing:
        if c['ClientName'] == CLIENT_NAME:
            cognito.update_user_pool_client(ClientId=c['ClientId'], **settings)
            print(f"ℹ️  App client güncellendi: {c['ClientId']}")
            return c['ClientId']
    resp = cognito.create_user_pool_client(GenerateSecret=False, **settings)
    client_id = resp['UserPoolClient']['ClientId']
    print(f"✅ App client oluşturuldu: {client_id}")
    return client_id


def write_iam_policy(account_id, region, bucket, pool_id):
    policy = {
        'Version': '2012-10-17',
        'Statement': [
            {
                'Sid': 'DynamoDBTables',
                'Effect': 'Allow',
                'Action': [
                    'dynamodb:CreateTable', 'dynamodb:DescribeTable',
                    'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem',
                    'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:BatchGetItem', 'dynamodb:BatchWriteItem',
                ],
                'Resource': [
                    f'arn:aws:dynamodb:{region}:{account_id}:table/{TABLE_PREFIX}*',
                    f'arn:aws:dynamodb:{region}:{account_id}:table/{TABLE_PREFIX}*/index/*',
                ],
            },
            {'Sid': 'DynamoDBList', 'Effect': 'Allow', 'Action': 'dynamodb:ListTables', 'Resource': '*'},
            {
                'Sid': 'S3Xrays',
                'Effect': 'Allow',
                'Action': ['s3:PutObject', 's3:GetObject', 's3:DeleteObject'],
                'Resource': f'arn:aws:s3:::{bucket}/*',
            },
            {'Sid': 'S3List', 'Effect': 'Allow', 'Action': 's3:ListBucket', 'Resource': f'arn:aws:s3:::{bucket}'},
            {
                'Sid': 'CognitoAdmin',
                'Effect': 'Allow',
                'Action': [
                    'cognito-idp:AdminCreateUser', 'cognito-idp:AdminDeleteUser',
                    'cognito-idp:AdminDisableUser', 'cognito-idp:AdminEnableUser',
                    'cognito-idp:AdminGetUser', 'cognito-idp:AdminUpdateUserAttributes',
                    'cognito-idp:AdminLinkProviderForUser', 'cognito-idp:ListUsers',
                ],
                'Resource': f'arn:aws:cognito-idp:{region}:{account_id}:userpool/{pool_id}',
            },
        ],
    }
    path = os.path.join(ROOT, 'infrastructure', 'iam-app-policy.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(policy, f, indent=2)
    print(f"✅ IAM policy yazıldı: {path}")


def main():
    parser = argparse.ArgumentParser(description='Dental AI AWS altyapı kurulumu')
    parser.add_argument('--region', default='eu-north-1')
    parser.add_argument('--bucket', required=True, help='Dünya genelinde benzersiz S3 bucket adı')
    parser.add_argument('--domain-prefix', required=True,
                        help="Cognito Hosted UI domain öneki (benzersiz; 'aws', 'amazon', 'cognito' içeremez)")
    parser.add_argument('--frontend-url', action='append', default=[],
                        help='Canlı web adresi, örn. https://dental-ai.vercel.app (birden fazla verilebilir)')
    parser.add_argument('--mobile-scheme', default='dental-ai', help='mobile/app.json içindeki scheme')
    parser.add_argument('--google', action='store_true', help='Cognito Google girişini de kur')
    parser.add_argument('--profile', default=None, help='AWS CLI profil adı (varsayılan: default)')
    args = parser.parse_args()

    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    try:
        account_id = session.client('sts').get_caller_identity()['Account']
    except Exception as e:
        sys.exit(f"❌ AWS kimlik doğrulaması başarısız. Önce 'aws configure' çalıştırın. ({e})")
    print(f"🔗 AWS hesabı: {account_id}, bölge: {args.region}\n")

    frontends = [u.rstrip('/') for u in args.frontend_url]
    web_origins = list(dict.fromkeys(['http://localhost:5173'] + frontends))
    callback_urls = [f'{o}/auth/callback' for o in web_origins] + [f'{args.mobile_scheme}://auth/callback']
    logout_urls = [f'{o}/login' for o in web_origins] + [f'{args.mobile_scheme}://login']

    setup_bucket(session.client('s3'), args.bucket, args.region, web_origins)

    cognito = session.client('cognito-idp')
    pool_id = setup_user_pool(cognito)
    prefix = setup_domain(cognito, pool_id, args.domain_prefix)
    providers = ['COGNITO']
    if args.google:
        setup_google(cognito, pool_id, load_backend_env())
        providers.append('Google')
    client_id = setup_client(cognito, pool_id, callback_urls, logout_urls, providers)
    write_iam_policy(account_id, args.region, args.bucket, pool_id)

    domain = f'{prefix}.auth.{args.region}.amazoncognito.com'
    print('\n' + '=' * 60)
    print('Kurulum tamam. Aşağıdaki değerleri ilgili .env dosyalarına girin:\n')
    print('# backend/.env')
    print(f'AWS_REGION={args.region}\nS3_BUCKET_NAME={args.bucket}\nUSE_COGNITO=true')
    print(f'COGNITO_REGION={args.region}\nCOGNITO_USER_POOL_ID={pool_id}')
    print(f'COGNITO_APP_CLIENT_ID={client_id}\nCOGNITO_DOMAIN={domain}')
    if frontends:
        print(f'CORS_ORIGINS={",".join(frontends)}')
    print('\n# dental-ai-web/.env (ve Vercel ortam değişkenleri)')
    print(f'VITE_COGNITO_REGION={args.region}\nVITE_COGNITO_CLIENT_ID={client_id}\nVITE_COGNITO_DOMAIN={domain}')
    print('\n# mobile/.env')
    print(f'EXPO_PUBLIC_COGNITO_CLIENT_ID={client_id}\nEXPO_PUBLIC_COGNITO_DOMAIN={domain}')
    if args.google:
        print('\nGoogle Cloud Console > OAuth client > "Authorized redirect URIs" listesine şunu ekleyin:')
        print(f'  https://{domain}/oauth2/idpresponse')
    print('\nSonraki adım: IAM\'de uygulama kullanıcısı oluşturup infrastructure/iam-app-policy.json')
    print("policy'sini bağlayın, access key'ini backend/.env'e girin.")


if __name__ == '__main__':
    main()
