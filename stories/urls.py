from django.urls import path

from . import views

app_name = 'stories'

urlpatterns = [
    path('create/', views.create_story_view, name='create'),
    path('<int:pk>/', views.story_viewer_view, name='view'),
    path('<int:pk>/delete/', views.delete_story_view, name='delete'),
    path('<int:pk>/seen/', views.mark_story_viewed_view, name='seen'),
    path('user/<str:username>/', views.user_story_view, name='user'),
]
