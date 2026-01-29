"""
Django settings for project4 project.
"""

import os
from celery.schedules import crontab
from datetime import timedelta

# --- BASE DIR ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ============================================================
# ⚙️ SECURITY SETTINGS
# ============================================================
SECRET_KEY = '13kl@xtukpwe&xj2xoysxe9_6=tf@f8ewxer5n&ifnd46+6$%8'
DEBUG =  False# 🚀 Set to False in production

FLW_PUBLIC_KEY = "FLWPUBK-05cb790b5c33add2020b30978854f845-X"
FLW_SECRET_KEY = "FLWSECK-cf00bbcdd961f8dc3a2cecba91111e1e-19b6d12e962vt-X"
FRONTEND_URL = "https://suqsphere.com"

# Terminal Africa (TShip API)
# Prefer env vars; fall back to current values for local dev.
TERMINAL_AFRICA_PUBLIC_KEY = "TEST" #os.environ.get("TERMINAL_AFRICA_PUBLIC_KEY", "")
TERMINAL_AFRICA_SECRET_KEY = "TEST" #os.environ.get("TERMINAL_AFRICA_SECRET_KEY", "")
# Preferred: single Bearer token from Terminal Africa dashboard/settings.
# Keep SECRET_KEY as fallback to avoid breaking existing deploys.
TERMINAL_AFRICA_TOKEN = "TEST" #os.environ.get("TERMINAL_AFRICA_TOKEN", "") or TERMINAL_AFRICA_SECRET_KEY

def _terminal_africa_default_base_url(public_key: str) -> str:
    pk = (public_key or "").strip()
    # Terminal Africa docs define the v1 API on api.terminal.africa.
    # Some accounts use test keys against the same host, so default to api.terminal.africa.
    # If you truly need sandbox, set TERMINAL_AFRICA_BASE_URL explicitly.
    _ = pk  # keep for future heuristics
    return "https://api.terminal.africa/v1"

TERMINAL_AFRICA_BASE_URL = "TEST" #os.environ.get(
    #"TERMINAL_AFRICA_BASE_URL",
    #_terminal_africa_default_base_url(TERMINAL_AFRICA_PUBLIC_KEY),
#)

ALLOWED_HOSTS = [
    'suqsphere.com', '10.202.37.66', '10.51.149.66', '10.32.97.66', '127.0.0.1', 
    'www.suqsphere.com', '13.60.34.232', '10.168.29.66',
      '192.168.0.202','10.219.198.66', 'localhost', '*'
]

# ============================================================
# 📦 INSTALLED APPS
# ============================================================
INSTALLED_APPS = [
    'daphne',
    'channels',
    'network.apps.NetworkConfig',  # Use AppConfig to enable auto-start Celery Beat in development
    'django_celery_results',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'rest_framework.authtoken',
]

# ============================================================
# 🧩 MIDDLEWARE
# ============================================================
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    # NOTE: Web lockdown removed so Django web routes (e.g. password reset) work normally.
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# ============================================================
# 🌐 REST FRAMEWORK / CORS
# ============================================================
ROOT_URLCONF = 'project4.urls'

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny']
}

CSRF_TRUSTED_ORIGINS = [
    'https://suqsphere.com',
    'https://www.suqsphere.com',
    'http://10.116.30.66:8000',
    'http://172.23.224.1:8000',
    'http://10.239.156.66:8000',
    'http://127.0.0.1:8000',
    'http://localhost:8000',
    # Note: These values must include the scheme (http:// or https://)
]

CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_HEADERS = [
    'access-control-allow-origin', 
    'content-type', 
    'x-csrftoken',
    'x-requested-with',
    'authorization',
    'accept',
    'accept-encoding',
]
CORS_ALLOW_METHODS = ['DELETE', 'GET', 'OPTIONS', 'PATCH', 'POST', 'PUT']
CORS_ALLOW_CREDENTIALS = True

# ============================================================
# 🧱 TEMPLATES
# ============================================================
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'network.custom_context_processors.my_groups_and_joined',
                'network.custom_context_processors.user_connections',
            ],
        },
    },
]

# ============================================================
# ⚙️ APPLICATION ROUTING
# ============================================================
WSGI_APPLICATION = 'project4.wsgi.application'
ASGI_APPLICATION = 'project4.asgi.application'

# ============================================================
# 🗄️ DATABASE CONFIGURATION
# ============================================================


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',  # ❗ Replace with PostgreSQL/MySQL in production if needed
        'NAME': os.path.join(BASE_DIR, 'db.sqlite3'),
    }
}

"""
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'suqsphere_db',
        'USER': 'suqsphere_user',
        'PASSWORD': 'Boolean@int95',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

"""
# ============================================================
# 👥 AUTH CONFIGURATION
# ============================================================
AUTH_USER_MODEL = "network.User"

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ============================================================
# 🌍 INTERNATIONALIZATION
# ============================================================
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_L10N = True
USE_TZ = True

# ============================================================
# 📧 EMAIL CONFIGURATION
# ============================================================
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = "smtp.hostinger.com"
EMAIL_PORT = 587  # TLS port
EMAIL_HOST_USER = "support@suqsphere.com"  # SMTP authentication username
EMAIL_HOST_PASSWORD = "Filani2025@"  # SMTP authentication password
EMAIL_USE_TLS = True  # Use TLS encryption
EMAIL_USE_SSL = False  # Don't use SSL (TLS is used instead)
# Note: DEFAULT_FROM_EMAIL can be different from EMAIL_HOST_USER
# Some SMTP servers allow sending from aliases when authenticated with main account
DEFAULT_FROM_EMAIL = 'support@suqsphere.com'  # Changed to match EMAIL_HOST_USER for better compatibility
SERVER_EMAIL = DEFAULT_FROM_EMAIL  # Email address used for error messages sent to admins
SUPPORT_EMAIL = 'support@suqsphere.com'  # Support email for reports and disputes

# ============================================================
# 🖼️ STATIC & MEDIA
# ============================================================
STATIC_URL = '/static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Source static files (checked by Django staticfiles finders)
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'static'),
]

# Collected static files (target of `python manage.py collectstatic`)
# Must NOT be the same as any directory in STATICFILES_DIRS.
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

# Production media URL - use full domain for absolute URLs
# This ensures video URLs work correctly in production
if not DEBUG:
    # In production, use the full domain
    MEDIA_URL_FULL = f"{FRONTEND_URL}{MEDIA_URL}"
else:
    # In development, will be built from request
    MEDIA_URL_FULL = None

# ============================================================
# 🚀 Celery Configuration (Production with Redis)
# ============================================================
CELERY_BROKER_URL = 'redis://127.0.0.1:6379/0'
CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/0'
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

# --- Development (use these only for local testing) ---
# CELERY_BROKER_URL = 'memory://'
# CELERY_RESULT_BACKEND = 'cache+memory://'

CELERY_BEAT_SCHEDULE = {
    'send-ai-daily-notifications': {
        'task': 'network.notifications.tasks.send_ai_motivation_notifications',  # Fixed: task name matches function name
        'schedule': timedelta(seconds=20),  # Runs every 20 seconds for testing (change back to crontab(hour=9, minute=0) for daily at 9 AM)
    },
    "send_market_update_notifications": {
        "task": "network.notifications.tasks.send_market_update_notifications",
        "schedule": crontab(hour=12, minute=0),
    },
}

# ============================================================
# 🔌 Channels / WebSocket Layer (Production with Redis)
# ============================================================

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [("127.0.0.1", 6379)],
        },
    },
}


"""
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# this forces URL generation to use HTTPS
USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
"""
# --- Development (InMemory) ---
"""
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
    }
}
"""

# ============================================================
# 🔒 ADDITIONAL SECURITY SETTINGS (Recommended)
# ============================================================

# ============================================================
# 📱 Mobile App Versioning (used by /api/app-version/)
# ============================================================
# Hardcoded values. Bump these when you publish a new Play Store / App Store binary.
#
# NOTE: Google/Apple do not allow silent installs of new binaries; users must accept updates
# (or enable auto-update in the store). For silent JS/asset updates, use expo-updates / EAS Update.

# Android (Play Store)
ANDROID_LATEST_VERSION_NAME = "2.1.1"
ANDROID_LATEST_VERSION_CODE = 28
# If a user is below this code, you can force them to update
ANDROID_MIN_SUPPORTED_VERSION_CODE = 28

# iOS (App Store) - optional, kept for future
IOS_LATEST_VERSION_NAME = "1.0.0"
IOS_LATEST_BUILD_NUMBER = 1
IOS_MIN_SUPPORTED_BUILD_NUMBER = 1
