from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.db.models import Count

from .models import Category, Location, Post, Comment

User = get_user_model()

# снимаем стандартную регистрацию User и регистрируем свою
admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'posts_count')
    list_filter = ('is_staff', 'is_active')
    search_fields = ('username', 'email')
    ordering = ('username',)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.annotate(_posts_count=Count('posts'))

    @admin.display(description='Постов у пользователя', ordering='_posts_count')
    def posts_count(self, obj):
        return obj._posts_count


admin.site.register(Category)
admin.site.register(Location)
admin.site.register(Post)
admin.site.register(Comment)
