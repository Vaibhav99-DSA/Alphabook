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
        for attempt in range(5):
            response = self.client.post(self.login_url, {
                'username': self.username,
                'password': 'WrongPassword!',
            })
            expected_status = 429 if attempt == 4 else 200
            self.assertEqual(response.status_code, expected_status)

        response = self.client.post(self.login_url, {
            'username': self.username,
            'password': self.password,
        })
        self.assertEqual(response.status_code, 429)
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


class AccountDeletionSecurityTests(TestCase):
    def setUp(self):
        self.password = 'SafeCurrentPassword123!'
        self.user = User.objects.create_user(
            username='delete_me',
            password=self.password,
        )
        self.client.force_login(self.user)
        self.delete_url = reverse('accounts:delete_account')

    def test_account_deletion_rejects_wrong_current_password(self):
        response = self.client.post(self.delete_url, {
            'confirm_username': self.user.username,
            'current_password': 'WrongPassword!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_account_deletion_requires_username_and_current_password(self):
        response = self.client.post(self.delete_url, {
            'confirm_username': 'not_the_username',
            'current_password': self.password,
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

        response = self.client.post(self.delete_url, {
            'confirm_username': self.user.username,
            'current_password': self.password,
        })
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
