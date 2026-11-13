"""
Django settings for project4 project.
"""

import os
from celery.schedules import crontab
from datetime import timedelta

# --- BASE DIR ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Artisan web SPA — served at /artisan/
ARTISAN_FRONTEND_DIST = (os.environ.get("ARTISAN_FRONTEND_DIST") or "").strip() or os.path.join(
    BASE_DIR, "handy-pros-africa", "dist"
)

# Platform web SPA — social, market, gigs at /app/
PLATFORM_WEB_FRONTEND_DIST = (os.environ.get("PLATFORM_WEB_FRONTEND_DIST") or "").strip() or os.path.join(
    BASE_DIR, "platform-web", "dist"
)

# 1448 Hire (Vite SPA): `python manage.py build_hire` writes here; Django serves it at /hire/.
HIRE_FRONTEND_DIST = (os.environ.get("HIRE_FRONTEND_DIST") or "").strip() or os.path.join(
    BASE_DIR, "handy-pros-africa", "dist"
)

# Load .env from project root (e.g. DB_* on production). python-dotenv is in requirements.txt.
try:
    from dotenv import load_dotenv

    load_dotenv(os.path.join(BASE_DIR, ".env"))
except ImportError:
    pass

# TLS for SMTP (and other HTTPS): some Python/macOS setups fail Hostinger verification unless a
# modern CA bundle is used. Mirrors `export SSL_CERT_FILE=$(python -c "import certifi; ...")`.
# Override by setting SSL_CERT_FILE in the environment before starting Django.
if not (os.environ.get("SSL_CERT_FILE") or "").strip():
    try:
        import certifi

        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    except ImportError:
        pass

# ============================================================
# ⚙️ SECURITY SETTINGS
# ============================================================
SECRET_KEY = '13kl@xtukpwe&xj2xoysxe9_6=tf@f8ewxer5n&ifnd46+6$%8'
DEBUG = os.environ.get("DEBUG", "0").strip().lower() in ("1", "true", "yes")

FRONTEND_URL = "https://fourteenfortyeight.com"

# Embedly (wallet / virtual account). Auth uses x-api-key from the merchant dashboard (APIs & Integration),
# not the dashboard login. Set EMBEDLY_API_KEY and EMBEDLY_ORGANIZATION_ID in the environment (never commit keys).
# Merchant UI: https://merchant-waas-dashboard.embedly.ng/ — WaaS REST API defaults to waas-prod unless overridden.
# Docs: https://developer.embedly.ng/home/authentication
EMBEDLY_API_KEY = (os.environ.get("EMBEDLY_API_KEY") or "").strip()
EMBEDLY_ORGANIZATION_ID = (os.environ.get("EMBEDLY_ORGANIZATION_ID") or "").strip()
# Legacy Flutterwave card checkout (webhook verification only; market uses wallet).
FLW_SECRET_KEY = (os.environ.get("FLW_SECRET_KEY") or "").strip()
EMBEDLY_USE_STAGING = os.environ.get("EMBEDLY_USE_STAGING", "false").lower() in ("1", "true", "yes")
# Operator gate for hidden payout entry in wallet screen.
EMBEDLY_OPERATOR_ACCESS_PASSWORD = (os.environ.get("EMBEDLY_OPERATOR_ACCESS_PASSWORD") or "").strip()
# Wallet credit alert recipient(s), comma-separated. Defaults to requested recipient.
EMBEDLY_WALLET_CREDIT_ALERT_EMAILS = [
    e.strip()
    for e in (os.environ.get("EMBEDLY_WALLET_CREDIT_ALERT_EMAILS") or "lucassam24@gmail.com").split(",")
    if e.strip()
]
# Temporary backward-compat switch: allow legacy clients that don't send
# wallet_terms_accepted during registration. Set false after app adoption.
WALLET_TERMS_ALLOW_LEGACY_MISSING = os.environ.get(
    "WALLET_TERMS_ALLOW_LEGACY_MISSING",
    "true",
).lower() in ("1", "true", "yes")
EMBEDLY_MERCHANT_DASHBOARD_URL = (
    os.environ.get("EMBEDLY_MERCHANT_DASHBOARD_URL") or "https://merchant-waas-dashboard.embedly.ng/"
).strip()
# NUBAN / bank transfer title prefix; Embedly individual name is appended as "{prefix} / {name}" for the app.
EMBEDLY_WALLET_ACCOUNT_TITLE_PREFIX = (
    os.environ.get("EMBEDLY_WALLET_ACCOUNT_TITLE_PREFIX") or "1448 LTD"
).strip()
# Optional override for WaaS API origin (defaults: waas-staging vs waas-prod). Dashboard URL is not the API host.
EMBEDLY_WAAS_API_HOST = (os.environ.get("EMBEDLY_WAAS_API_HOST") or "").strip().rstrip("/")
# When true (default: same as staging), missing/invalid email or non‑NG phone get unique sample values for Embedly only.
_syn_fb = (os.environ.get("EMBEDLY_SYNTHETIC_CONTACT_FALLBACK") or "").strip().lower()
if _syn_fb in ("1", "true", "yes"):
    EMBEDLY_SYNTHETIC_CONTACT_FALLBACK = True
elif _syn_fb in ("0", "false", "no"):
    EMBEDLY_SYNTHETIC_CONTACT_FALLBACK = False
else:
    EMBEDLY_SYNTHETIC_CONTACT_FALLBACK = EMBEDLY_USE_STAGING
# Payout / WaaS: use the Embedly currency UUID. Plain "NGN" is invalid for payout; leave unset to auto-resolve.
EMBEDLY_NGN_CURRENCY_ID = (os.environ.get("EMBEDLY_NGN_CURRENCY_ID") or "").strip()
EMBEDLY_NIGERIA_COUNTRY_ID = (os.environ.get("EMBEDLY_NIGERIA_COUNTRY_ID") or "").strip()
EMBEDLY_INDIVIDUAL_CUSTOMER_TYPE_ID = (os.environ.get("EMBEDLY_INDIVIDUAL_CUSTOMER_TYPE_ID") or "").strip()
EMBEDLY_DEFAULT_DOB = os.environ.get("EMBEDLY_DEFAULT_DOB", "1990-01-15T00:00:00")
EMBEDLY_PASSPORT_PLACEHOLDER_URL = os.environ.get(
    "EMBEDLY_PASSPORT_PLACEHOLDER_URL",
    f"{FRONTEND_URL.rstrip('/')}/static/landing/favicon.png",
)
# Staging: Embedly requires KYC before wallet creation; default BVN matches Embedly docs playground.
EMBEDLY_STAGING_AUTO_BVN = os.environ.get("EMBEDLY_STAGING_AUTO_BVN", "true").lower() in ("1", "true", "yes")
# Staging sandbox BVNs (comma-separated). Embedly may reject reuse of the same test BVN across customers; we try each in order.
_bvn_pool_raw = os.environ.get("EMBEDLY_STAGING_BVN_POOL", "").strip()
if _bvn_pool_raw:
    EMBEDLY_STAGING_BVN_POOL = [x.strip() for x in _bvn_pool_raw.split(",") if x.strip()]
else:
    EMBEDLY_STAGING_BVN_POOL = [
        "22222222222",
        "33333333333",
        "44444444444",
        "55555555555",
        "66666666666",
        "77777777777",
        "88888888888",
        "99999999999",
        "10101010101",
        "12121212121",
    ]
# Single-BVN override still supported for custom pools of one entry
EMBEDLY_STAGING_BVN_VALUE = (os.environ.get("EMBEDLY_STAGING_BVN_VALUE") or "").strip()
# Payout API (inter-bank) — https://developer.embedly.ng/api-reference/payout — separate host from WaaS.
EMBEDLY_PAYOUT_API_BASE = (os.environ.get("EMBEDLY_PAYOUT_API_BASE") or "").strip().rstrip("/")
EMBEDLY_PAYOUT_API_KEY = (os.environ.get("EMBEDLY_PAYOUT_API_KEY") or "").strip()
# Embedly payout initiation sends callbacks here (must match dashboard “Webhook URL”).
# Override with EMBEDLY_PAYOUT_WEBHOOK_URL on the server if needed.
_DEFAULT_EMBEDLY_PAYOUT_WEBHOOK = "https://fourteenfortyeight.com/api/wallet/embedly/payout-webhook/"
EMBEDLY_PAYOUT_WEBHOOK_URL = (
    os.environ.get("EMBEDLY_PAYOUT_WEBHOOK_URL") or _DEFAULT_EMBEDLY_PAYOUT_WEBHOOK
).strip()
# When true, payout webhooks must include a valid x-embedly-signature (sha512 HMAC of raw body with payout API key).
EMBEDLY_PAYOUT_WEBHOOK_VERIFY = os.environ.get("EMBEDLY_PAYOUT_WEBHOOK_VERIFY", "true").lower() in (
    "1",
    "true",
    "yes",
)
# Staging-only: simulate payout outcome (Embedly inter-bank-transfer). Ignored in production.
EMBEDLY_PAYOUT_STAGING_STATUS = (os.environ.get("EMBEDLY_PAYOUT_STAGING_STATUS") or "").strip().lower()
# Optional: fixed Embedly wallet / VA number to debit for operator payouts (10 digits). If unset, debits the target user's VA.
EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER = (
    "".join(c for c in (os.environ.get("EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER") or "") if c.isdigit())
)[:32]
EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NAME = (os.environ.get("EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NAME") or "").strip()[:200]
# Organization hub VA (10 digits): wallet-to-wallet **receive** account and interbank **debit** account when set.
# Configure only in .env — clients never send the full number. Optional display name for Embedly payout API.
EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER = (
    "".join(c for c in (os.environ.get("EMBEDLY_ORGAN_HUB_ACCOUNT_NUMBER") or "") if c.isdigit())
)[:10]
EMBEDLY_ORGAN_HUB_ACCOUNT_NAME = (os.environ.get("EMBEDLY_ORGAN_HUB_ACCOUNT_NAME") or "").strip()[:200]
_payout_operator_ids_raw = (os.environ.get("EMBEDLY_WALLET_PAYOUT_OPERATOR_USER_IDS") or "").strip()
EMBEDLY_WALLET_PAYOUT_OPERATOR_USER_IDS = tuple(
    int(x) for x in _payout_operator_ids_raw.split(",") if x.strip().isdigit()
)
# Default avatar for notifications when user has no profile picture (1448 logo)
DEFAULT_AVATAR_URL = f"{FRONTEND_URL}/static/landing/favicon.png"

ALLOWED_HOSTS = [
    'fourteenfortyeight.com', 'www.fourteenfortyeight.com',
    'suqsphere.com', 'www.suqsphere.com',
    '10.142.156.38', "10.16.73.38", '10.16.73.38', '10.51.149.66', '10.32.97.66', '127.0.0.1',
    '10.124.104.66', '10.168.29.66', '172.20.10.12',
      '192.168.0.202', '192.168.0.50', '10.219.198.66', 'localhost', '*'
]

# ============================================================
# 📦 INSTALLED APPS
# ============================================================
INSTALLED_APPS = [
    'daphne',
    'channels',
    'ileyaorders.apps.IleyaordersConfig',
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
    'network.middleware.security_headers.SecurityHeadersMiddleware',
    'network.middleware.admin_ip_restrict.AdminIPRestrictMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    # NOTE: Web lockdown removed so Django web routes (e.g. password reset) work normally.
    'network.middleware.csrf_cookie.CsrfCookieReconcileMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'network.middleware.auth_token_cookie.AuthTokenCookieMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# ============================================================
# 🌐 REST FRAMEWORK / CORS
# ============================================================
ROOT_URLCONF = 'project4.urls'

REST_FRAMEWORK = {
    # Token first so the mobile app (Authorization: Token …) is authenticated even when
    # session cookies are not sent; Session still works for the browser.
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.AllowAny'],
    # API abuse protection: throttle both anonymous and authenticated clients.
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
        'rest_framework.throttling.ScopedRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '60/minute',
        'user': '120/minute',
        'checkout': '20/hour',
        'account_export': '3/day',
        'users_by_ids': '60/minute',
        'account_resume': '10/hour',
        # Bot signup protection (also requires Cloudflare Turnstile when configured)
        'register': '8/hour',
    },
    'EXCEPTION_HANDLER': 'network.api.exceptions.api_exception_handler',
}

if not DEBUG:
    REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = [
        'rest_framework.renderers.JSONRenderer',
    ]

# Comma-separated IPs allowed to access /admin/ (empty = no extra restriction).
_admin_ips = (os.environ.get("ADMIN_ALLOWED_IPS") or "").strip()
ADMIN_ALLOWED_IPS = [ip.strip() for ip in _admin_ips.split(",") if ip.strip()]

CSRF_TRUSTED_ORIGINS = [
    'https://fourteenfortyeight.com',
    'https://www.fourteenfortyeight.com',
    'https://suqsphere.com',
    'https://www.suqsphere.com',
    'http://10.142.156.38:8000',
    'http://172.23.224.1:8000',
    'http://10.239.156.66:8000',
    'http://10.41.188.38:8000',
    'http://10.16.73.38:8000',
    'http://127.0.0.1:8000',
    'http://localhost:8000',
    # Note: These values must include the scheme (http:// or https://)
]

# nginx terminates TLS and forwards to Daphne over a unix socket. Without this,
# Django treats POSTs as http:// and CSRF origin/referer checks fail with 403.
USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_FAILURE_VIEW = "network.views_csrf.csrf_failure"

CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = [
    "https://fourteenfortyeight.com",
    "https://www.fourteenfortyeight.com",
    "https://suqsphere.com",
    "https://www.suqsphere.com",
]
if DEBUG:
    CORS_ALLOWED_ORIGINS += [
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:8081",
        "http://localhost:8081",
    ]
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
# Production: set DB_HOST (and DB_NAME, DB_USER, DB_PASSWORD, DB_PORT) in .env or the process environment.
# Local dev: omit DB_HOST to use SQLite.
#
# On the production server, set REQUIRE_POSTGRES=1 (e.g. in systemd or .env) so Django will *refuse*
# to start if DB_HOST is missing — avoids accidentally running against SQLite when env failed to load.

_db_host = (os.environ.get("DB_HOST") or "").strip()
_require_pg = (os.environ.get("REQUIRE_POSTGRES") or "").strip().lower() in ("1", "true", "yes")
if _require_pg and not _db_host:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "REQUIRE_POSTGRES is enabled but DB_HOST is not set. "
        "PostgreSQL env vars are missing — fix .env / systemd EnvironmentFile and restart Daphne."
    )

if _db_host:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "suqsphere-db"),
            "USER": os.environ.get("DB_USER", "suqsphere_user"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": _db_host,
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.path.join(BASE_DIR, "db.sqlite3"),
        }
    }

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
# Local dev: export DJANGO_EMAIL_CONSOLE=1 to print mail to the console (no SMTP).
if os.environ.get('DJANGO_EMAIL_CONSOLE') == '1':
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.hostinger.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "true").lower() in ("1", "true", "yes")
EMAIL_USE_SSL = os.environ.get("EMAIL_USE_SSL", "false").lower() in ("1", "true", "yes")
# Note: DEFAULT_FROM_EMAIL can be different from EMAIL_HOST_USER
# Some SMTP servers allow sending from aliases when authenticated with main account
DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL",
    "support@fourteenfortyeight.com",
).strip()
PASSWORD_RESET_FROM_EMAIL = os.environ.get(
    "PASSWORD_RESET_FROM_EMAIL",
    "passwordreset@fourteenfortyeight.com",
).strip()
SERVER_EMAIL = DEFAULT_FROM_EMAIL  # Email address used for error messages sent to admins
SUPPORT_EMAIL = 'support@fourteenfortyeight.com'  # Support email for reports and disputes

# ============================================================
# 🛡️ Cloudflare Turnstile (registration CAPTCHA)
# ============================================================
# Create a widget at https://dash.cloudflare.com/?to=/:account/turnstile
# Hostnames: fourteenfortyeight.com, www.fourteenfortyeight.com (and localhost for local web).
TURNSTILE_SITE_KEY = (os.environ.get("TURNSTILE_SITE_KEY") or "").strip()
TURNSTILE_SECRET_KEY = (os.environ.get("TURNSTILE_SECRET_KEY") or "").strip()

# Who receives automated moderation/safety emails (content reports, user blocks, etc.):
# - SUPPORT_EMAIL (above)
# - ADMINS (Django convention: list of ("Name", "email") tuples)
# - MODERATION_EMAILS (plain extra addresses)
# - Plus every active User with is_staff or is_superuser and a non-empty email
#   (see EmailService._get_moderation_recipients in network/email_service.py).
ADMINS = [
    # ('Site Admin', 'admin@example.com'),
]
MODERATION_EMAILS = [
    # 'safety@example.com',
]

# ============================================================
# 🛡️ Cloudflare Turnstile (registration CAPTCHA)
# ============================================================
# Create a widget at https://dash.cloudflare.com/?to=/:account/turnstile
# Hostnames: fourteenfortyeight.com, www.fourteenfortyeight.com, localhost
TURNSTILE_SITE_KEY = (os.environ.get("TURNSTILE_SITE_KEY") or "").strip()
TURNSTILE_SECRET_KEY = (os.environ.get("TURNSTILE_SECRET_KEY") or "").strip()

# ============================================================
# 🖼️ STATIC & MEDIA
# ============================================================
STATIC_URL = '/static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# So nginx (different Unix user than Gunicorn/Django) can read uploaded media — avoids 403 on /media/...
FILE_UPLOAD_PERMISSIONS = 0o644
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o755
# Match nginx client_max_body_size (see config/nginx_suqsphere_production.conf)
DATA_UPLOAD_MAX_MEMORY_SIZE = 200 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 200 * 1024 * 1024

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
_redis_host = os.environ.get('REDIS_HOST', '127.0.0.1')
_redis_url = os.environ.get('REDIS_URL', f'redis://{_redis_host}:6379/0')
CELERY_BROKER_URL = _redis_url
CELERY_RESULT_BACKEND = _redis_url
CELERY_TASK_ALWAYS_EAGER = False
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

# --- Development (use these only for local testing) ---
# CELERY_BROKER_URL = 'memory://'
# CELERY_RESULT_BACKEND = 'cache+memory://'

# Use Africa/Lagos so crontab hours are 10am and 9pm local
CELERY_TIMEZONE = "Africa/Lagos"
CELERY_ENABLE_UTC = True

# Community bot beat tasks disabled (set COMMUNITY_AUTOMATION_ENABLED=1 to re-enable).
COMMUNITY_AUTOMATION_ENABLED = os.environ.get("COMMUNITY_AUTOMATION_ENABLED", "false").lower() in (
    "1",
    "true",
    "yes",
)

CELERY_BEAT_SCHEDULE = {
    # Daily discovery pushes for users with registered push tokens.
    # These are spaced through the day and deep-link to the selected content.
    "daily-discovery-artisan": {
        "task": "network.notifications.daily_discovery.send_daily_discovery_notification",
        "schedule": crontab(hour=8, minute=0),
        "args": ("artisan",),
    },
    "daily-discovery-product": {
        "task": "network.notifications.daily_discovery.send_daily_discovery_notification",
        "schedule": crontab(hour=11, minute=30),
        "args": ("product",),
    },
    "daily-discovery-friend-post": {
        "task": "network.notifications.daily_discovery.send_daily_discovery_notification",
        "schedule": crontab(hour=14, minute=0),
        "args": ("friend_post",),
    },
    "daily-discovery-reel": {
        "task": "network.notifications.daily_discovery.send_daily_discovery_notification",
        "schedule": crontab(hour=17, minute=30),
        "args": ("reel",),
    },
    "daily-discovery-post": {
        "task": "network.notifications.daily_discovery.send_daily_discovery_notification",
        "schedule": crontab(hour=19, minute=0),
        "args": ("random_post",),
    },
    # Islamic quote push — 9:00 AM & 8:30 PM West Africa Time (Africa/Lagos)
    "islamic-quote-morning": {
        "task": "network.notifications.tasks.send_islamic_quote_notification",
        "schedule": crontab(hour=9, minute=0),
        "kwargs": {"run_slot": "morning"},
    },
    "islamic-quote-evening": {
        "task": "network.notifications.tasks.send_islamic_quote_notification",
        "schedule": crontab(hour=20, minute=30),
        "kwargs": {"run_slot": "evening"},
    },
    "purge-expired-stories": {
        "task": "network.notifications.tasks.purge_expired_stories",
        "schedule": crontab(minute=20),
    },
}
if COMMUNITY_AUTOMATION_ENABLED:
    CELERY_BEAT_SCHEDULE.update(
        {
            "community-publish-due": {
                "task": "network.community.tasks.publish_due_community_posts_periodic",
                "schedule": crontab(minute="*/15"),
            },
            "community-ensure-daily": {
                "task": "network.community.tasks.ensure_community_automation_daily",
                "schedule": crontab(hour=5, minute=30),
            },
            "community-celery-healthcheck": {
                "task": "network.community.tasks.celery_community_healthcheck",
                "schedule": crontab(hour=6, minute=0),
            },
        }
    )

# Max posts queued per 15-minute beat tick (protects EC2).
COMMUNITY_MAX_QUEUE_PER_RUN = int(os.environ.get("COMMUNITY_MAX_QUEUE_PER_RUN", "25"))
# Set true to schedule another 400 posts after the current batch is fully published.
COMMUNITY_AUTO_RESCHEDULE = os.environ.get("COMMUNITY_AUTO_RESCHEDULE", "false").lower() in (
    "1",
    "true",
    "yes",
)
# Uneven social graph per bot (friends ≠ following ≠ followers; varies per account).
COMMUNITY_BOT_FRIENDS_MIN = int(os.environ.get("COMMUNITY_BOT_FRIENDS_MIN", "380"))
COMMUNITY_BOT_FRIENDS_MAX = int(os.environ.get("COMMUNITY_BOT_FRIENDS_MAX", "890"))
COMMUNITY_BOT_EXTRA_FOLLOWING_MIN = int(os.environ.get("COMMUNITY_BOT_EXTRA_FOLLOWING_MIN", "22"))
COMMUNITY_BOT_EXTRA_FOLLOWING_MAX = int(os.environ.get("COMMUNITY_BOT_EXTRA_FOLLOWING_MAX", "248"))
COMMUNITY_BOT_EXTRA_FOLLOWERS_MIN = int(os.environ.get("COMMUNITY_BOT_EXTRA_FOLLOWERS_MIN", "17"))
COMMUNITY_BOT_EXTRA_FOLLOWERS_MAX = int(os.environ.get("COMMUNITY_BOT_EXTRA_FOLLOWERS_MAX", "262"))
COMMUNITY_BOT_SOCIAL_MIN_GAP = int(os.environ.get("COMMUNITY_BOT_SOCIAL_MIN_GAP", "18"))

# In-app notifications only for community posts (set true to also send FCM push).
COMMUNITY_POST_SEND_PUSH = os.environ.get("COMMUNITY_POST_SEND_PUSH", "false").lower() in (
    "1",
    "true",
    "yes",
)

# ============================================================
# 🔌 Channels / WebSocket Layer (Production with Redis)
# ============================================================

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [(os.environ.get("REDIS_HOST", "127.0.0.1"), 6379)],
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
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    CSRF_COOKIE_HTTPONLY = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_COOKIE_SAMESITE = "Lax"

# ============================================================
# 📱 Mobile App Versioning (used by /api/app-version/)
# ============================================================
# Hardcoded values. Bump these when you publish a new Play Store / App Store binary.
#
# NOTE: Google/Apple do not allow silent installs of new binaries; users must accept updates
# (or enable auto-update in the store). For silent JS/asset updates, use expo-updates / EAS Update.

# Android (Play Store)
ANDROID_LATEST_VERSION_NAME = "6.0.1"
ANDROID_LATEST_VERSION_CODE = 51
# If a user is below this code, you can force them to update
ANDROID_MIN_SUPPORTED_VERSION_CODE = 50

# iOS (App Store)
IOS_LATEST_VERSION_NAME = "6.0.1"
IOS_LATEST_BUILD_NUMBER = 9
IOS_MIN_SUPPORTED_BUILD_NUMBER = 8
