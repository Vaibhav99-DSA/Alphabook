from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.forms import ProfileUpdateForm, UserUpdateForm
from notifications.models import Notification
from notifications.utils import create_notification
from posts.models import Post
from stories.models import Story, StoryView

from .models import Follow

User = get_user_model()


@login_required
def profile_detail_view(request, username):
    profile_user = get_object_or_404(User.objects.select_related('profile'), username=username)
    posts = (
        Post.objects.filter(author=profile_user)
        .select_related('author', 'author__profile')
        .annotate(likes_count=Count('likes', distinct=True), comments_count=Count('comments', distinct=True))
        .prefetch_related('comments__author', 'comments__author__profile')
    )

    liked_post_ids = set(request.user.likes.values_list('post_id', flat=True))
    saved_post_ids = set(request.user.saved_posts.values_list('post_id', flat=True))

    is_following = False
    if request.user != profile_user:
        is_following = Follow.objects.filter(follower=request.user, following=profile_user).exists()

    followers_count = profile_user.followers_set.count()
    following_count = profile_user.following_set.count()
    posts_count = posts.count()

    active_stories = list(
        Story.objects.filter(author=profile_user, expires_at__gt=timezone.now()).order_by('created_at')
    )
    has_active_story = bool(active_stories)
    has_unseen_story = False
    if has_active_story:
        viewed_ids = set(
            StoryView.objects.filter(
                viewer=request.user,
                story_id__in=[s.id for s in active_stories],
            ).values_list('story_id', flat=True)
        )
        has_unseen_story = any(s.id not in viewed_ids for s in active_stories)

    return render(request, 'profiles/detail.html', {
        'profile_user': profile_user,
        'profile': profile_user.profile,
        'posts': posts,
        'posts_count': posts_count,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_following': is_following,
        'liked_post_ids': liked_post_ids,
        'saved_post_ids': saved_post_ids,
        'has_active_story': has_active_story,
        'has_unseen_story': has_unseen_story,
    })


@login_required
def profile_edit_view(request):
    user_form = UserUpdateForm(instance=request.user)
    profile_form = ProfileUpdateForm(instance=request.user.profile)

    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('profiles:detail', username=request.user.username)

    return render(request, 'profiles/edit.html', {
        'user_form': user_form,
        'profile_form': profile_form,
    })


@login_required
@require_POST
def toggle_follow_view(request, username):
    target_user = get_object_or_404(User, username=username)

    if target_user == request.user:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'You cannot follow yourself.'}, status=400)
        messages.error(request, 'You cannot follow yourself.')
        return redirect('profiles:detail', username=username)

    follow, created = Follow.objects.get_or_create(follower=request.user, following=target_user)
    if created:
        is_following = True
        create_notification(
            recipient=target_user,
            actor=request.user,
            notification_type=Notification.TYPE_FOLLOW,
        )
    else:
        follow.delete()
        is_following = False

    followers_count = target_user.followers_set.count()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'is_following': is_following,
            'followers_count': followers_count,
            'username': target_user.username,
        })

    return redirect('profiles:detail', username=username)
