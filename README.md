# AI Doctor Prototype - Clinical Decision Support Platform

A modern, production-ready healthcare assistant platform that simulates an AI medical doctor. The system allows users to analyze clinical symptoms, parse PDF laboratory results (blood counts, vitals), transcribe and profile cough sounds, evaluate skin lesions via computer vision, and check prescriptions for real-time drug-drug interactions and user allergy conflicts.

## Project Structure
```
AI_Doctor_Prototype/
├── app/
│   ├── __init__.py           # Application Factory
│   ├── models/               # SQLAlchemy Database Models
│   │   ├── user.py           # Multi-role authentication (Patient, Doctor, Lab, Pharmacy, Admin)
│   │   └── medical_records.py# Clinical timelines, prescriptions, OCR/audio records
│   ├── routes/               # Blueprints for user interfaces and REST APIs
│   │   ├── auth.py           # OTP, secure sessions, JWTs
│   │   ├── patient.py        # Patient timeline and files uploader
│   │   ├── doctor.py         # Clinician dashboards & interactive prescription builders
│   │   ├── lab.py            # Diagnostic testing queues
│   │   ├── pharmacy.py       # Stock checking & QR prescription verifier
│   │   ├── admin.py          # User management directory & system diagnostics
│   │   └── api.py            # AI Chatbot & Chart endpoints
│   ├── services/             # Core AI and processing logic
│   │   ├── ai_service.py     # RAG, FAISS database search, allergy/drug interaction checks
│   │   ├── cv_service.py     # OpenCV preprocessing + PyTorch skin classifier
│   │   ├── audio_service.py  # Audio waveform parser + Whisper speech transcription
│   │   └── ocr_service.py    # EasyOCR + Tesseract text recognizers
│   ├── static/               # Assets (CSS/JS)
│   │   ├── css/main.css      # Custom dark/cyan glassmorphism theme stylesheet
│   │   └── js/               # Chart rendering & chatbot interface scripts
│   ├── templates/            # HTML Views & Components
│   └── datasets/             # RAG knowledge base database
├── uploads/                  # Temporary file repository (prescriptions, audio, images)
├── tests/                    # Automation test cases (testing auth, AI warnings, RAG lookups)
├── config.py                 # Core configurations (with automatic SQLite fallback)
├── run.py                    # Root entrypoint file
└── requirements.txt          # Package dependencies
```

## Setup & Execution

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

*Note: Heavy ML libraries (PyTorch, Whisper, FAISS, EasyOCR) are gracefully fallback-stubbed if they are missing or if local GPU drivers aren't available, keeping the app immediately runnable out-of-the-box.*

### 2. Configure Environment (Optional)
To use MySQL instead of the default SQLite instance, configure `.env`:
```env
MYSQL_USER=your_user
MYSQL_PASSWORD=your_password
MYSQL_HOST=localhost
MYSQL_DB=ai_doctor_prototype
```

### 3. Run the App
```bash
python run.py
```
Upon execution, database tables are auto-created, mock knowledge base files are compiled, and a local demo database is seeded. Open your browser and navigate to:
[http://localhost:5000](http://localhost:5000)

## Demo Accounts (Seeded)
Use these credentials to log into different dashboards:
- **Patient Dashboard**: `patient@aidoctor.com` / `patient123`
- **Doctor Dashboard**: `doctor@aidoctor.com` / `doctor123`
- **Lab Dashboard**: `lab@aidoctor.com` / `lab123`
- **Pharmacy Dashboard**: `pharmacy@aidoctor.com` / `pharmacy123`
- **Admin Dashboard**: `admin@aidoctor.com` / `admin123`

## Running Automated Tests
Execute the unit tests verifying model constraints and RAG lookups:
```bash
python -m unittest discover -s tests
```
