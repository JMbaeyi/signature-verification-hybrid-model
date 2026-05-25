import os
import json

rag_dir = r"c:\Users\mbaey\Desktop\DESIGN AND IMPLEMENTATION OF A RAG POWERED CAREER ADVISORY SYSTEM"
api_file = os.path.join(rag_dir, "api_enhanced.py")
firebase_file = os.path.join(rag_dir, "firebase_account.json")

firebase_content = {
  "type": "service_account",
  "project_id": "rag-powered",
  "private_key_id": "ac78d9f2c07de8890dd8839e0811e40c9cb154e8",
  "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQDpHSAvEhc1I2x1\neEM1d9qK+b02XchITcmMPE00tMOZUoY3xuo6Y6Q75HMVajKtX++s6ucklKjghXWT\nWpHmqMxKEo21BlmLGDp97ULN6A7abisDvvb85Ld4ws4NoW4VCbmJFkb91sfEnumW\nuDv/FzIlf8dBptlDV6sVi/hL8JxNv8XL/TvZBXcRML5XJV5R/krlA9AJPbM68U64\nSdi7ZbkFcs2Z3l1KaOeFTzlSjYQckGfhJnshlyd+SFxPh2esJVkOsL7NXk+hGiFO\nLrqsLeG+aY3w2snjxSIR25s0TesXkCG6iaqxHrX4d7wqMM3w7fys8g203ClAI4oD\nzse+HqYtAgMBAAECggEAEiHeLKsh5lPmDiZs8TjBurOoSxVKYeK4aFG8c6Vn3YI0\nxxvlgOXaktS3OurdcZeXw1crjtsys5wjRB30YVZZ5Z0XLAXdazCsRA/zdU61RmTx\nWu48tKPEaFPxcSVQXw84QPiG9xxWF5jWHzofYz0rp7e5CQXwZQjprthfV5DUp5tl\nb4f22dsatTuagASKyOCzktLi96KywJxoR/Xy78IQS388pWrWFznksf1WKYeg+Wcb\ngebAq3MN+a4DKxT2O0i3JkxUGp9/eWeGoXU1uCtoFyvpOzu6g2cMy5eqV4a9pnNB\ndhFHf60MQIkcWpiOaANnl9NooIe0q1yyFkQT0js6gQKBgQD53uKfX54uPmBEPk3S\n+NK/ClbmRoYcOBrS3yPakayhaIT3ArTlY6QYLtS2wXhH6zCqC4RcothDOLJYM278\nQ01rg6CVhTpgzAdXbIYGstf37FRsb4Y3bJAWqOjscLqDunAz00MgBxL8jKiqYHJD\n94lJuuzEnEBkacOsx2YOtPv/IQKBgQDu1QMffPAR0RMUsLgRIKY1c3gK/wN3188O\niU4oD3VcXkMvzABuPVBSiFgvoNhx29SBXs1LqlU56J1J6NT5881geipfRQv5O4l4\noLvYJWek9UCmi4KV5AU1mF136kYXThSZ2p3cY77CQ4xmn25ON+ipNUONGIZZTFqr\nSWQMTNQBjQKBgDqoaTkSwFaIzB6ZJbnmMcspSTcrzSXowdtJCOixk/4cREKcfwzu\ntEH9FHCGwI7ZloYEyCDbFbvKHov4HxDXV+BqeRNAwHCi1QJf9qKx72NDNppyH+b4\n9GZtZqjC2fY8mUSBTtvA7WMePiYpGAn+nVsSp6yMJc2syoPQF5RSRmohAoGBANPD\nQYKg58gUZmO5EWv2VAkeufieBngzfN75tbflhP0Cg3YU3ujgKqETTYXliyThcvnG\nkicd/3VaIGSRMo3xs09w4rMYaLZzKMAxXH0ZJV3pK4rANmgrBsdvsqiJq94sGC4W\n3lO0iUZ8WDgB8u8duYiWtq+baDwzbE1lxHT3hh9dAoGBAJvjl7DijOjM/HK+SXX1\nLYwsBlw1FLw+yMzmq++YEA76Uddsk+EIFkZzXc2fWGpf0GIajWcoz00//ilbjWTF\nHq43oCNhnOTLNcOIErlCDDmKoVlCODvm7BeImAMphLXhUxsRnkfkp5PLOHhh0E/P\nSPZGnRrrn+cw+g36f86AyJww\n-----END PRIVATE KEY-----\n",
  "client_email": "firebase-adminsdk-fbsvc@rag-powered.iam.gserviceaccount.com",
  "client_id": "111895376509296984911",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-fbsvc%40rag-powered.iam.gserviceaccount.com",
  "universe_domain": "googleapis.com"
}

with open(firebase_file, "w") as f:
    json.dump(firebase_content, f, indent=2)

with open(api_file, "r", encoding="utf-8") as f:
    code = f.read()

replacement_code = """
# Initialize Firebase Admin
try:
    fb_creds_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_KEY")
    if fb_creds_json:
        cred = credentials.Certificate(json.loads(fb_creds_json))
        firebase_admin.initialize_app(cred)
        firebase_db = firestore.client()
        logger.info("✓ Firebase Admin initialized from env")
    elif os.path.exists("firebase_account.json"):
        cred = credentials.Certificate("firebase_account.json")
        firebase_admin.initialize_app(cred)
        firebase_db = firestore.client()
        logger.info("✓ Firebase Admin initialized from firebase_account.json")
    else:
        logger.warning("FIREBASE_SERVICE_ACCOUNT_KEY not found. Firebase features will be disabled.")
        firebase_db = None
except Exception as e:
    logger.warning(f"Could not initialize Firebase Admin: {e}")
    firebase_db = None
"""

old_code = """# Initialize Firebase Admin
try:
    fb_creds_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_KEY")
    if fb_creds_json:
        cred = credentials.Certificate(json.loads(fb_creds_json))
        firebase_admin.initialize_app(cred)
        firebase_db = firestore.client()
        logger.info("✓ Firebase Admin initialized")
    else:
        logger.warning("FIREBASE_SERVICE_ACCOUNT_KEY not found. Firebase features will be disabled.")
        firebase_db = None
except Exception as e:
    logger.warning(f"Could not initialize Firebase Admin: {e}")
    firebase_db = None"""

if old_code in code:
    code = code.replace(old_code, replacement_code.strip())
    with open(api_file, "w", encoding="utf-8") as f:
        f.write(code)
    print("Successfully updated api_enhanced.py and created firebase_account.json")
else:
    print("Could not find the target code in api_enhanced.py to replace.")
