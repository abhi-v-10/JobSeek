"""One ASGI entry point for Django and SeekBot, behind Vercel routes."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'backend'), str(ROOT / 'seekbot-ai')]
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.production')

from config.asgi import application as django_app
from app.main import app as seekbot_app
from channels.db import database_sync_to_async
from apps.users.auth import KeyRotationJWTAuthentication
from django.core.cache import cache
from rest_framework.exceptions import APIException
import json
import time


@database_sync_to_async
def authorize_ai(scope):
    headers = dict(scope.get('headers', []))
    try:
        auth = headers.get(b'authorization', b'').decode().split()
        if len(auth) != 2 or auth[0].lower() != 'bearer':
            return 401
        authentication = KeyRotationJWTAuthentication()
        user = authentication.get_user(authentication.get_validated_token(auth[1]))
    except (APIException, ValueError, UnicodeError):
        return 401
    # Shared Redis budget per account, before any model invocation.
    key = f'ai-rate:{user.pk}:{int(time.time()) // 60}'
    if cache.add(key, 1, timeout=65):
        return 200
    return 429 if cache.incr(key) > 10 else 200


async def reject(send, status, detail):
    await send({'type': 'http.response.start', 'status': status,
                'headers': [(b'content-type', b'application/json')]})
    await send({'type': 'http.response.body', 'body': json.dumps({'detail': detail}).encode()})


async def dispatch(scope, receive, send):
    if scope['type'] == 'lifespan':
        # No paid model call on cold start; health and real requests validate access.
        while True:
            event = await receive()
            if event['type'] == 'lifespan.startup':
                await send({'type': 'lifespan.startup.complete'})
            elif event['type'] == 'lifespan.shutdown':
                await send({'type': 'lifespan.shutdown.complete'})
                return
    elif scope.get('path', '').startswith('/seekbot/'):
        if scope['type'] == 'http' and scope['path'].startswith('/seekbot/chat'):
            status = await authorize_ai(scope)
            if status != 200:
                await reject(send, status, 'Authentication required' if status == 401 else 'Try again in a minute')
                return
        scope = dict(scope)
        scope['path'] = scope['path'][len('/seekbot'):]
        scope['raw_path'] = scope['path'].encode()
        await seekbot_app(scope, receive, send)
    else:
        await django_app(scope, receive, send)


async def app(scope, receive, send):
    if scope['type'] != 'http':
        return await dispatch(scope, receive, send)
    # Bound both JSON and multipart bodies before Django/AI parse them.
    chunks = []
    size = 0
    while True:
        event = await receive()
        if event['type'] == 'http.disconnect':
            return
        chunk = event.get('body', b'')
        size += len(chunk)
        if size > 4_000_000:
            await reject(send, 413, 'Request too large; use files smaller than 4 MB')
            return
        chunks.append(chunk)
        if not event.get('more_body', False):
            break
    pending = True

    async def replay():
        nonlocal pending
        if pending:
            pending = False
            return {'type': 'http.request', 'body': b''.join(chunks), 'more_body': False}
        return await receive()

    await dispatch(scope, replay, send)
