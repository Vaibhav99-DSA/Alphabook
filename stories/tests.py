import io
import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Story, StoryView

User = get_user_model()


def _make_test_image(name='test.jpg', fmt='JPEG', size=(100, 100)):
    buf = io.BytesIO()
    img = Image.new('RGB', size, color=(37, 99, 235))
    img.save(buf, format=fmt)
    buf.seek(0)
    content_type = f'image/{fmt.lower()}'
    return SimpleUploadedFile(name, buf.read(), content_type=content_type)


class StoryFeatureTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()

        self.user1 = User.objects.create_user(username='alice', password='Password123!')
        self.user2 = User.objects.create_user(username='bob', password='Password123!')

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def _create_story(self, author, caption='Hello world', expired=False):
        story = Story.objects.create(
            author=author,
            image=_make_test_image(f'{author.username}.jpg'),
            caption=caption,
            expires_at=(
                timezone.now() - timedelta(minutes=5)
                if expired
                else timezone.now() + timedelta(hours=24)
            ),
        )
        return story

    def test_authenticated_user_can_create_story(self):
        self.client.force_login(self.user1)
        response = self.client.post(
            reverse('stories:create'),
            {
                'image': _make_test_image('my_story.png', fmt='PNG'),
                'caption': 'My first story!',
            },
        )
        self.assertRedirects(response, reverse('posts:feed'))
        self.assertEqual(Story.objects.filter(author=self.user1).count(), 1)
        story = Story.objects.get(author=self.user1)
        self.assertEqual(story.caption, 'My first story!')
        self.assertFalse(story.is_expired)

    def test_unauthenticated_user_cannot_create_story(self):
        response = self.client.post(
            reverse('stories:create'),
            {'image': _make_test_image(), 'caption': 'Blocked'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)
        self.assertEqual(Story.objects.count(), 0)

    def test_user_can_delete_own_story(self):
        story = self._create_story(self.user1)
        self.client.force_login(self.user1)
        response = self.client.post(reverse('stories:delete', kwargs={'pk': story.pk}))
        self.assertRedirects(response, reverse('posts:feed'))
        self.assertFalse(Story.objects.filter(pk=story.pk).exists())

    def test_user_cannot_delete_another_users_story(self):
        story = self._create_story(self.user1)
        self.client.force_login(self.user2)
        response = self.client.post(reverse('stories:delete', kwargs={'pk': story.pk}))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Story.objects.filter(pk=story.pk).exists())

    def test_story_expiration_after_24_hours(self):
        active = self._create_story(self.user1, expired=False)
        expired = self._create_story(self.user1, expired=True)
        self.assertFalse(active.is_expired)
        self.assertTrue(expired.is_expired)
        self.assertIn(active, Story.objects.active())
        self.assertNotIn(expired, Story.objects.active())

    def test_expired_story_hidden_from_feed_and_viewer(self):
        expired = self._create_story(self.user2, caption='Old story', expired=True)
        self.client.force_login(self.user1)

        feed_res = self.client.get(reverse('posts:feed'))
        self.assertEqual(feed_res.status_code, 200)
        self.assertNotContains(feed_res, f'stories/{expired.pk}/')

        viewer_res = self.client.get(reverse('stories:view', kwargs={'pk': expired.pk}))
        self.assertEqual(viewer_res.status_code, 404)
        self.assertContains(viewer_res, 'expired', status_code=404)

    def test_duplicate_story_views_prevented(self):
        story = self._create_story(self.user1)
        self.client.force_login(self.user2)
        self.client.get(reverse('stories:view', kwargs={'pk': story.pk}))
        self.client.get(reverse('stories:view', kwargs={'pk': story.pk}))
        self.assertEqual(StoryView.objects.filter(story=story, viewer=self.user2).count(), 1)

        with self.assertRaises(IntegrityError):
            StoryView.objects.create(story=story, viewer=self.user2)

    def test_story_viewer_navigation_and_privacy(self):
        s1 = self._create_story(self.user1, caption='First')
        s2 = self._create_story(self.user1, caption='Second')

        # Non-owner view does not expose viewers list
        self.client.force_login(self.user2)
        res_other = self.client.get(reverse('stories:view', kwargs={'pk': s1.pk}))
        self.assertEqual(res_other.status_code, 200)
        self.assertEqual(res_other.context['next_url'], reverse('stories:view', kwargs={'pk': s2.pk}))
        self.assertIsNone(res_other.context['viewers'])

        # Owner sees view count and viewer list
        self.client.force_login(self.user1)
        res_owner = self.client.get(reverse('stories:view', kwargs={'pk': s1.pk}))
        self.assertEqual(res_owner.status_code, 200)
        self.assertEqual(res_owner.context['views_count'], 1)
        self.assertEqual(len(res_owner.context['viewers']), 1)

    def test_seed_demo_stories_is_idempotent(self):
        for uname in ['travel.explorer', 'food.stories', 'creative.studio',
                      'tech.insider', 'nature.diaries', 'campus.connect']:
            User.objects.create_user(username=uname, password='Password123!')

        call_command('seed_demo_stories')
        first_count = Story.objects.filter(is_demo=True).count()
        self.assertEqual(first_count, 14)

        call_command('seed_demo_stories')
        second_count = Story.objects.filter(is_demo=True).count()
        self.assertEqual(second_count, first_count)

    def test_cleanup_expired_stories_command(self):
        active = self._create_story(self.user1, expired=False)
        expired = self._create_story(self.user1, expired=True)
        call_command('cleanup_expired_stories')
        self.assertTrue(Story.objects.filter(pk=active.pk).exists())
        self.assertFalse(Story.objects.filter(pk=expired.pk).exists())
