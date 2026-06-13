"""Run Artisan API against the SuqSphere database and network.User."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
ARTISAN_API_ROOT = REPO_ROOT / "artisan" / "apps" / "api"
for path in (str(REPO_ROOT), str(ARTISAN_API_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from .base import *  # noqa: F403

AUTH_USER_MODEL = "network.User"

INSTALLED_APPS = [
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "django_filters",
    "rest_framework",
    "rest_framework.authtoken",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "channels",
    "network.apps.NetworkConfig",
    "common",
    "users",
    "catalog",
    "bookings",
    "messaging",
    "payments",
    "notifications",
]

REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] = [  # noqa: F405
    "rest_framework_simplejwt.authentication.JWTAuthentication",
    "rest_framework.authentication.TokenAuthentication",
    "rest_framework.authentication.SessionAuthentication",
]
