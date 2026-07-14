from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_required, current_user
import os

from app import db
from app.models.user import User
from app.models.medical_records import ChatHistory, SkinImageRecord, CoughAudioRecord
from app.routes.auth import role_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/dashboard')
@login_required
@role_required('admin', 'super_admin')
def dashboard():
    # Fetch Platform Statistics
    patient_count = User.query.filter_by(role='patient').count()
    doctor_count = User.query.filter_by(role='doctor').count()
    lab_count = User.query.filter_by(role='lab').count()
    pharmacy_count = User.query.filter_by(role='pharmacy').count()
    
    chat_count = ChatHistory.query.count()
    skin_count = SkinImageRecord.query.count()
    cough_count = CoughAudioRecord.query.count()
    
    users = User.query.order_by(User.created_at.desc()).all()
    
    # Audit log mock values
    audit_logs = [
        {"timestamp": "2026-07-09 11:45", "user": "Dr. Sarah Connor", "action": "Created Prescription ID #4"},
        {"timestamp": "2026-07-09 11:15", "user": "Alpha Labs Inc", "action": "Uploaded CBC Test results for Patient John Doe"},
        {"timestamp": "2026-07-09 10:30", "user": "John Doe", "action": "Analyzed skin image via AI model - Result: Dermatitis"},
        {"timestamp": "2026-07-09 09:20", "user": "City Pharma Solutions", "action": "Verified prescription verification QR code for John Doe"}
    ]
    
    return render_template(
        'admin/dashboard.html',
        patient_count=patient_count,
        doctor_count=doctor_count,
        lab_count=lab_count,
        pharmacy_count=pharmacy_count,
        chat_count=chat_count,
        skin_count=skin_count,
        cough_count=cough_count,
        users=users,
        audit_logs=audit_logs
    )

@admin_bp.route('/user/delete/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin', 'super_admin')
def delete_user(user_id):
    if user_id == current_user.id:
        flash("You cannot delete your own administrative account.", "danger")
        return redirect(url_for('admin.dashboard'))
        
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    
    flash(f"User {user.name} ({user.role}) has been deleted from the database.", "success")
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/user/verify/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin', 'super_admin')
def verify_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_verified = True
    db.session.commit()
    
    flash(f"User {user.name} has been marked as verified.", "success")
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/system-monitoring')
@login_required
@role_required('admin', 'super_admin')
def monitoring():
    # Mock system resource allocation
    import sys
    stats = {
        "python_version": sys.version,
        "os_platform": sys.platform,
        "db_uri": current_app.config['SQLALCHEMY_DATABASE_URI'].split('@')[-1] if '@' in current_app.config['SQLALCHEMY_DATABASE_URI'] else 'sqlite:///ai_doctor.db',
        "upload_folder_size": get_folder_size(current_app.config['UPLOAD_FOLDER'])
    }
    return render_template('admin/monitoring.html', stats=stats)

def get_folder_size(folder_path):
    total_size = 0
    if os.path.exists(folder_path):
        for dirpath, dirnames, filenames in os.walk(folder_path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                total_size += os.path.getsize(fp)
    # Format size
    for unit in ['B', 'KB', 'MB', 'GB']:
        if total_size < 1024.0:
            return f"{total_size:.2f} {unit}"
        total_size /= 1024.0
    return f"{total_size:.2f} TB"
