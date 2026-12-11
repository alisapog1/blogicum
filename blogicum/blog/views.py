from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.core.paginator import Paginator

from core.constants import POSTS_BY_PAGE
from .forms import ProfileEditForm, RegistrationForm, PostForm, CommentForm
from .models import Category, Post, Comment

User = get_user_model()


def filtered_select_posts(posts):
    """фильтрует и оптимизирует queryset публикаций."""
    return posts.select_related(
        'author', 'category', 'location'
    ).filter(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def index(request):
    """главная страница с пагинацией."""
    post_list = filtered_select_posts(Post.objects)
    paginator = Paginator(post_list, POSTS_BY_PAGE)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def post_detail(request, post_id):
    """страница отдельной публикации с комментариями."""
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        post = get_object_or_404(
            filtered_select_posts(Post.objects),
            id=post_id
        )
    comments = post.comments.select_related('author')
    form = CommentForm()
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'form': form,
    })


def category_posts(request, category_slug):
    """страница категории с пагинацией."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    post_list = filtered_select_posts(category.posts)
    paginator = Paginator(post_list, POSTS_BY_PAGE)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'blog/category.html', {
        'page_obj': page_obj,
        'category': category
    })


def registration(request):
    """регистрация нового пользователя."""
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('blog:profile', username=user.username)
    else:
        form = RegistrationForm()
    return render(request, 'registration/registration_form.html', {'form': form})


def profile(request, username):
    """профиль пользователя с его публикациями."""
    user = get_object_or_404(User, username=username)
    if request.user == user:
        post_list = Post.objects.filter(author=user).select_related(
            'author', 'category', 'location'
        )
    else:
        post_list = filtered_select_posts(Post.objects).filter(author=user)
    
    paginator = Paginator(post_list, POSTS_BY_PAGE)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'blog/profile.html', {
        'profile': user,
        'page_obj': page_obj,
    })


@login_required
def edit_profile(request):
    """редактирование профиля текущего пользователя."""
    user = request.user
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            return redirect('blog:profile', username=user.username)
    else:
        form = ProfileEditForm(instance=user)
    return render(request, 'blog/user.html', {'form': form, 'user': user})


@login_required
def create_post(request):
    """создание новой публикации."""
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('blog:profile', username=request.user.username)
    else:
        form = PostForm()
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    """редактирование публикации (только автор)."""
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.id)
        
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            return redirect('blog:post_detail', post_id=post.id)
    else:
        form = PostForm(instance=post)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def add_comment(request, post_id):
    """добавление комментария к публикации."""
    post = get_object_or_404(Post, id=post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    """редактирование комментария (только автор)."""
    comment = get_object_or_404(Comment, id=comment_id, post_id=post_id)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
        
    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    
    post = comment.post
    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment,
        'post': post,
    })


@login_required
def delete_post(request, post_id):
    """удаление публикации (только автор)."""
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
        
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': None, 'post': post})


@login_required
def delete_comment(request, post_id, comment_id):
    """удаление комментария (только автор)."""
    comment = get_object_or_404(Comment, id=comment_id, post_id=post_id)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
        
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
