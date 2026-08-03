import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()


class Config:
    """Base configuration"""
    
    # =============================================
    # SECURITY
    # =============================================
    SECRET_KEY = os.environ.get('SECRET_KEY', 'sams_secret_key_change_in_production')
    
    # =============================================
    # DATABASE
    # =============================================
    # Allow override from environment variable
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        "mysql+pymysql://root:Brunomyfav%402018@localhost:3306/sams_database"
    )
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = os.environ.get('SQLALCHEMY_ECHO', 'False').lower() == 'true'
    
    # =============================================
    # FILE UPLOADS
    # =============================================
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'app/static/uploads')
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))  # 16MB default
    ALLOWED_EXTENSIONS = os.environ.get('ALLOWED_EXTENSIONS', 'jpg,jpeg,png,gif,webp').split(',')
    
    # =============================================
    # SESSION
    # =============================================
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours in seconds
    
    # =============================================
    # AI AGENT CONFIGURATION
    # =============================================
    DEFAULT_COMMISSION_RATE = float(os.environ.get('DEFAULT_COMMISSION_RATE', 5.0))
    AI_MODEL = os.environ.get('AI_MODEL', 'basic')
    MAX_CONVERSATION_HISTORY = int(os.environ.get('MAX_CONVERSATION_HISTORY', 50))
    
    # =============================================
    # PAGINATION
    # =============================================
    PER_PAGE = int(os.environ.get('PER_PAGE', 20))
    
    # =============================================
    # TIMEZONE
    # =============================================
    TIMEZONE = os.environ.get('TIMEZONE', 'Africa/Nairobi')
    
    # =============================================
    # EMAIL (for future notifications)
    # =============================================
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@sams.com')


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = True
    SESSION_COOKIE_SECURE = False
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # More permissive CORS for development
    CORS_ORIGINS = ['http://localhost:5000', 'http://127.0.0.1:5000']


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'TEST_DATABASE_URL',
        'sqlite:///:memory:'
    )
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SQLALCHEMY_ECHO = False
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Strict'
    
    # Production-specific requirements
    @classmethod
    def init_app(cls, app):
        """Production-specific initialization"""
        # Ensure secret key is set
        if app.config['SECRET_KEY'] == 'sams_secret_key_change_in_production':
            raise ValueError(
                "SECRET_KEY must be changed in production! "
                "Set SECRET_KEY environment variable."
            )
        
        # Ensure database URL is from environment
        if not os.environ.get('DATABASE_URL'):
            raise ValueError(
                "DATABASE_URL must be set in production environment!"
            )


# =============================================
# CONFIGURATION DICTIONARY
# =============================================

config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config():
    """Get configuration based on environment"""
    env = os.environ.get('FLASK_ENV', 'development')
    return config.get(env, DevelopmentConfig)


# =============================================
# HELPER FUNCTIONS
# =============================================

def is_allowed_file(filename):
    """Check if file extension is allowed"""
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def get_upload_path(filename, subfolder=''):
    """Get full upload path for a file"""
    base_path = Config.UPLOAD_FOLDER
    if subfolder:
        base_path = os.path.join(base_path, subfolder)
    
    # Create directory if it doesn't exist
    if not os.path.exists(base_path):
        os.makedirs(base_path, exist_ok=True)
    
    return os.path.join(base_path, filename)