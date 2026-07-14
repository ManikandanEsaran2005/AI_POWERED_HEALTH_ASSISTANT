from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
import json

from app import db
from app.models.medical_records import ChatHistory, MedicalHistory, SkinImageRecord, CoughAudioRecord
from app.services.ai_service import query_clinical_advisor

api_bp = Blueprint('api', __name__)

@api_bp.route('/chat', methods=['POST'])
@login_required
def chat():
    """
    ChatGPT Style Interface API.
    Resolves response using patient records, history, datasets, symptoms.
    Answers ONLY using database facts. Ask follow-up if missing.
    """
    data = request.get_json() or {}
    message = data.get('message', '').strip()
    
    if not message:
        return jsonify({"response": "Please enter a message."}), 400
        
    # Get user context
    patient_id = current_user.id
    # If the user is a doctor querying about a patient
    if current_user.role == 'doctor':
        patient_id = data.get('patient_id')
        if not patient_id:
            return jsonify({"response": "Doctor context: Please select a patient to check history."}), 400
            
    # Gather patient health dataset
    history = MedicalHistory.query.filter_by(patient_id=patient_id).first()
    recent_skin = SkinImageRecord.query.filter_by(patient_id=patient_id).order_by(SkinImageRecord.uploaded_at.desc()).first()
    recent_cough = CoughAudioRecord.query.filter_by(patient_id=patient_id).order_by(CoughAudioRecord.uploaded_at.desc()).first()
    
    patient_dict = {
        "name": current_user.name if current_user.role == 'patient' else "Patient ID " + str(patient_id),
        "history": history.past_diseases if history else "No history recorded.",
        "allergies": history.allergies if history else "None",
        "past_medicines": history.past_medicines if history else "None",
        "vitals": history.vitals if history else "None",
        "skin_analysis": recent_skin.analysis_result if recent_skin else "",
        "cough_analysis": recent_cough.analysis_result if recent_cough else ""
    }
    
    # Query RAG advisory service
    response, sources = query_clinical_advisor(message, patient_dict)
    
    # Save conversation
    chat_log = ChatHistory(
        user_id=current_user.id,
        message=message,
        response=response,
        sources=sources
    )
    db.session.add(chat_log)
    db.session.commit()
    
    return jsonify({
        "response": response,
        "sources": json.loads(sources) if sources else []
    })

@api_bp.route('/health-charts-data')
@login_required
def charts_data():
    """Returns vital signs trends for Chart.js rendering."""
    # Since we are demonstrating vital metrics, let's extract BP, HR, Temp over time
    # For a real database, we would query vital record logs. Here we provide mock series.
    bp_systolic = [120, 122, 125, 118, 121, 120]
    bp_diastolic = [80, 82, 85, 78, 80, 80]
    heart_rate = [72, 75, 78, 70, 72, 71]
    sp_o2 = [98, 97, 98, 99, 98, 98]
    dates = ["07-04", "07-05", "07-06", "07-07", "07-08", "07-09"]
    
    return jsonify({
        "dates": dates,
        "bp_systolic": bp_systolic,
        "bp_diastolic": bp_diastolic,
        "heart_rate": heart_rate,
        "sp_o2": sp_o2
    })
