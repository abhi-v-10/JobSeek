from django.test import TestCase
from django.contrib.auth import get_user_model
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from .models import Conversation
from apps.users.auth import KeyRotationRefreshToken


class WebSocketAccessTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.first = users.objects.create_user(username='first', email='first@example.com', password='test-password')
        self.second = users.objects.create_user(username='second', email='second@example.com', password='test-password')
        self.outsider = users.objects.create_user(username='outsider', email='outside@example.com', password='test-password')
        self.conversation = Conversation.objects.create(participant_1=self.first, participant_2=self.second)

    def connect(self, token='', origin='http://localhost:5173'):
        from config.asgi import application

        async def check():
            socket = WebsocketCommunicator(application,
                f'/ws/chat/{self.conversation.pk}/?token={token}',
                headers=[(b'origin', origin.encode())])
            connected, _ = await socket.connect()
            await socket.disconnect()
            return connected

        return async_to_sync(check)()

    def token(self, user):
        return str(KeyRotationRefreshToken.for_user(user).access_token)

    def test_participant_can_connect(self):
        self.assertTrue(self.connect(self.token(self.first)))

    def test_anonymous_cannot_connect(self):
        self.assertFalse(self.connect())

    def test_outsider_cannot_connect(self):
        self.assertFalse(self.connect(self.token(self.outsider)))

    def test_untrusted_origin_cannot_connect(self):
        self.assertFalse(self.connect(self.token(self.first), 'https://attacker.example'))

    def test_refresh_token_cannot_connect(self):
        self.assertFalse(self.connect(str(KeyRotationRefreshToken.for_user(self.first))))

    def test_rotated_token_cannot_connect(self):
        token = self.token(self.first)
        self.first.profile.rotate_jwt_key()
        self.assertFalse(self.connect(token))
