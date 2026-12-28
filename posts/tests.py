from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from interactions.models import Comment, Like, SavedPost
from notifications.models import Notification
from posts.models import Post
from profiles.models import Follow, Profile

User = get_user_model()


class AlphabookIntegrationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.alice = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword123!',
            first_name='Alice',
            last_name='Smith',
        )
        self.bob = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='StrongPassword123!',
            first_name='Bob',
            last_name='Jones',
        )

    def test_profile_auto_created(self):
        self.assertTrue(Profile.objects.filter(user=self.alice).exists())
        self.assertEqual(self.alice.profile.display_name, 'Alice Smith')

    def test_landing_page_and_auth_redirects(self):
        resp = self.client.get(reverse('home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Alphabook')

        feed_resp = self.client.get(reverse('posts:feed'))
        self.assertRedirects(
            feed_resp,
            f"{reverse('accounts:login')}?next={reverse('posts:feed')}",
        )

    def test_login_rejects_external_next_redirect(self):
        login_url = reverse('accounts:login') + '?next=//evil.example'
        response = self.client.post(login_url, {
            'username': 'alice',
            'password': 'StrongPassword123!',
        })
        self.assertRedirects(response, reverse('posts:feed'), fetch_redirect_response=False)

    def test_login_allows_safe_relative_next_redirect(self):
        login_url = reverse('accounts:login') + '?next=/safe-destination/'
        response = self.client.post(login_url, {
            'username': 'alice',
            'password': 'StrongPassword123!',
        })
        self.assertRedirects(response, '/safe-destination/', fetch_redirect_response=False)

    def test_registration_and_login_flow(self):
        resp = self.client.post(reverse('accounts:register'), {
            'username': 'charlie',
            'first_name': 'Charlie',
            'last_name': 'Brown',
            'email': 'charlie@example.com',
            'password1': 'SafePass#2026!',
            'password2': 'SafePass#2026!',
        })
        self.assertRedirects(resp, reverse('posts:feed'))
        self.assertTrue(User.objects.filter(username='charlie').exists())
        self.assertTrue(Profile.objects.filter(user__username='charlie').exists())

        logout_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(logout_resp, reverse('home'))

    def test_follow_and_prevent_self_follow(self):
        with self.assertRaises(ValidationError):
            Follow.objects.create(
                follower=self.alice,
                following=self.alice,
            )

        self.client.force_login(self.alice)
        resp = self.client.post(
            reverse('profiles:toggle_follow', kwargs={'username': 'bob'}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['is_following'])
        self.assertTrue(Notification.objects.filter(
            recipient=self.bob,
            actor=self.alice,
            notification_type=Notification.TYPE_FOLLOW,
        ).exists())

        resp2 = self.client.post(
            reverse('profiles:toggle_follow', kwargs={'username': 'bob'}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertFalse(resp2.json()['is_following'])

    def test_post_crud_hashtags_and_authorization(self):
        self.client.force_login(self.alice)
        resp = self.client.post(reverse('posts:create'), {
            'caption': 'Hello #Alphabook and #Django!',
        })
        self.assertRedirects(resp, reverse('posts:feed'))
        post = Post.objects.get(author=self.alice)
        self.assertEqual(post.hashtags, 'alphabook,django')

        edit_resp = self.client.post(
            reverse('posts:edit', kwargs={'pk': post.pk}),
            {'caption': 'Updated #Alphabook caption'},
        )
        self.assertRedirects(
            edit_resp,
            reverse('posts:detail', kwargs={'pk': post.pk}),
        )
        post.refresh_from_db()
        self.assertEqual(post.hashtags, 'alphabook')

        self.client.force_login(self.bob)
        self.assertEqual(
            self.client.get(
                reverse('posts:edit', kwargs={'pk': post.pk})
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse('posts:delete', kwargs={'pk': post.pk})
            ).status_code,
            404,
        )

    def test_like_comment_save_and_notifications(self):
        post = Post.objects.create(
            author=self.alice,
            caption='A great day #sunshine',
        )
        self.client.force_login(self.bob)

        like_resp = self.client.post(
            reverse('interactions:toggle_like', kwargs={'post_id': post.id}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertTrue(like_resp.json()['liked'])
        self.assertEqual(
            Like.objects.filter(user=self.bob, post=post).count(),
            1,
        )
        self.assertTrue(Notification.objects.filter(
            recipient=self.alice,
            actor=self.bob,
            notification_type=Notification.TYPE_LIKE,
            post=post,
        ).exists())

        comment_resp = self.client.post(
            reverse('interactions:add_comment', kwargs={'post_id': post.id}),
            {'content': 'Awesome post!'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(comment_resp.json()['status'], 'ok')
        self.assertEqual(Comment.objects.filter(post=post).count(), 1)

        save_resp = self.client.post(
            reverse('interactions:toggle_save', kwargs={'post_id': post.id}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertTrue(save_resp.json()['saved'])
        self.assertEqual(
            SavedPost.objects.filter(user=self.bob, post=post).count(),
            1,
        )

        saved_page = self.client.get(reverse('interactions:saved_posts'))
        self.assertContains(saved_page, 'A great day')

    def test_search_explore_and_pages(self):
        Post.objects.create(
            author=self.alice,
            caption='Exploring #python today',
        )
        self.client.force_login(self.bob)

        self.assertEqual(
            self.client.get(reverse('posts:explore')).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('notifications:list')).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse('accounts:settings')).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                reverse('profiles:detail', kwargs={'username': 'alice'})
            ).status_code,
            200,
        )

        search_user = self.client.get(f"{reverse('posts:search')}?q=alice")
        self.assertContains(search_user, '@alice')

        search_tag = self.client.get(f"{reverse('posts:search')}?q=%23python")
        self.assertContains(search_tag, 'Exploring #python today')
