from django.contrib.auth import get_user_model

from .models import Notification

User = get_user_model()


def create_notification(recipient, actor, notification_type, post=None):
    """Create a notification unless the actor is the recipient."""
    if not recipient or not actor or recipient.pk == actor.pk:
        return None
    if notification_type == Notification.TYPE_LIKE and post is not None:
        exists = Notification.objects.filter(
            recipient=recipient,
            actor=actor,
            notification_type=notification_type,
            post=post,
        ).exists()
        if exists:
            return None
    if notification_type == Notification.TYPE_FOLLOW:
        exists = Notification.objects.filter(
            recipient=recipient,
            actor=actor,
            notification_type=notification_type,
        ).exists()
        if exists:
            return None
    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        notification_type=notification_type,
        post=post,
    )
