from django.core.management.base import BaseCommand
from django.utils import timezone

from stories.models import Story


class Command(BaseCommand):
    help = 'Delete expired Story records and remove their associated image files.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show how many expired stories would be deleted without removing anything.',
        )

    def handle(self, *args, **options):
        now = timezone.now()
        expired_qs = Story.objects.filter(expires_at__lte=now)
        count = expired_qs.count()

        if options['dry_run']:
            self.stdout.write(f'[Dry run] {count} expired story(ies) would be deleted.')
            return

        deleted = 0
        for story in expired_qs.iterator():
            story.delete_with_file()
            deleted += 1

        self.stdout.write(self.style.SUCCESS(f'Deleted {deleted} expired story(ies) and their files.'))
