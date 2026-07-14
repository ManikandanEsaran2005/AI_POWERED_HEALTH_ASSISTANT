import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'ai-doctor-secret-key-dev-129381')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key-dev-847291')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    
    # Database Configuration
    # Fallback to local SQLite if MySQL isn't configured in environment
    mysql_user = os.environ.get('MYSQL_USER')
    mysql_password = os.environ.get('MYSQL_PASSWORD')
    mysql_host = os.environ.get('MYSQL_HOST', 'localhost')
    mysql_db = os.environ.get('MYSQL_DB', 'ai_doctor_prototype')
    
    if mysql_user and mysql_password:
        SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{mysql_user}:{mysql_password}@{mysql_host}/{mysql_db}"
    else:
        # Fallback sqlite path inside scratch project folder
        base_dir = os.path.abspath(os.path.dirname(__file__))
        SQLALCHEMY_DATABASE_URI = os.environ.get(
            'DATABASE_URL', 
            f"sqlite:///{os.path.join(base_dir, 'ai_doctor.db')}"
        )
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload configuration
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 32 * 1024 * 1024  # 32 MB max upload size
    
    # Session cookies config
    SESSION_TYPE = 'filesystem'
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False

    MAIL_USERNAME = "un_real_gmail@gmail.com"
    MAIL_PASSWORD = "abcdefghijklmnop"
    MAIL_DEFAULT_SENDER = "un_real_gmail@gmail.com"