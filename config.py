import os
from pathlib import Path


class Config:
    BASE_DIR = Path(__file__).resolve().parent
    ON_VERCEL = os.environ.get("VERCEL") == "1"
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        if ON_VERCEL:
            raise RuntimeError("Set SECRET_KEY in the Vercel project environment.")
        SECRET_KEY = "ordercheck-local-development-only"

    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    if not SQLALCHEMY_DATABASE_URI:
        if ON_VERCEL:
            SQLALCHEMY_DATABASE_URI = "sqlite:////tmp/ordercheck.db"
        else:
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{BASE_DIR / 'instance' / 'ordercheck.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    DEMO_LOGIN_ENABLED = os.environ.get(
        "ORDERCHECK_DEMO_LOGIN", "0" if ON_VERCEL else "1"
    ) == "1"
    QA_DASHBOARD_ENABLED = os.environ.get("ORDERCHECK_QA_DASHBOARD", "0") == "1"
    LOCAL_TIME_ZONE = "Asia/Kolkata"
