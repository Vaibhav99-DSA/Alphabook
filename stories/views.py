from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from posts.views import DEMO_USERNAMES

from .forms import StoryForm
from .models import Story, StoryView
from .utils import get_story_tray_data

User = get_user_model()


@login_required
def create_story_view(request):
    if request.method == 'POST':
        form = StoryForm(request.POST, request.FILES)
        if form.is_valid():
            story = form.save(commit=False)
            story.author = request.user
            story.save()
            messages.success(request, 'Your story has been published and will be visible for 24 hours!')
            return redirect('posts:feed')
    else:
        form = StoryForm()

    return render(request, 'stories/create.html', {'form': form})


def story_viewer_view(request, pk):
    story = (
        Story.objects.filter(pk=pk)
        .select_related('author', 'author__profile')
        .first()
    )

    is_demo_story = (
        story is not None
        and story.author.username in DEMO_USERNAMES
        and story.author.profile.bio.startswith('[Demo Community]')
    )
    if not request.user.is_authenticated and not is_demo_story:
        return redirect('accounts:login')

    if story is None or story.is_expired:
        return render(
            request,
            'stories/unavailable.html',
            {'is_expired': story is not None and story.is_expired},
            status=404,
        )

    is_owner = request.user.is_authenticated and story.author_id == request.user.id

    # Record unique view for authenticated non-owners only
    if request.user.is_authenticated and not is_owner:
        StoryView.objects.get_or_create(story=story, viewer=request.user)

    # All active stories by this author for progress bar & intra-author navigation
    author_stories = list(
        Story.objects.filter(author=story.author, expires_at__gt=timezone.now())
        .order_by('created_at')
    )
    try:
        current_index = [s.id for s in author_stories].index(story.id)
    except ValueError:
        author_stories = [story]
        current_index = 0

    prev_url = None
    next_url = None

    if current_index > 0:
        prev_url = reverse('stories:view', kwargs={'pk': author_stories[current_index - 1].id})
    if current_index < len(author_stories) - 1:
        next_url = reverse('stories:view', kwargs={'pk': author_stories[current_index + 1].id})

    # If at boundary, link to previous / next author's story group
    if request.user.is_authenticated:
        own_group, other_groups = get_story_tray_data(request.user)
        ordered_groups = ([own_group] if own_group else []) + other_groups
        group_ids = [g['author'].id for g in ordered_groups]

        if story.author_id in group_ids:
            g_idx = group_ids.index(story.author_id)
            if not prev_url and g_idx > 0:
                prev_group = ordered_groups[g_idx - 1]
                prev_url = reverse('stories:view', kwargs={'pk': prev_group['stories'][-1].id})
            if not next_url and g_idx < len(ordered_groups) - 1:
                next_group = ordered_groups[g_idx + 1]
                next_url = reverse('stories:view', kwargs={'pk': next_group['first_story_id']})

    viewers = None
    views_count = None
    if is_owner:
        view_qs = (
            StoryView.objects.filter(story=story)
            .select_related('viewer', 'viewer__profile')
            .order_by('-viewed_at')
        )
        views_count = view_qs.count()
        viewers = list(view_qs)

    return render(request, 'stories/viewer.html', {
        'story': story,
        'author_stories': author_stories,
        'current_index': current_index,
        'prev_url': prev_url,
        'next_url': next_url,
        'is_owner': is_owner,
        'views_count': views_count,
        'viewers': viewers,
    })


@login_required
def user_story_view(request, username):
    """Redirect to the first unseen (or first active) story for a given user."""
    target_user = get_object_or_404(User, username=username)
    active_stories = list(
        Story.objects.filter(author=target_user, expires_at__gt=timezone.now())
        .order_by('created_at')
    )
    if not active_stories:
        return render(
            request,
            'stories/unavailable.html',
            {'is_expired': False, 'target_username': target_user.username},
            status=404,
        )

    viewed_ids = set(
        StoryView.objects.filter(
            viewer=request.user,
            story_id__in=[s.id for s in active_stories],
        ).values_list('story_id', flat=True)
    )
    target_story = next((s for s in active_stories if s.id not in viewed_ids), active_stories[0])
    return redirect('stories:view', pk=target_story.id)


@login_required
@require_POST
def delete_story_view(request, pk):
    story = get_object_or_404(Story, pk=pk, author=request.user)
    story.delete_with_file()
    messages.info(request, 'Story deleted.')
    return redirect('posts:feed')


@login_required
def mark_story_viewed_view(request, pk):
    """Optional JSON endpoint for recording a view asynchronously."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required.'}, status=405)
    story = Story.objects.filter(pk=pk, expires_at__gt=timezone.now()).first()
    if not story:
        return JsonResponse({'error': 'Story not found or expired.'}, status=404)
    if story.author_id != request.user.id:
        StoryView.objects.get_or_create(story=story, viewer=request.user)
    return JsonResponse({'ok': True})
