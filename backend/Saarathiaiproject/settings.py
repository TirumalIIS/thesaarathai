"""
Django settings for Saarathiaiproject project.
"""

from pathlib import Path
from google.cloud import firestore
from google.oauth2 import service_account
import os
import json
import streamlit as st
from dotenv import load_dotenv

APPEND_SLASH = False

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Firebase service account path (inside project)
FB_ADMIN_PATH = BASE_DIR / "firebase-service-account.json"

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-27rk!cu)-mt1@7%dan*hwfrl!+1u%!zd4wv(e!cpboi#pq9!@r"

DEBUG = False

ALLOWED_HOSTS = [
    "thesaarathiai.integeritsolutions.com",
    "thesaarathiaiapi.integeritsolutions.com",
    "localhost",
    "127.0.0.1",
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "saarathiaiapp",
    "corsheaders",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    # corsheaders must be high in the list
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "Saarathiaiproject.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "Saarathiaiproject.wsgi.application"

# ---------- CORS CONFIG ----------

# Only allow your frontend origin in production
CORS_ALLOW_ALL_ORIGINS = False

CORS_ALLOWED_ORIGINS = [
    "https://thesaarathiai.integeritsolutions.com",
    # Keep localhost for local dev if needed
    "http://localhost:4200",
]

# If you send cookies/auth headers from frontend
CORS_ALLOW_CREDENTIALS = True

# Allow common headers used by Angular/axios
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

# Allow standard HTTP verbs
CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]

# Optional: which response headers are exposed to the browser
CORS_EXPOSE_HEADERS = [
    "Content-Type",
    "X-CSRFToken",
]

# ---------- END CORS CONFIG ----------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache"
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"