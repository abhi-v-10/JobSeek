from apps.users.auth import KeyRotationJWTAuthentication
from rest_framework.exceptions import APIException
from django.contrib.auth.models import AnonymousUser
from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from urllib.parse import parse_qs

class JWTAuthMiddleware(BaseMiddleware):
    async def __call__(self, scope, receive, send):
        # Extract token from query string
        query_string = scope.get("query_string", b"").decode("utf-8")
        query_params = parse_qs(query_string)
        token = query_params.get("token", [None])[0]

        if token:
            try:
                # Decode the JWT token
                # Note: SimpleJWT uses 'user_id' by default
                scope["user"] = await authenticate_token(token)
            except APIException:
                scope["user"] = AnonymousUser()
        else:
            scope["user"] = AnonymousUser()

        return await super().__call__(scope, receive, send)

def JWTAuthMiddlewareStack(inner):
    return JWTAuthMiddleware(inner)


@database_sync_to_async
def authenticate_token(token):
    authentication = KeyRotationJWTAuthentication()
    return authentication.get_user(authentication.get_validated_token(token))
