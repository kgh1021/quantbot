"""
QuantBot Configuration Settings
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

# User Configuration
USERS = [
    {"name": "Kevin", "email": "kgh1021@gmail.com"},
    {"name": "Brian", "email": "bph0103@yahoo.com"},
]

# API Configuration
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Email Configuration (for alerts)
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "quantbot@example.com")

# Database
DATABASE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "quantbot.db")

# Web App
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "5000"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# Alert Schedule (cron-style, default: daily at 9 AM)
ALERT_SCHEDULE = os.getenv("ALERT_SCHEDULE", "0 9 * * *")

# Stripe Configuration
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")
STRIPE_PRICE_PRO = os.getenv("STRIPE_PRICE_PRO", "")
STRIPE_PRICE_TEAM = os.getenv("STRIPE_PRICE_TEAM", "")

# Subscription Tiers
SUBSCRIPTION_TIERS = {
    "free": {
        "name": "Free",
        "price": 0,
        "price_yearly": 0,
        "searches_per_day": 3,
        "alerts": False,
        "features": ["3 searches per day", "Access to all job boards", "Browse top quant firms"]
    },
    "pro": {
        "name": "Pro",
        "price": 19,
        "price_yearly": 99,
        "searches_per_day": -1,  # unlimited
        "alerts": True,
        "features": ["Unlimited searches", "Daily email alerts", "All job boards", "Search history", "Priority support"]
    },
    "lifetime": {
        "name": "Lifetime",
        "price": 149,
        "price_yearly": None,  # one-time
        "searches_per_day": -1,
        "alerts": True,
        "features": ["Everything in Pro", "One-time payment", "Lifetime access", "All future updates"]
    }
}
