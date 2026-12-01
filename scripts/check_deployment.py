"""Offline deployment checks; uses dummy secrets and a disposable database only."""
import asyncio
import importlib
import io
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
os.environ.update({
    'VERCEL': '1',
    'DJANGO_SETTINGS_MODULE': 'config.production',
    'DJANGO_SECRET_KEY': 'isolated-test-only-abcdefghijklmnopqrstuvwxyz0123456789-ABCDEFGHIJKLMNOPQRSTUVWXYZ',
    'FRONTEND_URL': 'https://jobseek.example',
    'DJANGO_ALLOWED_HOSTS': 'jobseek.example,testserver',
    'DATABASE_URL': 'postgresql://test:test@localhost:5432/test',
    'REDIS_URL': 'rediss://localhost:6379/0',
    'AWS_STORAGE_BUCKET_NAME': 'isolated-private-bucket',
    'AWS_ACCESS_KEY_ID': 'test', 'AWS_SECRET_ACCESS_KEY': 'test',
    'AWS_S3_REGION_NAME': 'ap-south-1', 'HF_TOKEN': 'test-only',
    'DJANGO_DB_SCHEMA': 'jobseek', 'AWS_S3_ADDRESSING_STYLE': 'path',
    'AWS_S3_ENDPOINT_URL': 'https://test-ref.storage.supabase.co/storage/v1/s3',
})
entry = importlib.import_module('api.index')
from django.conf import settings
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.db import connections
from fastapi.testclient import TestClient
import fitz

call_command('check', deploy=True)
call_command('collectstatic', interactive=False, verbosity=0)
assert settings.DEBUG is False
assert settings.STORAGES['default']['OPTIONS']['querystring_auth'] is True
assert settings.DATABASES['default']['OPTIONS']['options'] == '-c search_path=jobseek,public'
from django.core.files.storage import default_storage
signed_url = default_storage.url('remote.pdf')
assert '/storage/v1/s3/isolated-private-bucket/remote.pdf' in signed_url
assert 'X-Amz-Signature=' in signed_url
print('PASS: private database schema and Supabase-style signed storage URLs')

with TestClient(entry.app, base_url='https://jobseek.example') as client:
    assert client.get('/seekbot/health/').json()['status'] == 'ok'
    assert client.post('/seekbot/chat/title', json={'message': 'hello'}).status_code == 401
    assert client.post('/seekbot/chat/title', json={'message': 'hello'},
        headers={'Authorization': 'Bearer invalid'}).status_code == 401
    assert client.post('/seekbot/chat/title', content=b'x' * 4_000_001).status_code == 413
print('PASS: combined ASGI health, AI auth gate, request size cap')

from django.test import override_settings
from types import SimpleNamespace
with override_settings(CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}), \
        patch.object(entry.KeyRotationJWTAuthentication, 'get_validated_token', return_value={}), \
        patch.object(entry.KeyRotationJWTAuthentication, 'get_user', return_value=SimpleNamespace(pk=42)):
    async def rate_limit():
        scope = {'headers': [(b'authorization', b'Bearer test')]}
        results = [await entry.authorize_ai(scope) for _ in range(11)]
        assert results == [200] * 10 + [429]
    asyncio.run(rate_limit())
print('PASS: per-user AI budget rejects the eleventh request in a minute')

from app.services import django_service
with patch.dict(os.environ, {'VERCEL_URL': 'own-deployment.vercel.app', 'VERCEL_OIDC_TOKEN': 'dummy-token'}):
    with patch.object(django_service, 'DJANGO_API_BASE_URL', 'https://own-deployment.vercel.app/api'):
        headers = django_service._auth_headers('Bearer user-token')
        assert headers['Authorization'] == 'Bearer user-token'
        assert headers['x-vercel-trusted-oidc-idp-token'] == 'dummy-token'
    with patch.object(django_service, 'DJANGO_API_BASE_URL', 'https://external.example/api'):
        assert 'x-vercel-trusted-oidc-idp-token' not in django_service._auth_headers()
print('PASS: deployment identity is sent only to the configured app hosts')

# Verify ordinary migrate (not just Django's test runner) creates auth_user.
with tempfile.TemporaryDirectory() as temporary:
    connections.close_all()
    settings.DATABASES['default'] = {'ENGINE': 'django.db.backends.sqlite3',
        'NAME': str(Path(temporary) / 'fresh.sqlite3')}
    connections.configure_settings(settings.DATABASES)
    del connections['default']
    call_command('migrate', interactive=False, verbosity=0)
    user = get_user_model().objects.create_user(username='fresh-install', password='test-only')
    assert user.pk and user.profile.pk
    connections.close_all()
print('PASS: fresh database migration and user/profile creation')

class RemoteOnlyStorage(Storage):
    def _open(self, name, mode='rb'):
        return ContentFile(pdf, name=name)

document = fitz.open()
page = document.new_page()
page.insert_text((72, 72), 'Python backend engineer resume')
pdf = document.tobytes()
document.close()
from django.core.files.storage import default_storage
from django.db.models.fields.files import FieldFile
from apps.users.models import Profile
from apps.users.utils.resume_parser import extract_resume_text
resume = FieldFile(Profile(), Profile._meta.get_field('resume'), 'remote.pdf')
resume.storage = RemoteOnlyStorage()
assert 'Python backend' in extract_resume_text(resume)
print('PASS: resume extraction from storage without a filesystem path')
