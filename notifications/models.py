from django.contrib.auth import get_user_model
from django.db import models

from posts.models import Post

User = get_user_model()


class Notification(models.Model):
    TYPE_LIKE = 'like'
    TYPE_COMMENT = 'comment'
    TYPE_FOLLOW = 'follow'

    NOTIFICATION_TYPES = [
        (TYPE_LIKE, 'Like'),
        (TYPE_COMMENT, 'Comment'),
        (TYPE_FOLLOW, 'Follow'),
    ]

    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    actor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='acted_notifications',
    )
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='notifications',
        blank=True,
        null=True,
    )
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', '-created_at']),
        ]

    def __str__(self):
        return f'{self.actor.username} {self.notification_type} -> {self.recipient.username}'

    @property
    def message(self):
        if self.notification_type == self.TYPE_LIKE:
            return 'liked your post'
        if self.notification_type == self.TYPE_COMMENT:
            return 'commented on your post'
        if self.notification_type == self.TYPE_FOLLOW:
            return 'started following you'
        return 'interacted with you'
