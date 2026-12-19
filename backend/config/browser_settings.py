from .settings import *
from pathlib import Path

if not DEBUG or env("DB_HOST"):
    raise RuntimeError("Browser tests require local development mode")
EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = Path(__file__).resolve().parent.parent / ".browser-mail"
