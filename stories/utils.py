from collections import defaultdict

from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Story, StoryView

User = get_user_model()


def get_story_tray_data(request_user):
    """
    Build the ordered list of active story groups for the Home feed tray.
    Returns (own_group, other_groups) where each group is a dict:
      {
          'author': User,
          'stories': list[Story],
          'has_unseen': bool,
          'latest_at': datetime,
          'first_story_id': int,
          'next_story_id': int,
      }
    """
    now = timezone.now()
    active_stories = list(
        Story.objects.filter(expires_at__gt=now)
        .select_related('author', 'author__profile')
        .order_by('author_id', 'created_at')
    )

    if not active_stories:
        return None, []

    story_ids = [s.id for s in active_stories]
    viewed_ids = set(
        StoryView.objects.filter(
            viewer=request_user,
            story_id__in=story_ids,
        ).values_list('story_id', flat=True)
    )

    grouped = defaultdict(list)
    authors = {}
    for story in active_stories:
        grouped[story.author_id].append(story)
        authors[story.author_id] = story.author

    own_group = None
    other_groups = []

    for author_id, stories in grouped.items():
        author = authors[author_id]
        unseen_stories = [s for s in stories if s.id not in viewed_ids]
        has_unseen = bool(unseen_stories)
        next_story = unseen_stories[0] if unseen_stories else stories[0]
        group = {
            'author': author,
            'stories': stories,
            'has_unseen': has_unseen,
            'latest_at': stories[-1].created_at,
            'first_story_id': stories[0].id,
            'next_story_id': next_story.id,
        }
        if author_id == request_user.id:
            own_group = group
        else:
            other_groups.append(group)

    # Sort other users: unseen first, then most recently posted
    other_groups.sort(key=lambda g: (not g['has_unseen'], -g['latest_at'].timestamp()))
    return own_group, other_groups
