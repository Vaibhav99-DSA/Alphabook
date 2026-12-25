from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from posts.models import Post

User = get_user_model()

DEMO_ACCOUNTS = [
    {
        "username": "travel_explorer",
        "email": "travel_explorer@demo.alphabook.local",
        "display_name": "Travel Explorer",
        "bio": "[Demo Community] Mountain trails, scenic routes, and stories from around the world.",
        "location": "Global",
        "posts": [
            "Chasing golden hour above the clouds. Nothing resets the mind like a quiet mountain ridge. #Travel #Mountains #Adventure",
            "Weekend itinerary tip: leave early, pack light, and say yes to the scenic detour. #Travel #Explore",
        ],
    },
    {
        "username": "food_stories",
        "email": "food_stories@demo.alphabook.local",
        "display_name": "Food Stories",
        "bio": "[Demo Community] Homemade comfort food, neighborhood gems, and kitchen experiments.",
        "location": "Kitchen Studio",
        "posts": [
            "Slow-roasted tomato pasta with fresh basil and a crisp drizzle of olive oil. Simple ingredients always win. #Food #Cooking",
            "Saturday morning coffee ritual before the city wakes up. #Coffee #FoodStories",
        ],
    },
    {
        "username": "creative_studio",
        "email": "creative_studio@demo.alphabook.local",
        "display_name": "Creative Studio",
        "bio": "[Demo Community] Visual design, typography, sketches, and everyday creative inspiration.",
        "location": "Design District",
        "posts": [
            "Exploring clean royal blue and white interface systems today—clarity makes every interaction feel effortless. #Design #Creativity #UI",
            "Sketch first, pixels second. Five minutes with a notebook saves an hour on screen. #Design #Studio",
        ],
    },
    {
        "username": "tech_insider",
        "email": "tech_insider@demo.alphabook.local",
        "display_name": "Tech Insider",
        "bio": "[Demo Community] Clean code, web engineering notes, and thoughtful developer tools.",
        "location": "Localhost",
        "posts": [
            "Ship small, test early, and keep your backend rock solid. Boring architecture scales best. #Tech #Django #Coding",
            "Favorite productivity habit this week: writing down one clear goal before opening the editor. #Tech #Developers",
        ],
    },
    {
        "username": "nature_diaries",
        "email": "nature_diaries@demo.alphabook.local",
        "display_name": "Nature Diaries",
        "bio": "[Demo Community] Quiet forests, coastal light, and outdoor moments worth slowing down for.",
        "location": "Pacific Trail",
        "posts": [
            "Early mist rolling across the lake before sunrise. Nature never rushes, yet everything gets done. #Nature #Outdoors",
            "Took the long walk through the pines after the rain. Fresh air fixes almost everything. #Nature #Mindfulness",
        ],
    },
    {
        "username": "campus_connect",
        "email": "campus_connect@demo.alphabook.local",
        "display_name": "Campus Connect",
        "bio": "[Demo Community] Student projects, study sessions, campus clubs, and learning together.",
        "location": "University Commons",
        "posts": [
            "Late-afternoon study sprint with the team ahead of demo day. Coffee and whiteboards FTW! #Campus #Students #Learning",
            "New club showcase this Friday in the main lounge—come share what you are building. #Campus #Community",
        ],
    },
]


class Command(BaseCommand):
    help = (
        "Idempotently seed clearly marked [Demo Community] accounts and sample posts "
        "for local development and portfolio previews. Never modifies existing real users."
    )

    def handle(self, *args, **options):
        created_users = 0
        created_posts = 0

        with transaction.atomic():
            for entry in DEMO_ACCOUNTS:
                user, was_created = User.objects.get_or_create(
                    username=entry["username"],
                    defaults={
                        "email": entry["email"],
                        "is_active": True,
                    },
                )
                if was_created:
                    user.set_unusable_password()
                    user.save(update_fields=["password"])
                    created_users += 1

                    profile = user.profile
                    profile.display_name = entry["display_name"]
                    profile.bio = entry["bio"]
                    profile.location = entry["location"]
                    profile.save(update_fields=["display_name", "bio", "location"])
                else:
                    # Never overwrite existing accounts unless they are already marked as demo
                    if not user.profile.bio.startswith("[Demo Community]"):
                        self.stdout.write(
                            self.style.WARNING(
                                f"Skipped existing non-demo user '@{entry['username']}'."
                            )
                        )
                        continue

                for caption in entry["posts"]:
                    _, post_created = Post.objects.get_or_create(
                        author=user,
                        caption=caption,
                    )
                    if post_created:
                        created_posts += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo community seed complete: {created_users} new demo user(s), "
                f"{created_posts} new demo post(s)."
            )
        )
