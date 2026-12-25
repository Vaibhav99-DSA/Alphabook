from django.urls import path
from . import views

app_name = 'interactions'

urlpatterns = [
    path('like/<int:post_id>/', views.toggle_like_view, name='toggle_like'),
    path('save/<int:post_id>/', views.toggle_save_view, name='toggle_save'),
    path('saved/', views.saved_posts_view, name='saved_posts'),
    path('comment/<int:post_id>/add/', views.add_comment_view, name='add_comment'),
    path('comment/<int:comment_id>/edit/', views.edit_comment_view, name='edit_comment'),
    path('comment/<int:comment_id>/delete/', views.delete_comment_view, name='delete_comment'),
]
