import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'smart_hospital_secret_key_2026')
    FIREBASE_PROJECT_ID = os.getenv('FIREBASE_PROJECT_ID', 'sriram-project-1-aea78')
    FIREBASE_SERVICE_ACCOUNT = os.getenv('FIREBASE_SERVICE_ACCOUNT', 'serviceAccountKey.json')
