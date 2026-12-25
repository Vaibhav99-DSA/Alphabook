from django.urls import path
from . import views

app_name = 'posts'

urlpatterns = [
    path('feed/', views.feed_view, name='feed'),
    path('explore/', views.explore_view, name='explore'),
    path('search/', views.search_view, name='search'),
    path('create/', views.create_post_view, name='create'),
    path('<int:pk>/', views.post_detail_view, name='detail'),
    path('<int:pk>/edit/', views.edit_post_view, name='edit'),
    path('<int:pk>/delete/', views.delete_post_view, name='delete'),
]
