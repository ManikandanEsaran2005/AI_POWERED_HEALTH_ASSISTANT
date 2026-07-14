from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
import json

from app import db
from app.models.medical_records import Prescription
from app.routes.auth import role_required

pharmacy_bp = Blueprint('pharmacy', __name__)

# Sample Stock Database (Generic Alternatives)
GENERIC_ALTERNATIVES = {
    "lipitor": ("Atorvastatin", "Cholesterol levels control", "In stock"),
    "amoxil": ("Amoxicillin", "Bacterial antibiotic", "In stock"),
    "augmentin": ("Amoxicillin-Clavulanate", "Broad spectrum antibiotic", "In stock"),
    "albuterol": ("Salbutamol", "Asthma bronchodilator", "In stock"),
    "nexium": ("Esomeprazole", "Proton pump inhibitor (acid reflux)", "In stock"),
    "zoloft": ("Sertraline", "Antidepressant (SSRI)", "Low stock"),
    "panadol": ("Paracetamol / Acetaminophen", "Analgesic & Antipyretic", "In stock"),
    "aspirin": ("Acetylsalicylic Acid", "Anticoagulant & Pain Relief", "In stock"),
    "warfarin": ("Coumadin", "Anticoagulant", "In stock"),
}

@pharmacy_bp.route('/dashboard')
@login_required
@role_required('pharmacy')
def dashboard():
    # Return lists of stock and verifications
    verified_prescriptions = Prescription.query.filter_by(is_verified_by_pharmacy=True).order_by(Prescription.verified_at.desc()).all()
    return render_template(
        'pharmacy/dashboard.html',
        generic_stock=GENERIC_ALTERNATIVES,
        verified_prescriptions=verified_prescriptions
    )

@pharmacy_bp.route('/verify/<int:prescription_id>', methods=['GET', 'POST'])
@login_required
@role_required('pharmacy', 'patient')
def verify_prescription(prescription_id):
    prescription = Prescription.query.filter_by(id=prescription_id).first_or_404()
    meds_list = []
    try:
        meds_list = json.loads(prescription.medications)
    except Exception:
        # Fallback if plain text format
        meds_list = [{"name": prescription.medications, "dosage": "", "frequency": "", "duration": ""}]
        
    if request.method == 'POST' and current_user.role == 'pharmacy':
        prescription.is_verified_by_pharmacy = True
        prescription.verified_at = datetime.utcnow()
        db.session.commit()
        
        flash(f"Prescription ID #{prescription.id} verified successfully.", "success")
        return redirect(url_for('pharmacy.dashboard'))
        
    return render_template(
        'pharmacy/verify.html',
        prescription=prescription,
        meds_list=meds_list
    )

@pharmacy_bp.route('/generic-lookup', methods=['GET'])
@login_required
@role_required('pharmacy', 'patient', 'doctor')
def generic_lookup():
    query = request.args.get('q', '').strip().lower()
    if not query:
        return jsonify([])
        
    results = []
    # Search brand name or generic name matches
    for brand, details in GENERIC_ALTERNATIVES.items():
        generic, usage, stock = details
        if query in brand or query in generic.lower() or query in usage.lower():
            results.append({
                "brand": brand.capitalize(),
                "generic": generic,
                "usage": usage,
                "stock": stock
            })
            
    return jsonify(results)
