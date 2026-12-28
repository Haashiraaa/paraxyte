"""Settings of a small blog, full of mistakes on purpose."""
import os

SECRET_KEY = "practice-only-not-a-real-key"
DEBUG = True
ALLOWED_HOSTS = ["*"]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
    }
}
