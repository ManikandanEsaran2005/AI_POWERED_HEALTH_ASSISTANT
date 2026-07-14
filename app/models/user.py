from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='patient')  # patient, doctor, lab, pharmacy, admin, super_admin
    is_verified = db.Column(db.Boolean, default=False)
    
    # OTP verification fields
    otp_code = db.Column(db.String(6), nullable=True)
    otp_expiry = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    medical_histories = db.relationship('MedicalHistory', backref='patient', lazy=True, foreign_keys='MedicalHistory.patient_id')
    prescriptions_as_patient = db.relationship('Prescription', backref='patient', lazy=True, foreign_keys='Prescription.patient_id')
    prescriptions_as_doctor = db.relationship('Prescription', backref='doctor', lazy=True, foreign_keys='Prescription.doctor_id')
    lab_reports_as_patient = db.relationship('LaboratoryReport', backref='patient', lazy=True, foreign_keys='LaboratoryReport.patient_id')
    skin_images = db.relationship('SkinImageRecord', backref='patient', lazy=True)
    cough_audios = db.relationship('CoughAudioRecord', backref='patient', lazy=True)
    chats = db.relationship('ChatHistory', backref='user', lazy=True)
    reminders = db.relationship('Reminder', backref='patient', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat()
        }
