from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list_view(request):
    notifications = (
        request.user.notifications
        .select_related('actor', 'actor__profile', 'post')
        .all()[:100]
    )
    return render(request, 'notifications/list.html', {
        'notifications': notifications,
    })


@login_required
@require_POST
def mark_read_view(request, pk):
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.is_read = True
    notification.save(update_fields=['is_read'])
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        unread_count = request.user.notifications.filter(is_read=False).count()
        return JsonResponse({'status': 'ok', 'unread_count': unread_count})
    return redirect('notifications:list')


@login_required
@require_POST
def mark_all_read_view(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok', 'unread_count': 0})
    return redirect('notifications:list')
