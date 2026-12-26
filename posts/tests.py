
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

    def test_public_preview_hides_real_user_comments(self):
        demo_author = User.objects.create_user(
            username='travel.explorer',
            email='travel.explorer@demo.alphabook.local',
            password='StrongPassword123!',
        )
        demo_author.profile.bio = '[Demo Community] Travel stories'
        demo_author.profile.save(update_fields=['bio'])

        demo_commenter = User.objects.create_user(
            username='food.stories',
            email='food.stories@demo.alphabook.local',
            password='StrongPassword123!',
        )
        demo_commenter.profile.bio = '[Demo Community] Food stories'
        demo_commenter.profile.save(update_fields=['bio'])

        demo_post = Post.objects.create(
            author=demo_author,
            caption='Public demo post #travel',
        )
        Comment.objects.create(
            author=demo_commenter,
            post=demo_post,
            content='Visible demo comment',
        )
        Comment.objects.create(
            author=self.alice,
            post=demo_post,
            content='Private real user comment',
        )

        public_resp = self.client.get(reverse('home'))
        self.assertEqual(public_resp.status_code, 200)
        self.assertContains(public_resp, 'Public demo post')
        self.assertContains(public_resp, 'Visible demo comment')
        self.assertNotContains(public_resp, 'Private real user comment')

        self.client.force_login(self.bob)
        detail_resp = self.client.get(
            reverse('posts:detail', kwargs={'pk': demo_post.pk})
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Visible demo comment')
        self.assertContains(detail_resp, 'Private real user comment')

    def test_public_preview_comment_count_excludes_real_user_comments(self):
        demo_author = User.objects.create_user(
            username='travel.explorer',
            email='travel.explorer@demo.alphabook.local',
            password='StrongPassword123!',
        )
        demo_author.profile.bio = '[Demo Community] Travel stories'
        demo_author.profile.save(update_fields=['bio'])

        demo_commenter = User.objects.create_user(
            username='food.stories',
            email='food.stories@demo.alphabook.local',
            password='StrongPassword123!',
        )
        demo_commenter.profile.bio = '[Demo Community] Food stories'
        demo_commenter.profile.save(update_fields=['bio'])

        post = Post.objects.create(
            author=demo_author,
            caption='Public preview comment count test',
        )

        Comment.objects.create(
            author=demo_commenter,
            post=post,
            content='Demo comment',
        )
        Comment.objects.create(
            author=self.alice,
            post=post,
            content='Real user comment one',
        )
        Comment.objects.create(
            author=self.bob,
            post=post,
            content='Real user comment two',
        )

        public_response = self.client.get(reverse('home'))
        self.assertEqual(public_response.status_code, 200)

        public_post = next(
            item
            for item in public_response.context['demo_posts']
            if item.pk == post.pk
        )
        self.assertEqual(public_post.comments_count, 1)

        self.client.force_login(self.bob)
        detail_response = self.client.get(
            reverse('posts:detail', kwargs={'pk': post.pk})
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(
            detail_response.context['post'].comments_count,
            3,
        )


class SeedDemoDataCommandTests(TestCase):
    def setUp(self):
        import shutil
        import tempfile
        from django.test import override_settings

        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()

    def tearDown(self):
        import shutil

        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_new_demo_accounts_and_idempotent_rerun(self):
        from django.core.management import call_command

        call_command('seed_demo_data')
        self.assertEqual(
            User.objects.filter(username='travel.explorer').count(),
            1,
        )

        demo_user = User.objects.get(username='travel.explorer')
        self.assertTrue(bool(demo_user.profile.avatar))

        first_avatar_name = demo_user.profile.avatar.name
        first_post_count = Post.objects.filter(author=demo_user).count()

        call_command('seed_demo_data')
        demo_user.refresh_from_db()

        self.assertEqual(demo_user.profile.avatar.name, first_avatar_name)
        self.assertEqual(
            Post.objects.filter(author=demo_user).count(),
            first_post_count,
        )

    def test_replaces_stale_avatar_for_verified_demo_and_skips_unmarked(self):
        from django.core.files.base import ContentFile
        from django.core.management import call_command

        verified = User.objects.create_user(
            username='food.stories',
            password='StrongPassword123!',
        )
        verified.profile.bio = '[Demo Community] Old bio'
        verified.profile.avatar.save(
            'old.png',
            ContentFile(b'stale-avatar-bytes'),
            save=True,
        )
        old_avatar_name = verified.profile.avatar.name

        unmarked = User.objects.create_user(
            username='tech.insider',
            password='StrongPassword123!',
        )
        unmarked.profile.bio = 'Real personal bio'
        unmarked.profile.avatar.save(
            'real.png',
            ContentFile(b'real-user-avatar'),
            save=True,
        )
        real_avatar_name = unmarked.profile.avatar.name

        call_command('seed_demo_data')

        verified.refresh_from_db()
        unmarked.refresh_from_db()

        self.assertNotEqual(
            verified.profile.avatar.name,
            old_avatar_name,
        )
        self.assertEqual(
            unmarked.profile.avatar.name,
            real_avatar_name,
        )
        self.assertEqual(unmarked.profile.bio, 'Real personal bio')
