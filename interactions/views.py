from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from notifications.models import Notification
from notifications.utils import create_notification
from posts.models import Post

from .forms import CommentForm
from .models import Comment, Like, SavedPost


@login_required
@require_POST
def toggle_like_view(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    like, created = Like.objects.get_or_create(user=request.user, post=post)
    if created:
        liked = True
        create_notification(
            recipient=post.author,
            actor=request.user,
            notification_type=Notification.TYPE_LIKE,
            post=post,
        )
    else:
        like.delete()
        liked = False

    likes_count = post.likes.count()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'liked': liked,
            'likes_count': likes_count,
            'post_id': post.id,
        })
    return redirect(request.META.get('HTTP_REFERER') or post.get_absolute_url())


@login_required
@require_POST
def toggle_save_view(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    saved_obj, created = SavedPost.objects.get_or_create(user=request.user, post=post)
    if created:
        saved = True
    else:
        saved_obj.delete()
        saved = False

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'saved': saved,
            'post_id': post.id,
        })
    return redirect(request.META.get('HTTP_REFERER') or post.get_absolute_url())


@login_required
def saved_posts_view(request):
    saved_qs = (
        SavedPost.objects.filter(user=request.user)
        .select_related('post', 'post__author', 'post__author__profile')
        .order_by('-created_at')
    )
    post_ids = [s.post_id for s in saved_qs]
    posts = (
        Post.objects.filter(id__in=post_ids)
        .select_related('author', 'author__profile')
        .annotate(likes_count=Count('likes', distinct=True), comments_count=Count('comments', distinct=True))
        .prefetch_related('comments__author', 'comments__author__profile')
    )
    posts_by_id = {p.id: p for p in posts}
    ordered_posts = [posts_by_id[pid] for pid in post_ids if pid in posts_by_id]

    liked_post_ids = set(request.user.likes.values_list('post_id', flat=True))
    saved_post_ids = set(post_ids)

    return render(request, 'interactions/saved.html', {
        'posts': ordered_posts,
        'liked_post_ids': liked_post_ids,
        'saved_post_ids': saved_post_ids,
    })


@login_required
@require_POST
def add_comment_view(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        create_notification(
            recipient=post.author,
            actor=request.user,
            notification_type=Notification.TYPE_COMMENT,
            post=post,
        )
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'ok',
                'comment': {
                    'id': comment.id,
                    'author_username': comment.author.username,
                    'author_display_name': comment.author.profile.display_name,
                    'author_initials': comment.author.profile.initials,
                    'author_url': comment.author.profile.get_absolute_url(),
                    'author_avatar': comment.author.profile.avatar.url if comment.author.profile.avatar else '',
                    'content': comment.content,
                    'created_at': 'Just now',
                },
                'comments_count': post.comments.count(),
            })
        messages.success(request, 'Comment added.')
    else:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'errors': form.errors}, status=400)
        messages.error(request, 'Please enter a valid comment.')

    return redirect(request.META.get('HTTP_REFERER') or post.get_absolute_url())


@login_required
def edit_comment_view(request, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, author=request.user)
    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Comment updated.')
            return redirect(comment.post.get_absolute_url())
    else:
        form = CommentForm(instance=comment)

    return render(request, 'interactions/edit_comment.html', {
        'form': form,
        'comment': comment,
    })


@login_required
@require_POST
def delete_comment_view(request, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, author=request.user)
    post = comment.post
    comment.delete()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'ok',
            'comments_count': post.comments.count(),
            'comment_id': comment_id,
        })
    messages.info(request, 'Comment deleted.')
    return redirect(request.META.get('HTTP_REFERER') or post.get_absolute_url())
