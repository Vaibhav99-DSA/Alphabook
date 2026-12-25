from django.contrib import admin

from .models import Story, StoryView


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'author', 'caption', 'is_demo', 'created_at', 'expires_at')
    list_filter = ('is_demo', 'created_at', 'expires_at')
    search_fields = ('author__username', 'caption', 'demo_key')
    raw_id_fields = ('author',)


@admin.register(StoryView)
class StoryViewAdmin(admin.ModelAdmin):
    list_display = ('id', 'story', 'viewer', 'viewed_at')
    list_filter = ('viewed_at',)
    search_fields = ('viewer__username', 'story__author__username')
    raw_id_fields = ('story', 'viewer')
