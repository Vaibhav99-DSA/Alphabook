import io
import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from posts.models import Post
from stories.models import Story

User = get_user_model()

DEMO_STORIES = {
    'travel.explorer': {
        'palette': ((29, 78, 216), (14, 165, 233)),
        'tag': 'TRAVEL',
        'items': [
            ('Golden hour over the coastal cliffs — every mile worth it.', 'Chasing Horizons'),
            ('Morning espresso in a quiet cobblestone alley before the city wakes.', 'Old Town Mornings'),
            ('Window seat views above the clouds. Next stop: new adventures.', 'Takeoff Ready'),
        ],
    },
    'food.stories': {
        'palette': ((234, 88, 12), (245, 158, 11)),
        'tag': 'FOOD',
        'items': [
            ('Freshly plated and straight from the kitchen. Bon appetit!', 'Chef Special'),
            ('Crispy edges, warm spices, and the best comfort bowl in town.', 'Weekend Craving'),
        ],
    },
    'creative.studio': {
        'palette': ((109, 40, 217), (59, 130, 246)),
        'tag': 'DESIGN',
        'items': [
            ('Exploring bold royal blue palettes for our next brand identity.', 'Color Study'),
            ('Sketching ideas on paper before bringing them to life in pixels.', 'Studio Process'),
            ('Minimal geometry meets clean typography. Less, but better.', 'Type & Form'),
        ],
    },
    'tech.insider': {
        'palette': ((15, 23, 42), (37, 99, 235)),
        'tag': 'TECH',
        'items': [
            ('Clean architecture and coffee — shipping new features today.', 'Build Mode'),
            ('Late-night debugging paid off. Zero errors, all tests green.', 'Shipped It'),
        ],
    },
    'nature.diaries': {
        'palette': ((5, 150, 105), (14, 116, 144)),
        'tag': 'NATURE',
        'items': [
            ('Sunlight filtering through the pine canopy on today’s trail.', 'Forest Light'),
            ('Still water reflecting the evening sky. Pure calm.', 'Lake Mirror'),
        ],
    },
    'campus.connect': {
        'palette': ((37, 99, 235), (79, 70, 229)),
        'tag': 'CAMPUS',
        'items': [
            ('Study session at the quad before finals week kicks off!', 'Library Crew'),
            ('Campus sunset after the club showcase. Great energy today.', 'Student Life'),
        ],
    },
}


def _load_font(size, bold=False):
    candidates = [
        'C:/Windows/Fonts/segoeuib.ttf' if bold else 'C:/Windows/Fonts/segoeui.ttf',
        'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _create_story_image(base_image_bytes, palette, tag, title, caption, username):
    """Build a polished 720x1280 vertical story image using an existing photo when available."""
    width, height = 720, 1280
    c1, c2 = palette

    # Create smooth diagonal gradient background
    canvas = Image.new('RGB', (width, height), c1)
    draw = ImageDraw.Draw(canvas)
    for y in range(height):
        t = y / (height - 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Subtle decorative circles
    overlay = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([-120, -100, 380, 400], fill=(255, 255, 255, 28))
    od.ellipse([420, 820, 920, 1320], fill=(255, 255, 255, 24))
    canvas = Image.alpha_composite(canvas.convert('RGBA'), overlay).convert('RGB')

    # If we have a real community photo, blend it softly in background and frame it sharply in center
    if base_image_bytes:
        try:
            with Image.open(io.BytesIO(base_image_bytes)) as src:
                src = src.convert('RGB')
                # Soft blurred background layer
                bg = src.copy()
                bg_ratio = max(width / bg.width, height / bg.height)
                bg = bg.resize((int(bg.width * bg_ratio), int(bg.height * bg_ratio)), Image.Resampling.LANCZOS)
                left = (bg.width - width) // 2
                top = (bg.height - height) // 2
                bg = bg.crop((left, top, left + width, top + height)).filter(ImageFilter.GaussianBlur(24))
                canvas = Image.blend(bg, canvas, alpha=0.45)

                # Center framed photo card
                card_w, card_h = 620, 620
                card_x = (width - card_w) // 2
                card_y = 240
                ph_ratio = max(card_w / src.width, card_h / src.height)
                ph = src.resize((int(src.width * ph_ratio), int(src.height * ph_ratio)), Image.Resampling.LANCZOS)
                pl = (ph.width - card_w) // 2
                pt = (ph.height - card_h) // 2
                ph = ph.crop((pl, pt, pl + card_w, pt + card_h))

                # Rounded mask
                mask = Image.new('L', (card_w, card_h), 0)
                ImageDraw.Draw(mask).rounded_rectangle([0, 0, card_w, card_h], radius=32, fill=255)
                canvas.paste(ph, (card_x, card_y), mask)
        except OSError:
            pass

    # Bottom gradient scrim for readable text
    scrim = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(780, height):
        alpha = int(190 * ((y - 780) / (height - 780)))
        sd.line([(0, y), (width, y)], fill=(15, 23, 42, alpha))
    canvas = Image.alpha_composite(canvas.convert('RGBA'), scrim).convert('RGB')
    draw = ImageDraw.Draw(canvas)

    tag_font = _load_font(22, bold=True)
    title_font = _load_font(44, bold=True)
    body_font = _load_font(26, bold=False)

    # Pill tag at top
    pill_w = 180
    pill_h = 46
    draw.rounded_rectangle([50, 150, 50 + pill_w, 150 + pill_h], radius=23, fill=(255, 255, 255))
    draw.text((78, 160), f'{tag} STORY', fill=c1, font=tag_font)

    # Headline
    draw.text((52, 920), title, fill=(255, 255, 255), font=title_font)

    # Wrap caption text
    words = caption.split()
    lines = []
    current = ''
    for word in words:
        test = f'{current} {word}'.strip()
        if len(test) > 36:
            lines.append(current)
            current = word
        else:
            current = test
    if current:
        lines.append(current)

    y_pos = 995
    for line in lines[:3]:
        draw.text((52, y_pos), line, fill=(226, 232, 240), font=body_font)
        y_pos += 38

    # Subtle brand footer
    draw.text((52, 1180), f'@{username}  •  ALPHABOOK DEMO', fill=(191, 219, 254), font=_load_font(20, bold=True))

    buf = io.BytesIO()
    canvas.save(buf, format='JPEG', quality=88)
    buf.seek(0)
    return buf.read()


class Command(BaseCommand):
    help = 'Idempotently seed demo Stories for the six Alphabook community accounts.'

    def handle(self, *args, **options):
        now = timezone.now()
        created_count = 0
        skipped_count = 0

        for username, config in DEMO_STORIES.items():
            user = User.objects.filter(username=username).select_related('profile').first()
            if not user:
                self.stdout.write(self.style.WARNING(f'Account @{username} not found — skipping.'))
                continue
            if not user.profile.bio.startswith('[Demo Community]'):
                self.stdout.write(
                    self.style.WARNING(
                        f'Account @{username} is missing [Demo Community] bio marker — skipping.'
                    )
                )
                continue

            # Gather existing post images for this demo account to keep visuals relevant & distinct
            post_images = list(
                Post.objects.filter(author=user)
                .exclude(image='')
                .order_by('id')
                .values_list('image', flat=True)
            )

            for idx, (caption, title) in enumerate(config['items']):
                demo_key = f'demo_story_{username}_{idx + 1}'
                existing = Story.objects.filter(demo_key=demo_key).first()
                if existing:
                    if not existing.is_expired:
                        skipped_count += 1
                        continue
                    # Refresh expired demo story cleanly without touching real user stories
                    existing.delete_with_file()

                base_img_bytes = None
                if post_images:
                    rel_path = post_images[idx % len(post_images)]
                    try:
                        with default_storage.open(rel_path, 'rb') as f:
                            base_img_bytes = f.read()
                    except Exception:
                        base_img_bytes = None

                img_bytes = _create_story_image(
                    base_image_bytes=base_img_bytes,
                    palette=config['palette'],
                    tag=config['tag'],
                    title=title,
                    caption=caption,
                    username=username,
                )

                story = Story(
                    author=user,
                    caption=caption,
                    expires_at=now + timedelta(hours=24),
                    is_demo=True,
                    demo_key=demo_key,
                )
                filename = f'{username}_story_{idx + 1}.jpg'
                story.image.save(filename, ContentFile(img_bytes), save=True)
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Demo stories complete: {created_count} created, {skipped_count} already active.'
            )
        )
