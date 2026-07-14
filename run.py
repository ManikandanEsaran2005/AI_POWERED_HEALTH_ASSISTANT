import os
from app import create_app, db

app = create_app()

def seed_database():
    """Seed the database with sample data for demonstration if empty."""
    from app.models.user import User
    from app.models.medical_records import MedicalHistory
    from werkzeug.security import generate_password_hash
    
    # Check if admin user exists
    admin = User.query.filter_by(email='admin@aidoctor.com').first()
    if not admin:
        print("Seeding default users...")
        
        # 1. Admin User
        admin = User(
            name="Platform Administrator",
            email="admin@aidoctor.com",
            password_hash=generate_password_hash("admin123"),
            role="admin",
            is_verified=True
        )
        db.session.add(admin)
        
        # 2. Doctor User
        doctor = User(
            name="Dr. Sarah Connor",
            email="doctor@aidoctor.com",
            password_hash=generate_password_hash("doctor123"),
            role="doctor",
            is_verified=True
        )
        db.session.add(doctor)
        
        # 3. Patient User
        patient = User(
            name="John Doe",
            email="patient@aidoctor.com",
            password_hash=generate_password_hash("patient123"),
            role="patient",
            is_verified=True
        )
        db.session.add(patient)
        
        # 4. Lab User
        lab = User(
            name="Alpha Labs Inc",
            email="lab@aidoctor.com",
            password_hash=generate_password_hash("lab123"),
            role="lab",
            is_verified=True
        )
        db.session.add(lab)
        
        # 5. Pharmacy User
        pharmacy = User(
            name="City Pharma Solutions",
            email="pharmacy@aidoctor.com",
            password_hash=generate_password_hash("pharmacy123"),
            role="pharmacy",
            is_verified=True
        )
        db.session.add(pharmacy)
        
        db.session.commit()
        
        # Add patient medical history
        history = MedicalHistory(
            patient_id=patient.id,
            symptoms="Chronic dry cough, occasional shortness of breath, mild fever.",
            allergies="Penicillin, Peanuts",
            past_diseases="Mild Asthma (diagnosed in 2018), Seasonal Bronchitis",
            past_medicines="Albuterol Inhaler (as needed), Cetirizine 10mg",
            lifestyle="Non-smoker, exercises twice a week, moderate coffee consumption",
            vitals="Blood Pressure: 120/80 mmHg, Heart Rate: 72 bpm, Temp: 98.6 F"
        )
        db.session.add(history)
        db.session.commit()
        print("Database seeding completed.")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Seed if empty
        from app.models.user import User
        if User.query.count() == 0:
            seed_database()
            
    # Load knowledge dataset to FAISS if not present
    from app.services.ai_service import load_initial_knowledge_base
    with app.app_context():
        load_initial_knowledge_base()
        
    print("AI Doctor Prototype is ready. Starting server...")
    app.run(debug=True, port=5000)
