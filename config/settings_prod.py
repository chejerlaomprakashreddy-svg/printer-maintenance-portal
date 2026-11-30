"""Production settings for the Printer Maintenance Portal.

Usage (PowerShell):

    $env:DJANGO_SETTINGS_MODULE = "config.settings_prod"
    $env:DJANGO_ALLOWED_HOSTS = "portal.example.com"
    $env:DJANGO_SECRET_KEY = "<long-random-secret>"
    python manage.py check --deploy

Never use this module with the Django development server on plain HTTP: it
redirects every request to HTTPS and marks the cookies as Secure.
"""

import os

from .settings import *  # noqa: F401,F403

DEBUG = False

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "portal.example.com").split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

# HTTPS and cookie hardening.
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
