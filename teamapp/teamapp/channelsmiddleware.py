"""General web socket middlewares
"""
from channels.middleware import BaseMiddleware
from channels.auth import AuthMiddlewareStack
from channels.db import database_sync_to_async
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from jwt import decode as jwt_decode
from rest_framework.authtoken.models import Token
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import UntypedToken
from urllib.parse import parse_qs


class BasicAuthMiddleware(BaseMiddleware):
    def __init__(self, inner):
        super().__init__(inner)
        self.inner = inner

    def get_user(self, query_string: bytes):
        try:
            qs = parse_qs(query_string.decode())
            key = qs.get('key', [None])[0]
            username = qs.get('username', [None])[0]
            if not key or not username:
                return AnonymousUser()

            token = Token.objects.get(user__username=username)
            if token.key != key:
                return AnonymousUser()
            return token.user
        except (Token.DoesNotExist, ValueError, KeyError):
            return AnonymousUser()

    async def __call__(self, scope, receive, send):
        scope['user'] = await database_sync_to_async(self.get_user)(scope.get("query_string", b""))
        return await super().__call__(scope, receive, send)


def BasicAuthMiddlewareStack(inner):
    return BasicAuthMiddleware(AuthMiddlewareStack(inner))


class JwtAuthMiddleware(BaseMiddleware):
    def __init__(self, inner):
        super().__init__(inner)
        self.inner = inner

    def get_user(self, query_string: bytes):
        try:
            qs = parse_qs(query_string.decode())
            token = qs.get('token', [None])[0]
            if not token:
                return AnonymousUser()
            # validate token structure
            UntypedToken(token)
            decoded_data = jwt_decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            user = get_user_model().objects.get(id=decoded_data.get("user_id"))
            return user
        except (IndexError, InvalidToken, TokenError, get_user_model().DoesNotExist, KeyError, ValueError):
            return AnonymousUser()

    async def __call__(self, scope, receive, send):
        scope['user'] = await database_sync_to_async(self.get_user)(scope.get("query_string", b""))
        return await super().__call__(scope, receive, send)


def JwtAuthMiddlewareStack(inner):
    return JwtAuthMiddleware(AuthMiddlewareStack(inner))


class JwtAndBasicAuthMiddleware(BaseMiddleware):
    def __init__(self, inner):
        super().__init__(inner)
        self.inner = inner

    def get_user(self, query_string: bytes):
        qs = {}
        try:
            qs = parse_qs(query_string.decode())
        except Exception:
            return AnonymousUser()

        # Try JWT first
        token = qs.get('token', [None])[0]
        if token:
            try:
                UntypedToken(token)
                decoded_data = jwt_decode(token, settings.SECRET_KEY, algorithms=["HS256"])
                user = get_user_model().objects.get(id=decoded_data.get("user_id"))
                return user
            except (InvalidToken, TokenError, get_user_model().DoesNotExist, KeyError, ValueError):
                pass

        # Fallback to basic token (key + username)
        try:
            key = qs.get('key', [None])[0]
            username = qs.get('username', [None])[0]
            if not key or not username:
                return AnonymousUser()
            token_obj = Token.objects.get(user__username=username)
            if token_obj.key != key:
                return AnonymousUser()
            return token_obj.user
        except (Token.DoesNotExist, KeyError, ValueError):
            return AnonymousUser()

    async def __call__(self, scope, receive, send):
        scope['user'] = await database_sync_to_async(self.get_user)(scope.get("query_string", b""))
        return await super().__call__(scope, receive, send)


def JwtAndBasicAuthMiddlewareStack(inner):
    return JwtAndBasicAuthMiddleware(AuthMiddlewareStack(inner))
