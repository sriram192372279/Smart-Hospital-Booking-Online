import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'smart_hospital_secret_key_2026')
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'hospital_booking_db')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    SQLITE_DB = 'hospital.db'
    USE_SQLITE_FALLBACK = True
    FIREBASE_PROJECT_ID = os.getenv('FIREBASE_PROJECT_ID', 'sriram-project-1-aea78')
    FIREBASE_SERVICE_ACCOUNT = os.getenv('FIREBASE_SERVICE_ACCOUNT', 'serviceAccountKey.json')
