import hashlib
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw, ImageFont

from posts.models import Post

User = get_user_model()

DEMO_ACCOUNTS = [
    {
        "username": "travel.explorer",
        "email": "travel.explorer@demo.alphabook.local",
        "display_name": "Travel Explorer",
        "bio": "[Demo Community] Mountain trails, scenic routes, and stories from around the world.",
        "location": "Global",
        "avatar_color": (37, 99, 235),    # Royal Blue
        "initials": "TE",
        "posts": [
            ("hero-travel.jpg", "Chasing golden hour above the clouds. Nothing resets the mind like a quiet mountain ridge. #Travel #Mountains #Adventure"),
            ("hero-campus.jpg", "Weekend itinerary tip: leave early, pack light, and say yes to the scenic detour. #Travel #Explore"),
            ("hero-creative.jpg", "Planning our next photo diary with maps, notebooks, and a fresh roll of ideas. #Travel #Photography"),
        ],
    },
    {
        "username": "food.stories",
        "email": "food.stories@demo.alphabook.local",
        "display_name": "Food Stories",
        "bio": "[Demo Community] Homemade comfort food, neighborhood gems, and kitchen experiments.",
        "location": "Kitchen Studio",
        "avatar_color": (234, 88, 12),    # Warm Coral / Orange
        "initials": "FS",
        "posts": [
            ("hero-creative.jpg", "Slow-roasted tomato pasta with fresh basil and a crisp drizzle of olive oil. Simple ingredients always win. #Food #Cooking"),
            ("hero-campus.jpg", "Saturday morning coffee ritual before the city wakes up. #Coffee #FoodStories"),
            ("hero-travel.jpg", "Best meals always happen right after a long scenic walk. #Food #TravelEats"),
        ],
    },
    {
        "username": "creative.studio",
        "email": "creative.studio@demo.alphabook.local",
        "display_name": "Creative Studio",
        "bio": "[Demo Community] Visual design, typography, sketches, and everyday creative inspiration.",
        "location": "Design District",
        "avatar_color": (124, 58, 237),   # Violet / Purple
        "initials": "CS",
        "posts": [
            ("hero-creative.jpg", "Exploring clean royal blue and white interface systems today—clarity makes every interaction feel effortless. #Design #Creativity #UI"),
            ("hero-campus.jpg", "Feedback sessions with the team always sharpen the final concept. #Design #Collaboration"),
            ("hero-travel.jpg", "Drawing color palettes directly from morning skies and alpine lakes. #Art #Inspiration"),
        ],
    },
    {
        "username": "tech.insider",
        "email": "tech.insider@demo.alphabook.local",
        "display_name": "Tech Insider",
        "bio": "[Demo Community] Clean code, web engineering notes, and thoughtful developer tools.",
        "location": "Localhost",
        "avatar_color": (13, 148, 136),   # Teal
        "initials": "TI",
        "posts": [
            ("hero-campus.jpg", "Ship small, test early, and keep your backend rock solid. Boring architecture scales best. #Tech #Django #Coding"),
            ("hero-creative.jpg", "Favorite productivity habit this week: writing down one clear goal before opening the editor. #Tech #Developers"),
            ("hero-travel.jpg", "Remote work view for the afternoon—reliable Wi-Fi and open skies. #Tech #RemoteWork"),
        ],
    },
    {
        "username": "nature.diaries",
        "email": "nature.diaries@demo.alphabook.local",
        "display_name": "Nature Diaries",
        "bio": "[Demo Community] Quiet forests, coastal light, and outdoor moments worth slowing down for.",
        "location": "Pacific Trail",
        "avatar_color": (5, 150, 105),    # Emerald Green
        "initials": "ND",
        "posts": [
            ("hero-travel.jpg", "Early mist rolling across the lake before sunrise. Nature never rushes, yet everything gets done. #Nature #Outdoors"),
            ("hero-creative.jpg", "Field notes and sketches from a quiet afternoon under the pines. #Nature #Journal"),
            ("hero-campus.jpg", "Fresh air breaks between study sessions make all the difference. #Nature #Mindfulness"),
        ],
    },
    {
        "username": "campus.connect",
        "email": "campus.connect@demo.alphabook.local",
        "display_name": "Campus Connect",
        "bio": "[Demo Community] Student projects, study sessions, campus clubs, and learning together.",
        "location": "University Commons",
        "avatar_color": (79, 70, 229),    # Indigo
        "initials": "CC",
        "posts": [
            ("hero-campus.jpg", "Late-afternoon study sprint with the team ahead of demo day. Coffee and whiteboards FTW! #Campus #Students #Learning"),
            ("hero-creative.jpg", "Design club showcase prep is officially underway in the main studio. #Campus #Community"),
            ("hero-travel.jpg", "Outdoor weekend retreat with the photography society. #Campus #Events"),
        ],
    },
]


def _make_avatar_png(initials: str, bg_color: tuple) -> ContentFile:
    size = 320
    img = Image.new("RGB", (size, size), bg_color)
    draw = ImageDraw.Draw(img)
    # Subtle inner highlight ring
    draw.ellipse((14, 14, size - 14, size - 14), outline=(219, 234, 254), width=6)
    font = ImageFont.load_default(size=110) if hasattr(ImageFont, "load_default") else ImageFont.load_default()
    try:
        bbox = draw.textbbox((0, 0), initials, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(((size - tw) / 2, (size - th) / 2 - 10), initials, fill=(255, 255, 255), font=font)
    except Exception:
        draw.text((size // 3, size // 3), initials, fill=(255, 255, 255))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return ContentFile(buf.getvalue(), name=f"demo_{initials.lower()}.png")


class Command(BaseCommand):
    help = (
        "Idempotently seed 6 clearly marked [Demo Community] accounts with avatars "
        "and 18 sample posts with images for local development. Never modifies real users."
    )

    def handle(self, *args, **options):
        hero_dir = Path(settings.BASE_DIR) / "static" / "img" / "hero"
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
                profile = user.profile
                if was_created:
                    user.first_name = entry["display_name"]
                    user.set_unusable_password()
                    user.save(update_fields=["first_name", "password"])
                    created_users += 1
                    profile.bio = entry["bio"]
                    profile.location = entry["location"]
                    profile.avatar.save(
                        f"demo_{entry['username'].replace('.', '_')}.png",
                        _make_avatar_png(entry["initials"], entry["avatar_color"]),
                        save=False,
                    )
                    profile.save()
                else:
                    if not profile.bio.startswith("[Demo Community]"):
                        self.stdout.write(
                            self.style.WARNING(f"Skipped existing non-demo user '@{entry['username']}'.")
                        )
                        continue
                    expected_avatar = _make_avatar_png(entry["initials"], entry["avatar_color"])
                    expected_bytes = expected_avatar.read()
                    expected_digest = hashlib.sha256(expected_bytes).digest()
                    needs_avatar_update = not profile.avatar
                    if not needs_avatar_update:
                        try:
                            with profile.avatar.storage.open(profile.avatar.name, "rb") as f:
                                current_digest = hashlib.sha256(f.read()).digest()
                            needs_avatar_update = current_digest != expected_digest
                        except Exception:
                            needs_avatar_update = True
                    if needs_avatar_update:
                        profile.avatar.save(
                            f"demo_{entry['username'].replace('.', '_')}.png",
                            ContentFile(expected_bytes),
                            save=True,
                        )

                for idx, (img_name, caption) in enumerate(entry["posts"], start=1):
                    post, post_created = Post.objects.get_or_create(
                        author=user,
                        caption=caption,
                    )
                    if post_created:
                        created_posts += 1
                    img_path = hero_dir / img_name
                    if img_path.exists() and not post.image:
                        post.image.save(
                            f"demo_{entry['username'].replace('.', '_')}_{idx}.jpg",
                            ContentFile(img_path.read_bytes()),
                            save=True,
                        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data seed complete: {created_users} new demo user(s), {created_posts} new demo post(s)."
            )
        )
