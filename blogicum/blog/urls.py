from django.urls import path

from .views import (
    index, post_detail, category_posts,
    registration, profile, edit_profile,
    create_post, edit_post,
    add_comment, edit_comment,
    delete_post, delete_comment,
)

app_name = 'blog'

urlpatterns = [
    # страницы создания и редактирования
    path('posts/create/', create_post, name='create_post'),
    path('posts/<int:post_id>/edit/', edit_post, name='edit_post'),
    path('posts/<int:post_id>/delete/', delete_post, name='delete_post'),
    
    # комментарии
    path('posts/<int:post_id>/comment/', add_comment, name='add_comment'),
    path('posts/<int:post_id>/edit_comment/<int:comment_id>/', edit_comment, name='edit_comment'),
    path('posts/<int:post_id>/delete_comment/<int:comment_id>/', delete_comment, name='delete_comment'),
    
    # просмотр постов и категорий
    path('posts/<int:post_id>/', post_detail, name='post_detail'),
    path('category/<slug:category_slug>/', category_posts, name='category_posts'),
    
    # пользователи
    path('auth/registration/', registration, name='registration'),
    path('profile/edit/', edit_profile, name='edit_profile'),
    path('profile/<str:username>/', profile, name='profile'),
    
    # главная
    path('', index, name='index'),
]
