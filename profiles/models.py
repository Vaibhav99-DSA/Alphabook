import os
import uuid
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

User = get_user_model()


def validate_image_file(file):
    """Validate uploaded image extension and size."""
    ext = os.path.splitext(file.name)[1].lower()
    allowed = getattr(settings, 'ALLOWED_IMAGE_EXTENSIONS', {'.jpg', '.jpeg', '.png', '.gif', '.webp'})
    if ext not in allowed:
        raise ValidationError(
            f'Unsupported image format ({ext}). Allowed formats: {", ".join(sorted(allowed))}.'
        )
    max_size = getattr(settings, 'MAX_IMAGE_UPLOAD_SIZE', 5 * 1024 * 1024)
    if file.size > max_size:
        raise ValidationError(f'Image file size must not exceed {max_size // (1024 * 1024)} MB.')


def avatar_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f'avatars/{instance.user.id}_{uuid.uuid4().hex[:8]}{ext}'


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(
        upload_to=avatar_upload_path,
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    bio = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=120, blank=True)
    website = models.URLField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'@{self.user.username}'

    def get_absolute_url(self):
        return reverse('profiles:detail', kwargs={'username': self.user.username})

    @property
    def display_name(self):
        full = self.user.get_full_name().strip()
        return full if full else self.user.username

    @property
    def initials(self):
        name = self.display_name
        parts = name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return name[:2].upper() if name else 'U'


class Follow(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following_set')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers_set')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['follower', 'following'],
                name='unique_follow_relationship',
            ),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F('following')),
                name='prevent_self_follow',
            ),
        ]
        indexes = [
            models.Index(fields=['follower', 'created_at']),
            models.Index(fields=['following', 'created_at']),
        ]
        ordering = ['-created_at']

    def clean(self):
        if self.follower_id and self.following_id and self.follower_id == self.following_id:
            raise ValidationError('You cannot follow yourself.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'@{self.follower.username} follows @{self.following.username}'
