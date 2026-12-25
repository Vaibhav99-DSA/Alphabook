from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from interactions.models import Comment, Like
from posts.models import Post
from profiles.models import Follow

User = get_user_model()

DEMO_USERNAMES = [
    "travel.explorer",
    "food.stories",
    "creative.studio",
    "tech.insider",
    "nature.diaries",
    "campus.connect",
]

FOLLOW_PAIRS = [
    ("travel.explorer", "nature.diaries"),
    ("travel.explorer", "food.stories"),
    ("food.stories", "creative.studio"),
    ("food.stories", "travel.explorer"),
    ("creative.studio", "tech.insider"),
    ("creative.studio", "campus.connect"),
    ("tech.insider", "creative.studio"),
    ("tech.insider", "campus.connect"),
    ("nature.diaries", "travel.explorer"),
    ("nature.diaries", "campus.connect"),
    ("campus.connect", "tech.insider"),
    ("campus.connect", "creative.studio"),
]

SAMPLE_COMMENTS = {
    "travel.explorer": "Adding this to my weekend bucket list right away!",
    "food.stories": "Such a cozy vibe—would love to try this spot.",
    "creative.studio": "The colors and composition here are spot on.",
    "tech.insider": "Clean setup and great energy. Keep sharing!",
    "nature.diaries": "Love the calm atmosphere in this shot.",
    "campus.connect": "This is awesome—sharing it with our study group!",
}


class Command(BaseCommand):
    help = (
        "Idempotently add sample likes, comments, and follows strictly between "
        "[Demo Community] accounts. Never touches real user accounts."
    )

    def handle(self, *args, **options):
        demo_users = {
            u.username: u
            for u in User.objects.filter(username__in=DEMO_USERNAMES).select_related("profile")
            if u.profile.bio.startswith("[Demo Community]")
        }
        if len(demo_users) < 2:
            self.stdout.write(self.style.WARNING("Not enough demo accounts found. Run seed_demo_data first."))
            return

        created_follows = 0
        created_likes = 0
        created_comments = 0

        with transaction.atomic():
            for follower_name, target_name in FOLLOW_PAIRS:
                follower = demo_users.get(follower_name)
                target = demo_users.get(target_name)
                if not follower or not target or follower == target:
                    continue
                _, was_created = Follow.objects.get_or_create(follower=follower, following=target)
                if was_created:
                    created_follows += 1

            demo_posts = list(
                Post.objects.filter(author__in=demo_users.values()).select_related("author").order_by("id")
            )
            usernames = list(demo_users.keys())

            for idx, post in enumerate(demo_posts):
                # 2 likes per demo post from other demo accounts
                for offset in (1, 2):
                    actor_name = usernames[(idx + offset) % len(usernames)]
                    actor = demo_users[actor_name]
                    if actor == post.author:
                        continue
                    _, was_created = Like.objects.get_or_create(user=actor, post=post)
                    if was_created:
                        created_likes += 1

                # 1 natural comment per demo post from another demo account
                commenter_name = usernames[(idx + 3) % len(usernames)]
                commenter = demo_users[commenter_name]
                if commenter != post.author:
                    text = SAMPLE_COMMENTS[commenter_name]
                    _, was_created = Comment.objects.get_or_create(
                        author=commenter,
                        post=post,
                        content=text,
                    )
                    if was_created:
                        created_comments += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo engagement complete: {created_follows} follow(s), "
                f"{created_likes} like(s), {created_comments} comment(s) added."
            )
        )
