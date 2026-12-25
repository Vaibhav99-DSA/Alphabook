from django.urls import path
from . import views

app_name = 'profiles'

urlpatterns = [
    path('edit/', views.profile_edit_view, name='edit'),
    path('<str:username>/', views.profile_detail_view, name='detail'),
    path('<str:username>/follow/', views.toggle_follow_view, name='toggle_follow'),
]
