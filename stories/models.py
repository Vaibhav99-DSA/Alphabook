import os
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


def story_image_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower() or '.jpg'
    return f'stories/{instance.author_id}_{uuid.uuid4().hex[:10]}{ext}'


def default_story_expiration():
    return timezone.now() + timedelta(hours=24)


class StoryQuerySet(models.QuerySet):
    def active(self):
        return self.filter(expires_at__gt=timezone.now())

    def expired(self):
        return self.filter(expires_at__lte=timezone.now())


class StoryManager(models.Manager):
    def get_queryset(self):
        return StoryQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def expired(self):
        return self.get_queryset().expired()


class Story(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='stories',
    )
    image = models.ImageField(upload_to=story_image_upload_path)
    caption = models.CharField(max_length=220, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=default_story_expiration)
    is_demo = models.BooleanField(default=False, db_index=True)
    demo_key = models.CharField(max_length=100, blank=True, null=True, unique=True)

    objects = StoryManager()

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['author', '-created_at'], name='stories_author_created_idx'),
            models.Index(fields=['expires_at'], name='stories_expires_at_idx'),
            models.Index(fields=['-created_at'], name='stories_created_at_idx'),
        ]
        verbose_name_plural = 'Stories'

    def __str__(self):
        prefix = '[Demo] ' if self.is_demo else ''
        return f'{prefix}Story by @{self.author.username} ({self.created_at:%Y-%m-%d %H:%M})'

    def save(self, *args, **kwargs):
        if not self.expires_at:
            base_time = self.created_at or timezone.now()
            self.expires_at = base_time + timedelta(hours=24)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    def delete_with_file(self):
        image_field = self.image
        self.delete()
        if image_field and image_field.name:
            try:
                image_field.storage.delete(image_field.name)
            except OSError:
                pass


class StoryView(models.Model):
    story = models.ForeignKey(
        Story,
        on_delete=models.CASCADE,
        related_name='views',
    )
    viewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='story_views',
    )
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-viewed_at']
        constraints = [
            models.UniqueConstraint(
                fields=['story', 'viewer'],
                name='unique_story_view',
            ),
        ]
        indexes = [
            models.Index(fields=['viewer', 'story'], name='storyview_viewer_story_idx'),
        ]

    def __str__(self):
        return f'@{self.viewer.username} viewed story #{self.story_id}'
