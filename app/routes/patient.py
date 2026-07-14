import os
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import json

from app import db
from app.models.user import User
from app.models.medical_records import (
    MedicalHistory, Prescription, LaboratoryReport, 
    SkinImageRecord, CoughAudioRecord, Reminder
)
from app.routes.auth import role_required
from app.services.ocr_service import perform_ocr
from app.services.cv_service import analyze_skin_image
from app.services.audio_service import analyze_cough_audio
from app.utils.qr_generator import generate_prescription_qr

patient_bp = Blueprint('patient', __name__)

ALLOWED_EXTENSIONS_DOCS = {'pdf', 'png', 'jpg', 'jpeg'}
ALLOWED_EXTENSIONS_AUDIO = {'wav', 'mp3', 'm4a', 'ogg'}

def allowed_file(filename, allowed_set):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_set

@patient_bp.route('/dashboard')
@login_required
@role_required('patient')
def dashboard():
    history = MedicalHistory.query.filter_by(patient_id=current_user.id).first()
    prescriptions = Prescription.query.filter_by(patient_id=current_user.id).order_by(Prescription.created_at.desc()).all()
    reports = LaboratoryReport.query.filter_by(patient_id=current_user.id).order_by(LaboratoryReport.uploaded_at.desc()).all()
    skin_records = SkinImageRecord.query.filter_by(patient_id=current_user.id).order_by(SkinImageRecord.uploaded_at.desc()).all()
    cough_records = CoughAudioRecord.query.filter_by(patient_id=current_user.id).order_by(CoughAudioRecord.uploaded_at.desc()).all()
    reminders = Reminder.query.filter_by(patient_id=current_user.id).all()
    
    return render_template(
        'patient/dashboard.html',
        history=history,
        prescriptions=prescriptions,
        reports=reports,
        skin_records=skin_records,
        cough_records=cough_records,
        reminders=reminders
    )

@patient_bp.route('/medical-history', methods=['POST'])
@login_required
@role_required('patient')
def update_history():
    history = MedicalHistory.query.filter_by(patient_id=current_user.id).first()
    if not history:
        history = MedicalHistory(patient_id=current_user.id)
        db.session.add(history)
        
    history.symptoms = request.form.get('symptoms')
    history.allergies = request.form.get('allergies')
    history.past_diseases = request.form.get('past_diseases')
    history.past_medicines = request.form.get('past_medicines')
    history.lifestyle = request.form.get('lifestyle')
    history.vitals = request.form.get('vitals')
    
    db.session.commit()
    flash("Medical history updated successfully.", "success")
    return redirect(url_for('patient.dashboard'))

@patient_bp.route('/upload-prescription', methods=['POST'])
@login_required
@role_required('patient')
def upload_prescription():
    if 'file' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    if file and allowed_file(file.filename, ALLOWED_EXTENSIONS_DOCS):
        filename = secure_filename(file.filename)
        # Unique name prefix to prevent collision
        filename_unique = f"p_{current_user.id}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'prescriptions', filename_unique)
        file.save(save_path)
        
        # Trigger OCR Service
        extracted_text = perform_ocr(save_path)
        
        # Save prescription details parsed from OCR or mock
        # For patient uploads, doctor_id is logged as patient (self) or None
        prescription = Prescription(
            patient_id=current_user.id,
            doctor_id=current_user.id,
            symptoms="Uploaded prescription OCR upload",
            diagnosis="Self Uploaded Records",
            medications=extracted_text,
            qr_code_path="uploads/prescriptions/" + filename_unique
        )
        db.session.add(prescription)
        db.session.commit()
        
        # Generate QR code for verifying
        qr_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'prescriptions')
        qr_path = generate_prescription_qr(prescription.id, qr_dir)
        prescription.qr_code_path = qr_path
        db.session.commit()
        
        flash("Prescription uploaded and processed via OCR successfully.", "success")
    else:
        flash("Invalid file format. Allowed: PDF, PNG, JPG.", "danger")
        
    return redirect(url_for('patient.dashboard'))

@patient_bp.route('/upload-skin', methods=['POST'])
@login_required
@role_required('patient')
def upload_skin():
    if 'file' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    if file and allowed_file(file.filename, ALLOWED_EXTENSIONS_DOCS):
        filename = secure_filename(file.filename)
        filename_unique = f"skin_{current_user.id}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'skin_images', filename_unique)
        file.save(save_path)
        
        # Trigger CV Service
        pred_class, confidence, analysis = analyze_skin_image(save_path)
        
        skin_record = SkinImageRecord(
            patient_id=current_user.id,
            file_path="uploads/skin_images/" + filename_unique,
            predicted_class=pred_class,
            confidence=confidence,
            analysis_result=analysis
        )
        db.session.add(skin_record)
        db.session.commit()
        
        flash(f"Skin image analyzed. AI Prediction: {pred_class} ({confidence:.1%})", "success")
    else:
        flash("Invalid skin image format.", "danger")
        
    return redirect(url_for('patient.dashboard'))

@patient_bp.route('/upload-audio', methods=['POST'])
@login_required
@role_required('patient')
def upload_audio():
    if 'file' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    if file and allowed_file(file.filename, ALLOWED_EXTENSIONS_AUDIO):
        filename = secure_filename(file.filename)
        filename_unique = f"cough_{current_user.id}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'cough_audio', filename_unique)
        file.save(save_path)
        
        # Trigger Audio analysis
        trans, prob, analysis, metric = analyze_cough_audio(save_path)
        
        audio_record = CoughAudioRecord(
            patient_id=current_user.id,
            file_path="uploads/cough_audio/" + filename_unique,
            transcription=trans,
            cough_probability=prob,
            health_metric=metric,
            analysis_result=analysis
        )
        db.session.add(audio_record)
        db.session.commit()
        
        flash(f"Cough audio analyzed. Result: {metric}", "success")
    else:
        flash("Invalid audio format. Allowed: WAV, MP3, M4A, OGG.", "danger")
        
    return redirect(url_for('patient.dashboard'))

@patient_bp.route('/upload-report', methods=['POST'])
@login_required
@role_required('patient')
def upload_report():
    if 'file' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    file = request.files['file']
    test_name = request.form.get('test_name', 'General Blood Test')
    
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('patient.dashboard'))
        
    if file and allowed_file(file.filename, ALLOWED_EXTENSIONS_DOCS):
        filename = secure_filename(file.filename)
        filename_unique = f"lab_{current_user.id}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'lab_reports', filename_unique)
        file.save(save_path)
        
        # Trigger OCR Extraction
        ocr_text = perform_ocr(save_path)
        
        report = LaboratoryReport(
            patient_id=current_user.id,
            test_name=test_name,
            file_path="uploads/lab_reports/" + filename_unique,
            ocr_extracted_text=ocr_text,
            status='completed'
        )
        db.session.add(report)
        db.session.commit()
        
        flash("Laboratory report uploaded and OCR-parsed.", "success")
    else:
        flash("Invalid report file format.", "danger")
        
    return redirect(url_for('patient.dashboard'))

@patient_bp.route('/reminder/add', methods=['POST'])
@login_required
@role_required('patient')
def add_reminder():
    title = request.form.get('title')
    time = request.form.get('time')
    
    if title and time:
        reminder = Reminder(
            patient_id=current_user.id,
            title=title,
            time=time,
            is_active=True
        )
        db.session.add(reminder)
        db.session.commit()
        flash("Medicine reminder added successfully.", "success")
    else:
        flash("Medication title and timing are required.", "danger")
        
    return redirect(url_for('patient.dashboard'))

@patient_bp.route('/reminder/delete/<int:reminder_id>')
@login_required
@role_required('patient')
def delete_reminder(reminder_id):
    reminder = Reminder.query.filter_by(id=reminder_id, patient_id=current_user.id).first_or_404()
    db.session.delete(reminder)
    db.session.commit()
    flash("Reminder deleted.", "info")
    return redirect(url_for('patient.dashboard'))

@patient_bp.route('/health-timeline')
@login_required
@role_required('patient')
def health_timeline():
    # Gather all health events and sort chronologically
    timeline_events = []
    
    prescriptions = Prescription.query.filter_by(patient_id=current_user.id).all()
    for p in prescriptions:
        timeline_events.append({
            'type': 'prescription',
            'title': f"Prescription - {p.diagnosis}",
            'date': p.created_at,
            'details': f"Medications: {p.medications[:100]}...",
            'link': f"/patient/prescription/{p.id}"
        })
        
    reports = LaboratoryReport.query.filter_by(patient_id=current_user.id).all()
    for r in reports:
        timeline_events.append({
            'type': 'lab',
            'title': f"Lab Report: {r.test_name}",
            'date': r.uploaded_at,
            'details': f"Status: {r.status.capitalize()}",
            'link': f"/{r.file_path}" if r.file_path else "#"
        })
        
    skins = SkinImageRecord.query.filter_by(patient_id=current_user.id).all()
    for s in skins:
        timeline_events.append({
            'type': 'skin',
            'title': f"Skin Image Upload ({s.predicted_class})",
            'date': s.uploaded_at,
            'details': s.analysis_result,
            'link': f"/{s.file_path}"
        })
        
    coughs = CoughAudioRecord.query.filter_by(patient_id=current_user.id).all()
    for c in coughs:
        timeline_events.append({
            'type': 'cough',
            'title': f"Cough Analysis - {c.health_metric}",
            'date': c.uploaded_at,
            'details': c.analysis_result,
            'link': f"/{c.file_path}"
        })
        
    timeline_events.sort(key=lambda x: x['date'], reverse=True)
    return render_template('patient/timeline.html', events=timeline_events)

@patient_bp.route('/qr-card')
@login_required
@role_required('patient')
def qr_card():
    # Provides information for loading a visual wallet style card for the patient
    history = MedicalHistory.query.filter_by(patient_id=current_user.id).first()
    return render_template('patient/qr_card.html', history=history)
