import firebase_admin
from firebase_admin import credentials, firestore
from Saarathiaiproject.settings import FB_ADMIN_PATH

if not firebase_admin._apps:
    cred = credentials.Certificate(FB_ADMIN_PATH)
    firebase_admin.initialize_app(cred)
db = firestore.client()
