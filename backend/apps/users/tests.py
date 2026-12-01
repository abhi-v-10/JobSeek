from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase, override_settings

from .adapters import AccountAdapter
from .auth import KeyRotationJWTAuthentication


@override_settings(FRONTEND_URL='https://jobseek.example')
class SignupRedirectTests(TestCase):
    def test_first_social_signup_hands_valid_tokens_to_frontend(self):
        user = get_user_model().objects.create_user(
            username='oauth-new-user', email='oauth@example.invalid',
        )
        request = RequestFactory().get('/accounts/github/login/callback/')
        request.user = user
        redirect = urlsplit(AccountAdapter(request).get_signup_redirect_url(request))
        self.assertEqual(redirect.scheme + '://' + redirect.netloc + redirect.path,
                         'https://jobseek.example/oauth/callback')
        self.assertEqual(redirect.query, '')
        tokens = parse_qs(redirect.fragment)
        auth = KeyRotationJWTAuthentication()
        self.assertEqual(auth.get_user(auth.get_validated_token(tokens['access'][0])), user)
        self.assertTrue(tokens['refresh'][0])

    def test_anonymous_signup_redirect_never_issues_tokens(self):
        request = RequestFactory().get('/accounts/github/login/callback/')
        request.user = AnonymousUser()
        self.assertEqual(AccountAdapter(request).get_signup_redirect_url(request),
                         'https://jobseek.example/login?error=oauth_failed')
