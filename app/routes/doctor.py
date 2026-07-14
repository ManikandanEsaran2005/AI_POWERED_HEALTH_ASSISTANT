import os
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_required, current_user
import json

from app import db
from app.models.user import User
from app.models.medical_records import (
    MedicalHistory, Prescription, LaboratoryReport, 
    SkinImageRecord, CoughAudioRecord
)
from app.routes.auth import role_required
from app.services.ai_service import check_drug_interactions, check_allergies
from app.utils.qr_generator import generate_prescription_qr

doctor_bp = Blueprint('doctor', __name__)

@doctor_bp.route('/dashboard')
@login_required
@role_required('doctor')
def dashboard():
    # Doctors can view all patients registered in the platform
    patients = User.query.filter_by(role='patient').all()
    return render_template('doctor/dashboard.html', patients=patients)

@doctor_bp.route('/patient-records/<int:patient_id>')
@login_required
@role_required('doctor')
def patient_records(patient_id):
    patient = User.query.filter_by(id=patient_id, role='patient').first_or_404()
    history = MedicalHistory.query.filter_by(patient_id=patient.id).first()
    prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.created_at.desc()).all()
    reports = LaboratoryReport.query.filter_by(patient_id=patient.id).order_by(LaboratoryReport.uploaded_at.desc()).all()
    skin_records = SkinImageRecord.query.filter_by(patient_id=patient.id).order_by(SkinImageRecord.uploaded_at.desc()).all()
    cough_records = CoughAudioRecord.query.filter_by(patient_id=patient.id).order_by(CoughAudioRecord.uploaded_at.desc()).all()
    
    return render_template(
        'doctor/patient_records.html',
        patient=patient,
        history=history,
        prescriptions=prescriptions,
        reports=reports,
        skin_records=skin_records,
        cough_records=cough_records
    )

@doctor_bp.route('/prescription/new/<int:patient_id>', methods=['GET', 'POST'])
@login_required
@role_required('doctor')
def create_prescription(patient_id):
    patient = User.query.filter_by(id=patient_id, role='patient').first_or_404()
    history = MedicalHistory.query.filter_by(patient_id=patient.id).first()
    allergies = history.allergies if history else ""
    
    if request.method == 'POST':
        symptoms = request.form.get('symptoms')
        diagnosis = request.form.get('diagnosis')
        
        # Medications parsed from input list
        med_names = request.form.getlist('med_name[]')
        med_dosages = request.form.getlist('med_dosage[]')
        med_frequencies = request.form.getlist('med_frequency[]')
        med_durations = request.form.getlist('med_duration[]')
        
        meds_list = []
        for i in range(len(med_names)):
            if med_names[i].strip():
                meds_list.append({
                    "name": med_names[i].strip(),
                    "dosage": med_dosages[i].strip() if i < len(med_dosages) else "",
                    "frequency": med_frequencies[i].strip() if i < len(med_frequencies) else "",
                    "duration": med_durations[i].strip() if i < len(med_durations) else ""
                })
                
        meds_json = json.dumps(meds_list)
        just_names = [m["name"] for m in meds_list]
        
        # AI Decision checks
        drug_warnings = check_drug_interactions(just_names)
        allergy_warnings = check_allergies(just_names, allergies)
        
        lab_recommendation = request.form.get('lab_recommendation')
        food_recommendation = request.form.get('food_recommendation')
        habit_recommendation = request.form.get('habit_recommendation')
        
        prescription = Prescription(
            patient_id=patient.id,
            doctor_id=current_user.id,
            symptoms=symptoms,
            diagnosis=diagnosis,
            medications=meds_json,
            lab_recommendation=lab_recommendation,
            food_recommendation=food_recommendation,
            habit_recommendation=habit_recommendation,
            drug_interaction_warning="; ".join(drug_warnings) if drug_warnings else None,
            allergy_warning="; ".join(allergy_warnings) if allergy_warnings else None
        )
        db.session.add(prescription)
        db.session.commit()
        
        # Generate QR code for verifying
        qr_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'prescriptions')
        qr_path = generate_prescription_qr(prescription.id, qr_dir)
        prescription.qr_code_path = qr_path
        db.session.commit()
        
        flash("Prescription created successfully.", "success")
        return redirect(url_for('doctor.patient_records', patient_id=patient.id))
        
    return render_template('doctor/create_prescription.html', patient=patient, history=history)

@doctor_bp.route('/check-warnings-api', methods=['POST'])
@login_required
@role_required('doctor')
def check_warnings_api():
    """AJAX helper for doctors to query interaction warnings in real-time."""
    data = request.get_json() or {}
    meds = data.get('meds', [])
    patient_id = data.get('patient_id')
    
    patient_history = MedicalHistory.query.filter_by(patient_id=patient_id).first()
    allergies = patient_history.allergies if patient_history else ""
    
    drug_warnings = check_drug_interactions(meds)
    allergy_warnings = check_allergies(meds, allergies)
    
    return jsonify({
        "drug_warnings": drug_warnings,
        "allergy_warnings": allergy_warnings
    })
