import os

from app import create_app
from scripts.seed_data import seed_demo_data


app = create_app()
if os.environ.get("VERCEL") == "1" and os.environ.get("ORDERCHECK_DEMO_LOGIN") == "1":
    seed_demo_data(app)
