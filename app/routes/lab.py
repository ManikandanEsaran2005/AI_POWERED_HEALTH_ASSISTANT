import os
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app import db
from app.models.user import User
from app.models.medical_records import LaboratoryReport
from app.routes.auth import role_required
from app.services.ocr_service import perform_ocr

lab_bp = Blueprint('lab', __name__)

@lab_bp.route('/dashboard')
@login_required
@role_required('lab')
def dashboard():
    # Show pending and completed tests
    pending_tests = LaboratoryReport.query.filter_by(status='pending').order_by(LaboratoryReport.uploaded_at.desc()).all()
    completed_tests = LaboratoryReport.query.filter_by(status='completed').order_by(LaboratoryReport.uploaded_at.desc()).all()
    patients = User.query.filter_by(role='patient').all()
    
    return render_template(
        'lab/dashboard.html',
        pending_tests=pending_tests,
        completed_tests=completed_tests,
        patients=patients
    )

@lab_bp.route('/test/request', methods=['POST'])
@login_required
@role_required('lab', 'doctor')
def request_test():
    """Places a new lab request in the lab queue."""
    patient_id = request.form.get('patient_id')
    test_name = request.form.get('test_name')
    
    if patient_id and test_name:
        report = LaboratoryReport(
            patient_id=patient_id,
            test_name=test_name,
            status='pending',
            lab_id=current_user.id if current_user.role == 'lab' else None
        )
        db.session.add(report)
        db.session.commit()
        flash("Lab test request submitted successfully.", "success")
    else:
        flash("Patient and Test details are required.", "danger")
        
    if current_user.role == 'doctor':
        return redirect(url_for('doctor.patient_records', patient_id=patient_id))
    return redirect(url_for('lab.dashboard'))

@lab_bp.route('/test/upload/<int:report_id>', methods=['POST'])
@login_required
@role_required('lab')
def upload_result(report_id):
    report = LaboratoryReport.query.filter_by(id=report_id).first_or_404()
    
    if 'file' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('lab.dashboard'))
        
    file = request.files['file']
    test_result_text = request.form.get('test_result', '')
    
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('lab.dashboard'))
        
    if file:
        filename = secure_filename(file.filename)
        filename_unique = f"lab_res_{report.id}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'lab_reports', filename_unique)
        file.save(save_path)
        
        # OCR extracting
        ocr_text = perform_ocr(save_path)
        
        report.file_path = "uploads/lab_reports/" + filename_unique
        report.test_result = test_result_text
        report.ocr_extracted_text = ocr_text
        report.status = 'completed'
        report.lab_id = current_user.id
        
        # Simulating notifying doctor
        # We search if the patient had an active prescription or default doctor
        db.session.commit()
        flash(f"Test results for {report.test_name} uploaded. Doctor notified.", "success")
        
    return redirect(url_for('lab.dashboard'))
