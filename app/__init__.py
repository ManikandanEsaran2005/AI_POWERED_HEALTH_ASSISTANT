import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail


db = SQLAlchemy()
login_manager = LoginManager()
mail = Mail()


login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'


def create_app(config_class=None):

    from config import Config

    if config_class is None:
        config_class = Config


    app = Flask(__name__)

    app.config.from_object(config_class)


    # =====================
    # MAIL CONFIG
    # =====================

    app.config['MAIL_SERVER'] = "smtp.gmail.com"
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USE_SSL'] = False

    app.config['MAIL_USERNAME'] = "your_email@gmail.com"
    app.config['MAIL_PASSWORD'] = "your_app_password"


    # =====================
    # INIT EXTENSIONS
    # =====================

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)



    # Upload folders

    subfolders = [
        'prescriptions',
        'skin_images',
        'cough_audio',
        'lab_reports'
    ]

    for folder in subfolders:
        path = os.path.join(
            app.config['UPLOAD_FOLDER'],
            folder
        )
        os.makedirs(path, exist_ok=True)


    os.makedirs(
        os.path.join(app.root_path,'datasets'),
        exist_ok=True
    )


    # =====================
    # BLUEPRINTS
    # =====================

    from app.routes.auth import auth_bp
    from app.routes.patient import patient_bp
    from app.routes.doctor import doctor_bp
    from app.routes.lab import lab_bp
    from app.routes.pharmacy import pharmacy_bp
    from app.routes.admin import admin_bp
    from app.routes.api import api_bp
    from app.routes.chat import chat_bp


    app.register_blueprint(auth_bp,url_prefix='/auth')
    app.register_blueprint(patient_bp,url_prefix='/patient')
    app.register_blueprint(doctor_bp,url_prefix='/doctor')
    app.register_blueprint(lab_bp,url_prefix='/lab')
    app.register_blueprint(pharmacy_bp,url_prefix='/pharmacy')
    app.register_blueprint(admin_bp,url_prefix='/admin')
    app.register_blueprint(api_bp,url_prefix='/api')
    app.register_blueprint(chat_bp,url_prefix='/chat')



    with app.app_context():
        db.create_all()

    from flask import redirect, url_for
    from flask_login import current_user


    @app.route('/')
    def index():
        if current_user.is_authenticated:
            role = current_user.role
            if role == 'patient':
                return redirect(url_for('patient.dashboard'))
            elif role == 'doctor':
                return redirect(url_for('doctor.dashboard'))
            elif role == 'lab':
                return redirect(url_for('lab.dashboard'))
            elif role == 'pharmacy':
                return redirect(url_for('pharmacy.dashboard'))
            elif role in ['admin', 'super_admin']:
                return redirect(url_for('admin.dashboard'))

        return redirect(url_for('auth.login'))

    return app