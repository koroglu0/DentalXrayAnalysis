"""
S3 bucket'a CORS policy uygular.
Browser'dan presigned URL'lere erişim ve canvas/PDF üretimi için gerekli.

Çalıştır:
    cd backend
    python setup_s3_cors.py
"""
import json
import sys
import boto3
from botocore.exceptions import ClientError
from config.settings import Config


CORS_CONFIG = {
    'CORSRules': [
        {
            'AllowedHeaders': ['*'],
            'AllowedMethods': ['GET', 'HEAD'],
            'AllowedOrigins': [
                'http://localhost:5173',
                'http://localhost:5174',
                'http://localhost:3000',
                'https://dental-ai-web-beta.vercel.app',
                'https://dental-ai-955relbrn-mertkrgl02-8625s-projects.vercel.app',
            ],
            'ExposeHeaders': ['ETag', 'Content-Length', 'Content-Type'],
            'MaxAgeSeconds': 3000,
        }
    ]
}


def main():
    bucket = Config.S3_BUCKET_NAME
    if not Config.AWS_ACCESS_KEY_ID or not Config.AWS_SECRET_ACCESS_KEY:
        print('AWS credentials bulunamadi. backend/.env dosyasini kontrol et.')
        sys.exit(1)

    client = boto3.client(
        's3',
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
        region_name=Config.AWS_REGION,
    )

    print(f'Bucket: {bucket}')
    print(f'Region: {Config.AWS_REGION}')
    print('Uygulanacak CORS:')
    print(json.dumps(CORS_CONFIG, indent=2))

    try:
        client.put_bucket_cors(Bucket=bucket, CORSConfiguration=CORS_CONFIG)
        print('\nCORS policy basariyla uygulandi.')
    except ClientError as e:
        print(f'\nCORS uygulanamadi: {e}')
        sys.exit(1)

    try:
        current = client.get_bucket_cors(Bucket=bucket)
        print('\nBucket uzerindeki guncel CORS:')
        print(json.dumps(current.get('CORSRules', []), indent=2))
    except ClientError as e:
        print(f'CORS okunamadi: {e}')


if __name__ == '__main__':
    main()
