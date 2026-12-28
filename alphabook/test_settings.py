import os

# Keep test configuration isolated even when no developer .env file is present.
os.environ.setdefault('DJANGO_DEBUG', 'True')
os.environ.setdefault('DJANGO_SECRET_KEY', 'alphabook-test-only-secret-key-not-for-production')

from django.core.management.utils import get_random_secret_key
from .settings import *

DEBUG = True
SECRET_KEY = get_random_secret_key()

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'alphabook_test.sqlite3',
    }
}

ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
CSRF_TRUSTED_ORIGINS = []

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_SECONDS = 0
SECURE_PROXY_SSL_HEADER = None

USE_CLOUDINARY_MEDIA = False
CLOUDINARY_URL = ''

INSTALLED_APPS = [
    app for app in INSTALLED_APPS
    if app not in ('cloudinary_storage', 'cloudinary')
]

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'test_media'
