import unittest
from flask import current_app
from app import create_app, db
from app.models.user import User
from app.services.ai_service import check_drug_interactions, check_allergies, search_knowledge_base, load_initial_knowledge_base
from config import Config

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

class AIDoctorTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        
        # Seed knowledge dataset within app context
        load_initial_knowledge_base()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_password_hashing(self):
        user = User(name="Test Patient", email="test@patient.com")
        user.set_password("secure_pass_123")
        self.assertTrue(user.check_password("secure_pass_123"))
        self.assertFalse(user.check_password("wrong_password"))

    def test_drug_interactions(self):
        # Aspirin + Warfarin should trigger alert
        warnings = check_drug_interactions(["aspirin", "warfarin", "vitamin C"])
        self.assertEqual(len(warnings), 1)
        self.assertIn("severe risk of bleeding", warnings[0].lower())

        # Healthy mix (no interactions)
        warnings_clean = check_drug_interactions(["vitamin C", "amoxicillin"])
        self.assertEqual(len(warnings_clean), 0)

    def test_allergy_warnings(self):
        # Patient is allergic to penicillin, prescribed amoxicillin (a beta-lactam)
        warnings = check_allergies(["amoxicillin"], "penicillin, pollen")
        self.assertEqual(len(warnings), 1)
        self.assertIn("allergy alert", warnings[0].lower())

        # No allergy matches
        warnings_clean = check_allergies(["aspirin"], "penicillin")
        self.assertEqual(len(warnings_clean), 0)

    def test_rag_seeding_and_search(self):
        # Check that semantic/keyword search finds topics
        results = search_knowledge_base("asthma dry cough")
        self.assertTrue(len(results) > 0)
        self.assertIn("asthma", results[0]["topic"].lower() + " " + results[0]["content"].lower())

    def test_unauthorized_routes_redirect(self):
        client = self.app.test_client()
        response = client.get('/patient/dashboard')
        # Expect redirect to login since not authenticated
        self.assertEqual(response.status_code, 302)
        self.assertIn('/auth/login', response.location)
        
        response_chat = client.get('/chat/')
        self.assertEqual(response_chat.status_code, 302)
