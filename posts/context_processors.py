from collections import Counter
from django.contrib.auth import get_user_model

from profiles.models import Follow
from .models import Post

User = get_user_model()


def sidebar_context(request):
    if not request.user.is_authenticated:
        return {}

    following_ids = set(
        Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
    )
    exclude_ids = following_ids | {request.user.id}

    suggested_users = (
        User.objects.exclude(id__in=exclude_ids)
        .select_related('profile')
        .order_by('-date_joined')[:5]
    )

    tag_counter = Counter()
    recent_tags = Post.objects.exclude(hashtags='').values_list('hashtags', flat=True)[:200]
    for tag_str in recent_tags:
        for tag in tag_str.split(','):
            t = tag.strip()
            if t:
                tag_counter[t] += 1
    trending_hashtags = [{'tag': tag, 'count': count} for tag, count in tag_counter.most_common(6)]

    return {
        'suggested_users': suggested_users,
        'trending_hashtags': trending_hashtags,
    }
