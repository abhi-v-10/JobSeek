"""Explicit, bounded cloud integration check using the deployment's credentials."""
import asyncio
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.production')
import django
django.setup()
from django.db import connection
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from channels.layers import get_channel_layer
import requests

with connection.cursor() as cursor:
    cursor.execute('select current_user, current_schema()')
    role, schema = cursor.fetchone()
    assert role == 'jobseek_app' and schema == 'jobseek', 'Unexpected database target'
    cursor.execute('select count(*) from django_migrations')
    assert cursor.fetchone()[0] > 0, 'Django migrations are missing'
connection.close()
print('PASS: live PostgreSQL connection, restricted role, private schema, migrations')


async def check_channels():
    layer = get_channel_layer()
    channel = await layer.new_channel('deployment-check')
    group = 'deployment-check-' + uuid.uuid4().hex
    try:
        await layer.group_add(group, channel)
        await layer.group_send(group, {'type': 'deployment.check', 'value': 'ok'})
        event = await asyncio.wait_for(layer.receive(channel), timeout=10)
        assert event['value'] == 'ok'
    finally:
        await layer.group_discard(group, channel)
        await layer.close_pools()


asyncio.run(check_channels())
print('PASS: live Redis Channels group send/receive over TLS')

key = 'deployment-checks/' + uuid.uuid4().hex + '.txt'
saved = None
try:
    saved = default_storage.save(key, ContentFile(b'JobSeek deployment verification'))
    with default_storage.open(saved, 'rb') as content:
        assert content.read() == b'JobSeek deployment verification'
    signed = default_storage.url(saved)
    response = requests.get(signed, timeout=15)
    assert response.status_code == 200 and response.content == b'JobSeek deployment verification'
    unsigned = requests.get(signed.split('?', 1)[0], timeout=15)
    assert unsigned.status_code in (400, 401, 403, 404), 'Unsigned private object was accessible'
finally:
    if saved:
        default_storage.delete(saved)
print('PASS: live private storage upload, read, signed download, unsigned denial, cleanup')
