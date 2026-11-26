"""
Konfigürasyon ayarları
"""
import os
import secrets
from dotenv import load_dotenv

load_dotenv()

IS_PRODUCTION = os.getenv('FLASK_ENV', 'development') == 'production'


def _secret_key():
    """SECRET_KEY production'da zorunlu; geliştirmede her açılışta rastgele üretilir."""
    key = os.getenv('SECRET_KEY')
    if key:
        return key
    if IS_PRODUCTION:
        raise RuntimeError('SECRET_KEY ortam değişkeni production ortamında zorunludur')
    print("⚠️  SECRET_KEY tanımlı değil, geçici rastgele anahtar kullanılıyor (yeniden başlatınca oturumlar düşer)")
    return secrets.token_hex(32)


def _csv_env(name, default=''):
    return [v.strip() for v in os.getenv(name, default).split(',') if v.strip()]


class Config:
    """Temel konfigürasyon"""
    SECRET_KEY = _secret_key()
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # AWS Configuration
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_REGION = os.getenv('AWS_REGION', 'eu-north-1')
    
    # AWS DynamoDB Configuration - Always enabled
    DYNAMODB_ENDPOINT = os.getenv('DYNAMODB_ENDPOINT', None)  # None for AWS, URL for local
    
    # AWS Cognito Configuration
    USE_COGNITO = os.getenv('USE_COGNITO', 'false').lower() == 'true'
    COGNITO_USER_POOL_ID = os.getenv('COGNITO_USER_POOL_ID')
    COGNITO_APP_CLIENT_ID = os.getenv('COGNITO_APP_CLIENT_ID')
    COGNITO_APP_CLIENT_SECRET = os.getenv('COGNITO_APP_CLIENT_SECRET', None)  # Opsiyonel
    COGNITO_REGION = os.getenv('COGNITO_REGION', 'eu-north-1')
    # Hosted UI domain'i, örn: my-prefix.auth.eu-north-1.amazoncognito.com
    COGNITO_DOMAIN = os.getenv('COGNITO_DOMAIN', '')

    # Google OAuth Configuration
    GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
    
    # Admin invite code (Google ile kayıt sırasında admin rolü için)
    # Tanımlı değilse admin rolü Google profil tamamlama ile alınamaz
    ADMIN_INVITE_CODE = os.getenv('ADMIN_INVITE_CODE') or None
    
    # S3 Configuration
    S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', 'dental-ai-xrays')

    # DynamoDB Table Names
    USERS_TABLE = 'DentalAI_Users'
    ANALYSES_TABLE = 'DentalAI_Analyses'
    PATIENTS_TABLE = 'DentalAI_Patients'
    ORGANIZATIONS_TABLE = 'DentalAI_Organizations'
    NOTES_TABLE = 'DentalAI_Notes'
    FEEDBACKS_TABLE = 'DentalAI_Feedbacks'
    APPOINTMENTS_TABLE = 'DentalAI_Appointments'
    
    # Paths (only for uploads)
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER') or os.path.join(DATA_DIR, 'uploads')
    
    # Model
    MODEL_PATH = os.path.join(BASE_DIR, 'best_final.pt')
    
    # Allowed extensions
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
    
    # CORS
    # Canlı frontend adreslerini CORS_ORIGINS ortam değişkenine virgülle ayırarak yazın,
    # örn: CORS_ORIGINS=https://dental-ai.vercel.app,https://www.example.com
    # Mobil için: Expo Go (http://10.0.2.2 Android emulator, http://192.168.x.x gerçek cihaz)
    _DEV_ORIGINS = [
        'http://localhost:5173',
        'http://localhost:5174',
        'http://localhost:3000',
        'http://10.0.2.2:5000',
        'http://10.0.2.2:8081',
    ]
    CORS_ORIGINS = _csv_env('CORS_ORIGINS') + ([] if IS_PRODUCTION else _DEV_ORIGINS)

class DevelopmentConfig(Config):
    """Development konfigürasyonu"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Production konfigürasyonu"""
    DEBUG = False
    TESTING = False

class TestingConfig(Config):
    """Testing konfigürasyonu"""
    DEBUG = True
    TESTING = True

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
