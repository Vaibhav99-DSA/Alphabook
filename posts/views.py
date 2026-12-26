
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from interactions.models import Comment
from profiles.models import Follow
from stories.models import Story
from stories.utils import get_story_tray_data

from .forms import PostForm
from .models import Post

User = get_user_model()

DEMO_USERNAMES = (
    'travel.explorer',
    'food.stories',
    'creative.studio',
    'tech.insider',
    'nature.diaries',
    'campus.connect',
)


def _get_public_demo_context():
    """Build read-only preview context restricted to approved demo accounts."""

    demo_users = list(
        User.objects.filter(
            username__in=DEMO_USERNAMES,
            profile__bio__startswith='[Demo Community]',
        )
        .select_related('profile')
        .annotate(
            followers_count=Count('followers_set', distinct=True),
            posts_count=Count('posts', distinct=True),
        )
        .order_by('username')
    )

    demo_user_ids = [user.id for user in demo_users]

    demo_comments_qs = (
        Comment.objects.filter(
            author__username__in=DEMO_USERNAMES,
            author__profile__bio__startswith='[Demo Community]',
        )
        .select_related('author', 'author__profile')
        .order_by('created_at')
    )

    demo_posts = list(
        Post.objects.filter(author_id__in=demo_user_ids)
        .select_related('author', 'author__profile')
        .annotate(
            likes_count=Count('likes', distinct=True),
            comments_count=Count(
                'comments',
                filter=Q(
                    comments__author__username__in=DEMO_USERNAMES,
                    comments__author__profile__bio__startswith='[Demo Community]',
                ),
                distinct=True,
            ),
        )
        .prefetch_related(
            Prefetch(
                'comments',
                queryset=demo_comments_qs,
                to_attr='public_demo_comments',
            )
        )
        .order_by('-created_at')[:12]
    )

    active_stories = list(
        Story.objects.filter(
            author_id__in=demo_user_ids,
            expires_at__gt=timezone.now(),
        )
        .select_related('author', 'author__profile')
        .order_by('author_id', 'created_at')
    )

    grouped = defaultdict(list)
    authors = {}

    for story in active_stories:
        grouped[story.author_id].append(story)
        authors[story.author_id] = story.author

    demo_story_groups = [
        {
            'author': authors[author_id],
            'stories': stories,
            'has_unseen': True,
            'first_story_id': stories[0].id,
            'next_story_id': stories[0].id,
        }
        for author_id, stories in sorted(
            grouped.items(),
            key=lambda item: authors[item[0]].username,
        )
    ]

    return {
        'demo_users': demo_users,
        'demo_posts': demo_posts,
        'demo_story_groups': demo_story_groups,
    }


def home_view(request):
    if request.user.is_authenticated:
        return redirect('posts:feed')

    return render(
        request,
        'home.html',
        _get_public_demo_context(),
    )


@login_required
def feed_view(request):
    following_ids = list(
        Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)
    )

    author_ids = following_ids + [request.user.id]

    posts_qs = (
        Post.objects.filter(author_id__in=author_ids)
        .select_related('author', 'author__profile')
        .annotate(
            likes_count=Count('likes', distinct=True),
            comments_count=Count('comments', distinct=True),
        )
        .prefetch_related(
            'comments__author',
            'comments__author__profile',
        )
        .order_by('-created_at')
    )

    paginator = Paginator(posts_qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    liked_post_ids = set(
        request.user.likes.values_list('post_id', flat=True)
    )

    saved_post_ids = set(
        request.user.saved_posts.values_list('post_id', flat=True)
    )

    form = PostForm()
    own_story_group, other_story_groups = get_story_tray_data(request.user)

    return render(request, 'posts/feed.html', {
        'page_obj': page_obj,
        'posts': page_obj.object_list,
        'form': form,
        'liked_post_ids': liked_post_ids,
        'saved_post_ids': saved_post_ids,
        'own_story_group': own_story_group,
        'other_story_groups': other_story_groups,
    })


@login_required
def explore_view(request):
    posts_qs = (
        Post.objects.all()
        .select_related('author', 'author__profile')
        .annotate(
            likes_count=Count('likes', distinct=True),
            comments_count=Count('comments', distinct=True),
        )
        .prefetch_related(
            'comments__author',
            'comments__author__profile',
        )
        .order_by('-created_at')
    )

    paginator = Paginator(posts_qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    liked_post_ids = set(
        request.user.likes.values_list('post_id', flat=True)
    )

    saved_post_ids = set(
        request.user.saved_posts.values_list('post_id', flat=True)
    )

    return render(request, 'posts/explore.html', {
        'page_obj': page_obj,
        'posts': page_obj.object_list,
        'liked_post_ids': liked_post_ids,
        'saved_post_ids': saved_post_ids,
    })


@login_required
def search_view(request):
    query = request.GET.get('q', '').strip()
    matching_users = []
    matching_posts = []
    is_hashtag = False

    if query:
        if query.startswith('#'):
            is_hashtag = True
            tag = query[1:].lower().strip()

            if tag:
                matching_posts = (
                    Post.objects.filter(hashtags__icontains=tag)
                    .select_related('author', 'author__profile')
                    .annotate(
                        likes_count=Count('likes', distinct=True),
                        comments_count=Count('comments', distinct=True),
                    )
                    .prefetch_related(
                        'comments__author',
                        'comments__author__profile',
                    )
                )
        else:
            matching_users = (
                User.objects.filter(
                    Q(username__icontains=query)
                    | Q(first_name__icontains=query)
                    | Q(last_name__icontains=query)
                )
                .select_related('profile')
                .distinct()[:20]
            )

            matching_posts = (
                Post.objects.filter(
                    Q(caption__icontains=query)
                    | Q(hashtags__icontains=query.lower())
                )
                .select_related('author', 'author__profile')
                .annotate(
                    likes_count=Count('likes', distinct=True),
                    comments_count=Count('comments', distinct=True),
                )
                .prefetch_related(
                    'comments__author',
                    'comments__author__profile',
                )
                .distinct()[:30]
            )

    liked_post_ids = set(
        request.user.likes.values_list('post_id', flat=True)
    )

    saved_post_ids = set(
        request.user.saved_posts.values_list('post_id', flat=True)
    )

    following_ids = set(
        Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)
    )

    return render(request, 'posts/search.html', {
        'query': query,
        'is_hashtag': is_hashtag,
        'matching_users': matching_users,
        'matching_posts': matching_posts,
        'liked_post_ids': liked_post_ids,
        'saved_post_ids': saved_post_ids,
        'following_ids': following_ids,
    })


@login_required
def create_post_view(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)

        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()

            messages.success(request, 'Your post has been published!')
            return redirect('posts:feed')
    else:
        form = PostForm()

    return render(request, 'posts/create.html', {'form': form})


@login_required
def post_detail_view(request, pk):
    post = get_object_or_404(
        Post.objects.select_related(
            'author',
            'author__profile',
        )
        .annotate(
            likes_count=Count('likes', distinct=True),
            comments_count=Count('comments', distinct=True),
        )
        .prefetch_related(
            'comments__author',
            'comments__author__profile',
        ),
        pk=pk,
    )

    liked_post_ids = set(
        request.user.likes.filter(post=post).values_list('post_id', flat=True)
    )

    saved_post_ids = set(
        request.user.saved_posts.filter(post=post).values_list('post_id', flat=True)
    )

    return render(request, 'posts/detail.html', {
        'post': post,
        'liked_post_ids': liked_post_ids,
        'saved_post_ids': saved_post_ids,
    })


@login_required
def edit_post_view(request, pk):
    post = get_object_or_404(
        Post,
        pk=pk,
        author=request.user,
    )

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)

        if form.is_valid():
            form.save()
            messages.success(request, 'Your post has been updated.')
            return redirect('posts:detail', pk=post.pk)
    else:
        form = PostForm(instance=post)

    return render(request, 'posts/edit.html', {
        'form': form,
        'post': post,
    })


@login_required
@require_POST
def delete_post_view(request, pk):
    post = get_object_or_404(
        Post,
        pk=pk,
        author=request.user,
    )

    post.delete()
    messages.info(request, 'Post deleted.')

    return redirect('posts:feed')


def custom_404_view(request, exception):
    return render(request, '404.html', status=404)


def custom_500_view(request):
    return render(request, '500.html', status=500)
