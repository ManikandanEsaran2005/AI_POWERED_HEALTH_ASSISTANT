import os
import json
from app import db

# In-memory FAISS and SentenceTransformer variables for RAG
_KNOWLEDGE_BASE = []
_INDEX = None
_ENCODER = None

# Fallback basic semantic/keyword search if heavy ML libraries aren't installed
USE_FALLBACK = True

try:
    from sentence_transformers import SentenceTransformer
    import faiss
    import numpy as np
    USE_FALLBACK = False
except ImportError:
    print("[Warning] sentence-transformers or faiss is not installed. Using keyword search fallback.")

# Hardcoded Drug-Drug Interactions
DRUG_INTERACTIONS = {
    ("aspirin", "warfarin"): "Severe risk of bleeding. Both act as anticoagulants.",
    ("sildenafil", "nitroglycerin"): "Fatal drop in blood pressure. Co-administration is contraindicated.",
    ("acetaminophen", "alcohol"): "Increased risk of hepatotoxicity (liver damage).",
    ("ibuprofen", "aspirin"): "May decrease cardioprotective effects of aspirin and increase GI bleeding.",
    ("digoxin", "furosemide"): "Increased risk of digoxin toxicity due to hypokalemia caused by furosemide."
}

def load_initial_knowledge_base():
    """Generates and loads a baseline medical knowledge dataset for RAG lookup."""
    from flask import current_app
    dataset_dir = os.path.join(current_app.root_path, 'datasets')
    file_path = os.path.join(dataset_dir, 'medical_knowledge.json')
    
    # Initialize basic knowledge base if not exists
    if not os.path.exists(file_path):
        sample_knowledge = [
            {
                "topic": "Asthma Management Guidelines",
                "content": "For chronic dry cough or wheezing in patients with a history of asthma, verify inhaler compliance. Prescribe short-acting beta2-agonists (SABA) like Albuterol for rescue, and inhaled corticosteroids (ICS) for maintenance. Watch for allergy to sulfite excipients."
            },
            {
                "topic": "Drug Rash and Hives (Urticaria)",
                "content": "Acute skin rash with hives following new drug initiation suggest allergic reactions. Discontinue suspect drugs immediately (especially Penicillins or NSAIDs). Administer antihistamines (e.g., Cetirizine, Loratadine) or systemic corticosteroids in severe cases."
            },
            {
                "topic": "Diabetes Mellitus Glycemic Controls",
                "content": "Standard therapeutic goal for non-pregnant adult diabetics is HbA1c < 7.0%. First-line pharmacotherapy is Metformin 500mg-1000mg BID. Check renal function (eGFR > 30) before prescribing. Lifestyle requires low glycemic index diet and exercise."
            },
            {
                "topic": "Hypertension Guidelines",
                "content": "First-line agents for hypertension include ACE inhibitors (e.g., Lisinopril), ARBs (e.g., Losartan), Calcium Channel Blockers (e.g., Amlodipine), or thiazide diuretics. Check potassium levels regularly for ACE/ARBs. Goal is BP < 130/80 mmHg."
            },
            {
                "topic": "Acute Bronchitis Treatment",
                "content": "Bronchitis is predominantly viral. Antibiotics are NOT recommended unless secondary bacterial infection is suspected (purulent sputum, persistent high fever). Provide supportive care: cough suppressants, hydration, steam inhalation, and throat lozenges."
            }
        ]
        with open(file_path, 'w') as f:
            json.dump(sample_knowledge, f, indent=4)
            
    global _KNOWLEDGE_BASE
    with open(file_path, 'r') as f:
        _KNOWLEDGE_BASE = json.load(f)
        
    initialize_rag()

def initialize_rag():
    """Builds the FAISS vector index or prepares basic keyword search structures."""
    global _INDEX, _ENCODER
    if USE_FALLBACK:
        return
        
    try:
        print("Initializing FAISS Vector Search...")
        _ENCODER = SentenceTransformer('all-MiniLM-L6-v2')
        texts = [item['content'] for item in _KNOWLEDGE_BASE]
        embeddings = _ENCODER.encode(texts)
        dimension = embeddings.shape[1]
        
        _INDEX = faiss.IndexFlatL2(dimension)
        _INDEX.add(np.array(embeddings).astype('float32'))
        print("FAISS Indexing completed.")
    except Exception as e:
        print(f"[Error] Failed to initialize FAISS: {e}. Falling back to keyword search.")

def search_knowledge_base(query, top_k=2):
    """Searches medical knowledge base using semantic FAISS index or keyword fallback."""
    if not _KNOWLEDGE_BASE:
        return []
        
    if not USE_FALLBACK and _INDEX and _ENCODER:
        try:
            import numpy as np
            q_emb = _ENCODER.encode([query])
            distances, indices = _INDEX.search(np.array(q_emb).astype('float32'), top_k)
            results = []
            for i, idx in enumerate(indices[0]):
                if idx < len(_KNOWLEDGE_BASE):
                    results.append({
                        "topic": _KNOWLEDGE_BASE[idx]["topic"],
                        "content": _KNOWLEDGE_BASE[idx]["content"],
                        "score": float(distances[0][i])
                    })
            return results
        except Exception as e:
            print(f"RAG Search failed, fallback triggered: {e}")
            
    # Simple Keyword/TF-IDF mock fallback search
    results = []
    query_words = set(query.lower().split())
    for item in _KNOWLEDGE_BASE:
        content_lower = item['content'].lower() + " " + item['topic'].lower()
        match_count = sum(1 for word in query_words if word in content_lower)
        if match_count > 0:
            results.append({
                "topic": item["topic"],
                "content": item["content"],
                "score": match_count
            })
    # Sort by matches descending
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]

def check_drug_interactions(medications_list):
    """
    Checks list of medications for potential drug-drug interactions.
    medications_list: list of strings (medication names)
    """
    warnings = []
    meds_clean = [m.strip().lower() for m in medications_list]
    
    for i in range(len(meds_clean)):
        for j in range(i + 1, len(meds_clean)):
            m1, m2 = meds_clean[i], meds_clean[j]
            pair1 = (m1, m2)
            pair2 = (m2, m1)
            if pair1 in DRUG_INTERACTIONS:
                warnings.append(f"Interaction Alert ({m1.capitalize()} + {m2.capitalize()}): {DRUG_INTERACTIONS[pair1]}")
            elif pair2 in DRUG_INTERACTIONS:
                warnings.append(f"Interaction Alert ({m2.capitalize()} + {m1.capitalize()}): {DRUG_INTERACTIONS[pair2]}")
                
    return warnings

def check_allergies(medications_list, allergies_str):
    """
    Checks list of medications against patient allergies.
    allergies_str: comma-separated string of patient allergies.
    """
    if not allergies_str:
        return []
        
    warnings = []
    allergies = [a.strip().lower() for a in allergies_str.split(',')]
    
    # Simple keyword mapping for allergy groups
    allergy_mapping = {
        "penicillin": ["penicillin", "amoxicillin", "ampicillin", "piperacillin", "augmentin"],
        "sulfa": ["bactrim", "sulfamethoxazole", "dapsone"],
        "aspirin": ["aspirin", "ibuprofen", "naproxen", "nsaid"],
        "peanuts": ["arachis oil", "peanut oil"]
    }
    
    for med in medications_list:
        med_clean = med.strip().lower()
        for allergy in allergies:
            # Direct check
            if allergy in med_clean:
                warnings.append(f"Allergy Alert: Patient is allergic to {allergy.capitalize()} and was prescribed {med.capitalize()}.")
                continue
                
            # Class-based check
            if allergy in allergy_mapping:
                for triggering_med in allergy_mapping[allergy]:
                    if triggering_med in med_clean:
                        warnings.append(f"Allergy Alert: Patient is allergic to {allergy.capitalize()} (includes {triggering_med.capitalize()}) and was prescribed {med.capitalize()}.")
                        break
                        
    return warnings

def query_clinical_advisor(query, patient_history_dict):
    """
    Combines RAG context, patient records (symptoms, history, previous drugs, lab values),
    and creates clinical diagnostic support advice.
    """
    # 1. Search knowledge base (RAG)
    rag_results = search_knowledge_base(query)
    rag_text = ""
    for r in rag_results:
        rag_text += f"\n- [{r['topic']}]: {r['content']}"
        
    # 2. Extract clinical patient information
    patient_name = patient_history_dict.get('name', 'Patient')
    history = patient_history_dict.get('history', 'No prior medical history records.')
    allergies = patient_history_dict.get('allergies', 'None recorded.')
    past_meds = patient_history_dict.get('past_medicines', 'None recorded.')
    vitals = patient_history_dict.get('vitals', 'No recent vital records.')
    recent_cough = patient_history_dict.get('cough_analysis', '')
    recent_skin = patient_history_dict.get('skin_analysis', '')
    
    # 3. Simulate Clinical LLM Prompting & Response Generation
    # Since we are running locally, we generate structured clinical insight using expert logic.
    prompt_context = f"""
    [Clinical Support Engine]
    Patient Name: {patient_name}
    Allergies: {allergies}
    Prior History: {history}
    Past Medications: {past_meds}
    Recent Vitals: {vitals}
    Cough Insight: {recent_cough}
    Skin Insight: {recent_skin}
    RAG Guidelines: {rag_text}
    """
    
    # Formulate Clinical decision advice
    diagnostic_insights = []
    recommendations = []
    follow_ups = []
    
    query_lower = query.lower()
    
    # Symptomatic Analysis Logic
    if "cough" in query_lower or "breath" in query_lower or "bronchitis" in query_lower:
        diagnostic_insights.append("Symptom overlap with bronchial hyperresponsiveness or viral acute bronchitis.")
        if "asthma" in history.lower():
            diagnostic_insights.append("High correlation with Asthma exacerbation. Prior history includes Asthma.")
            recommendations.append("Assess current inhaler usage frequency. Optimize anti-inflammatory maintenance therapy (ICS).")
        else:
            recommendations.append("Focus on symptomatic control: throat hydration, rest. Avoid routine antibiotic prescribing for viral etiology.")
            
        if recent_cough:
            diagnostic_insights.append(f"Acoustic cough model indicators: {recent_cough}")
            
    elif "rash" in query_lower or "skin" in query_lower or "itch" in query_lower:
        diagnostic_insights.append("Dermatological reaction matching potential contact dermatitis or drug-induced urticaria.")
        if recent_skin:
            diagnostic_insights.append(f"Computer Vision skin model indicators: {recent_skin}")
        recommendations.append("Eliminate recent topical/systemic triggers. Consider short-course oral antihistamines (e.g., Cetirizine 10mg QD).")
        
    else:
        # Default generalized response referencing RAG
        diagnostic_insights.append("Non-specific symptom query. Reviewing guideline matching structures.")
        if rag_results:
            recommendations.append(f"Refer to established guidelines: {rag_results[0]['topic']}.")
        else:
            recommendations.append("Inquire further details on timeline, duration, triggers, and severity of symptoms.")
            
    # Check for allergy alarms in any potential meds query
    if "penicillin" in allergies.lower() and ("amoxicillin" in query_lower or "penicillin" in query_lower):
        recommendations.append("WARNING: Alternative antibiotic classes (e.g., Macrolides like Azithromycin) must be used. Avoid all beta-lactams.")
        
    # Build complete AI Doctor output response
    response_body = f"""### Clinical Decision Support Report (AI Assistant)
**Patient Profile:** {patient_name}  
**Primary Query:** "{query}"

---

#### 1. Clinical Impressions & Insights
{" ".join(f"- {d}" for d in diagnostic_insights) if diagnostic_insights else "- Symptoms are currently undergoing analysis. Monitor vitals closely."}

#### 2. Treatment & Management Strategy
{" ".join(f"- {r}" for r in recommendations) if recommendations else "- Encourage lifestyle modification, hydration, and restful sleep."}
{"- **Food Advice:** Focus on high-protein, anti-inflammatory diet (leafy greens, citrus, berries). Avoid allergens." if "cough" in query_lower or "fever" in query_lower else "- **Food Advice:** Low glycemic index, fiber-rich diets are recommended."}
- **Exercise/Lifestyle:** Moderate walking if vitals are stable. Avoid strenuous workouts during acute phase.

#### 3. Diagnostic & Follow-up Plan
- Check vitals daily: Blood Pressure, Temperature, SpO2.
- If symptoms persist past 7 days, proceed to general physician checkup.
- **Reference Guidelines used:** {", ".join(r['topic'] for r in rag_results) if rag_results else "General Clinical Protocols"}
"""
    
    sources_list = [r['topic'] for r in rag_results]
    return response_body.strip(), json.dumps(sources_list)
