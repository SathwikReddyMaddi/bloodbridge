import os
from datetime import timedelta

env = os.environ.get
DEBUG = env("PRODUCTION") != "1"
SECRET_KEY = env("SECRET_KEY") or (
    "development-only-unsafe-key-bloodbridge" if DEBUG else os.environ["SECRET_KEY"]
)
ALLOWED_HOSTS = env("HOSTS", "localhost,127.0.0.1").split(",")
ROOT_URLCONF = "config.urls"
STATIC_URL = "/static/"
STATIC_ROOT = "staticfiles"
INSTALLED_APPS = [
    "django.contrib." + x
    for x in "admin auth contenttypes sessions messages staticfiles".split()
] + [
    "bridge",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
]
AUTH_USER_MODEL = "bridge.User"
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [
    dict(
        BACKEND="django.template.backends.django.DjangoTemplates",
        APP_DIRS=True,
        OPTIONS=dict(
            context_processors=[
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        ),
    )
]
DATABASES = {
    "default": (
        dict(
            ENGINE="django.db.backends.postgresql",
            HOST=env("DB_HOST"),
            NAME="bridge",
            USER="bridge",
            PASSWORD=env("DB_PASSWORD"),
        )
        if env("DB_HOST")
        else dict(ENGINE="django.db.backends.sqlite3", NAME="local.sqlite3")
    )
}
USE_TZ = True
TIME_ZONE = "Asia/Kolkata"
REST_FRAMEWORK = dict(
    DEFAULT_AUTHENTICATION_CLASSES=[
        "rest_framework_simplejwt.authentication.JWTAuthentication"
    ],
    DEFAULT_PERMISSION_CLASSES=["rest_framework.permissions.IsAuthenticated"],
    DEFAULT_SCHEMA_CLASS="drf_spectacular.openapi.AutoSchema",
    DEFAULT_THROTTLE_CLASSES=[
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    DEFAULT_THROTTLE_RATES=dict(anon="30/min", user="180/min"),
)
SIMPLE_JWT = dict(
    ROTATE_REFRESH_TOKENS=True,
    BLACKLIST_AFTER_ROTATION=True,
    CHECK_REVOKE_TOKEN=True,
    ACCESS_TOKEN_LIFETIME=timedelta(minutes=5),
)
EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
    if DEBUG
    else "django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = env("SMTP_HOST", "localhost")
EMAIL_HOST_USER = DEFAULT_FROM_EMAIL = env("SMTP_USER", "demo@example.invalid")
EMAIL_HOST_PASSWORD = env("SMTP_PASSWORD", "")
EMAIL_USE_TLS = True
EMAIL_PORT = 587
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
CELERY_BROKER_URL = env("REDIS_URL")
CELERY_TASK_ALWAYS_EAGER = not CELERY_BROKER_URL
CELERY_TASK_TIME_LIMIT = 90
CELERY_BEAT_SCHEDULE = {
    "scan": dict(
        task="bridge.tasks.scan", schedule=60, options={"queue": "maintenance"}
    )
}
if CELERY_BROKER_URL:
    CACHES = {
        "default": dict(
            BACKEND="django.core.cache.backends.redis.RedisCache",
            LOCATION=CELERY_BROKER_URL,
        )
    }
    CHANNEL_LAYERS = {
        "default": dict(
            BACKEND="channels_redis.core.RedisChannelLayer",
            CONFIG={"hosts": [CELERY_BROKER_URL]},
        )
    }
else:
    CHANNEL_LAYERS = {"default": dict(BACKEND="channels.layers.InMemoryChannelLayer")}
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
if not DEBUG and (not env("DB_HOST") or not CELERY_BROKER_URL):
    raise RuntimeError("Postgres and Redis required")

if DEBUG:
    CSRF_TRUSTED_ORIGINS = [
        f"http://{host}:{port}"
        for host in ("localhost", "127.0.0.1")
        for port in (5173, 5191)
    ]
