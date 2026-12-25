import os
import re
import uuid
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

from profiles.models import validate_image_file

User = get_user_model()

HASHTAG_REGEX = re.compile(r'#([A-Za-z0-9_]+)')


def post_image_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f'posts/{instance.author.id}_{uuid.uuid4().hex[:10]}{ext}'


class Post(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    caption = models.TextField(max_length=2000, blank=True)
    image = models.ImageField(
        upload_to=post_image_upload_path,
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    hashtags = models.CharField(max_length=500, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['author', '-created_at']),
            models.Index(fields=['-created_at']),
        ]

    def clean(self):
        if not (self.caption and self.caption.strip()) and not self.image:
            raise ValidationError('A post must contain a caption, an image, or both.')

    def extract_hashtags(self):
        if not self.caption:
            return ''
        tags = []
        seen = set()
        for match in HASHTAG_REGEX.findall(self.caption):
            tag = match.lower()
            if tag not in seen:
                seen.add(tag)
                tags.append(tag)
        return ','.join(tags)

    @property
    def hashtag_list(self):
        if not self.hashtags:
            return []
        return [t for t in self.hashtags.split(',') if t]

    def save(self, *args, **kwargs):
        self.hashtags = self.extract_hashtags()
        self.full_clean()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('posts:detail', kwargs={'pk': self.pk})

    def __str__(self):
        preview = (self.caption[:40] + '...') if len(self.caption) > 40 else self.caption
        return f'Post by @{self.author.username}: {preview or "[Image]"}'
