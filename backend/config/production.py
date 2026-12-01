"""Vercel settings. Local development continues to use config.settings."""
from .settings import *  # noqa: F403
from django.core.exceptions import ImproperlyConfigured
import dj_database_url
import re


def required(name):
    value = os.environ.get(name, '').strip()
    if not value:
        raise ImproperlyConfigured(f'{name} must be configured for deployment')
    return value


DEBUG = False
SECRET_KEY = required('DJANGO_SECRET_KEY')
if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured('DJANGO_SECRET_KEY must contain at least 50 characters')
FRONTEND_URL = required('FRONTEND_URL').rstrip('/')
if os.getenv('VERCEL_ENV') == 'preview' and os.getenv('VERCEL_URL'):
    FRONTEND_URL = f"https://{os.environ['VERCEL_URL']}"
if not FRONTEND_URL.startswith('https://'):
    raise ImproperlyConfigured('FRONTEND_URL must use HTTPS')
ALLOWED_HOSTS = required('DJANGO_ALLOWED_HOSTS').split(',')
ALLOWED_HOSTS = [host.strip() for host in ALLOWED_HOSTS]
for variable in ('VERCEL_URL', 'VERCEL_PROJECT_PRODUCTION_URL'):
    if os.getenv(variable):
        ALLOWED_HOSTS.append(os.environ[variable])
CORS_ALLOWED_ORIGINS = [FRONTEND_URL]
CSRF_TRUSTED_ORIGINS = [FRONTEND_URL]
LOGIN_REDIRECT_URL = f'{FRONTEND_URL}/dashboard'
DATABASES = {'default': dj_database_url.parse(required('DATABASE_URL'), conn_max_age=0, ssl_require=True)}
if DATABASES['default']['ENGINE'] != 'django.db.backends.postgresql':
    raise ImproperlyConfigured('Production requires PostgreSQL')
DJANGO_DB_SCHEMA = os.getenv('DJANGO_DB_SCHEMA', 'public')
if not re.fullmatch(r'[a-z_][a-z0-9_]*', DJANGO_DB_SCHEMA):
    raise ImproperlyConfigured('DJANGO_DB_SCHEMA must be a simple lowercase schema name')
if DJANGO_DB_SCHEMA != 'public':
    DATABASES['default'].setdefault('OPTIONS', {})['options'] = f'-c search_path={DJANGO_DB_SCHEMA},public'
CHANNEL_LAYERS = {'default': {
    'BACKEND': 'channels_redis.core.RedisChannelLayer',
    'CONFIG': {'hosts': [required('REDIS_URL')]},
}}
REDIS_KEY_PREFIX = os.getenv('REDIS_KEY_PREFIX') or (
    f"jobseek-preview:{os.getenv('VERCEL_URL', 'local')}"
    if os.getenv('VERCEL_ENV') == 'preview' else 'jobseek-production'
)
CHANNEL_LAYERS['default']['CONFIG']['prefix'] = REDIS_KEY_PREFIX
STORAGES = {
    'default': {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': {
            'bucket_name': required('AWS_STORAGE_BUCKET_NAME'),
            'access_key': required('AWS_ACCESS_KEY_ID'),
            'secret_key': required('AWS_SECRET_ACCESS_KEY'),
            'region_name': required('AWS_S3_REGION_NAME'),
            'endpoint_url': os.getenv('AWS_S3_ENDPOINT_URL') or None,
            'addressing_style': os.getenv('AWS_S3_ADDRESSING_STYLE', 'auto'),
            'signature_version': 's3v4',
            'default_acl': None,
            'querystring_auth': True,
            'querystring_expire': 900,
            'file_overwrite': False,
        },
    },
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
STATIC_ROOT = BASE_DIR.parent / 'frontend' / 'dist' / 'static'
STATIC_URL = '/static/'
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False
SECURE_REFERRER_POLICY = 'no-referrer'
# Stay below the default Vercel function payload cap, including multipart overhead.
DATA_UPLOAD_MAX_MEMORY_SIZE = 4_000_000
FILE_UPLOAD_MAX_MEMORY_SIZE = 4_000_000
REST_FRAMEWORK = {**REST_FRAMEWORK, 'DEFAULT_THROTTLE_CLASSES': [
    'rest_framework.throttling.AnonRateThrottle',
    'rest_framework.throttling.UserRateThrottle',
], 'DEFAULT_THROTTLE_RATES': {'anon': '30/minute', 'user': '120/minute'}}
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.redis.RedisCache',
    'LOCATION': required('REDIS_URL'), 'KEY_PREFIX': REDIS_KEY_PREFIX}}
