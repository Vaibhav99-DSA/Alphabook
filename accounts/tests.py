from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class LoginBruteForceProtectionTests(TestCase):
    def setUp(self):
        self.username = 'rate_limit_user'
        self.password = 'CorrectPassword123!'
        User.objects.create_user(username=self.username, password=self.password)
        self.login_url = reverse('accounts:login')

    def test_five_failed_attempts_lock_out_login(self):
        for _ in range(5):
            response = self.client.post(self.login_url, {
                'username': self.username,
                'password': 'WrongPassword!',
            })
            self.assertEqual(response.status_code, 200)

        response = self.client.post(self.login_url, {
            'username': self.username,
            'password': self.password,
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_successful_login_before_limit_is_allowed(self):
        for _ in range(4):
            self.client.post(self.login_url, {
                'username': self.username,
                'password': 'WrongPassword!',
            })

        response = self.client.post(self.login_url, {
            'username': self.username,
            'password': self.password,
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('posts:feed'))
