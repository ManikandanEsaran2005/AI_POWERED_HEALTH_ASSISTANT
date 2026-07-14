from datetime import datetime
from app import db

class MedicalHistory(db.Model):
    __tablename__ = 'medical_histories'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    
    symptoms = db.Column(db.Text, nullable=True)
    allergies = db.Column(db.Text, nullable=True)  # Comma-separated or text
    past_diseases = db.Column(db.Text, nullable=True)
    past_medicines = db.Column(db.Text, nullable=True)
    lifestyle = db.Column(db.Text, nullable=True)   # Diet, smoking, alcohol, exercise
    vitals = db.Column(db.Text, nullable=True)      # BP, HR, Temp, SpO2
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Prescription(db.Model):
    __tablename__ = 'prescriptions'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    symptoms = db.Column(db.Text, nullable=True)
    diagnosis = db.Column(db.String(255), nullable=True)
    medications = db.Column(db.Text, nullable=False)  # JSON String listing name, dosage, frequency, duration
    lab_recommendation = db.Column(db.Text, nullable=True)
    
    # AI warnings saved at creation
    drug_interaction_warning = db.Column(db.Text, nullable=True)
    allergy_warning = db.Column(db.Text, nullable=True)
    
    food_recommendation = db.Column(db.Text, nullable=True)
    habit_recommendation = db.Column(db.Text, nullable=True)
    
    qr_code_path = db.Column(db.String(255), nullable=True)
    is_verified_by_pharmacy = db.Column(db.Boolean, default=False)
    verified_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class LaboratoryReport(db.Model):
    __tablename__ = 'laboratory_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    lab_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Lab user uploading it
    
    test_name = db.Column(db.String(150), nullable=False)
    test_result = db.Column(db.Text, nullable=True)     # JSON structured analysis values
    ocr_extracted_text = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.String(255), nullable=True)
    
    status = db.Column(db.String(20), default='pending') # pending, completed
    notified_doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class SkinImageRecord(db.Model):
    __tablename__ = 'skin_image_records'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    file_path = db.Column(db.String(255), nullable=False)
    predicted_class = db.Column(db.String(100), nullable=True)
    confidence = db.Column(db.Float, nullable=True)
    analysis_result = db.Column(db.Text, nullable=True)  # Detailed AI text summary
    
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class CoughAudioRecord(db.Model):
    __tablename__ = 'cough_audio_records'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    file_path = db.Column(db.String(255), nullable=False)
    transcription = db.Column(db.Text, nullable=True)
    cough_probability = db.Column(db.Float, nullable=True)
    health_metric = db.Column(db.String(100), nullable=True)  # e.g., 'Normal Coughing', 'Abnormal Wheezing'
    analysis_result = db.Column(db.Text, nullable=True)
    
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class ChatHistory(db.Model):
    __tablename__ = 'chat_histories'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    message = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False)
    sources = db.Column(db.Text, nullable=True)  # JSON listing retrieved datasets or clinical records used
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Reminder(db.Model):
    __tablename__ = 'reminders'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    title = db.Column(db.String(150), nullable=False)  # Medicine name
    time = db.Column(db.String(10), nullable=False)   # HH:MM format
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
