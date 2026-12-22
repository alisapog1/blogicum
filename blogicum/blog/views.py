from functools import wraps

from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now

from core.constants import POSTS_PER_PAGE
from .forms import ProfileEditForm, RegistrationForm, PostForm, CommentForm
from .models import Category, Post, Comment

User = get_user_model()


def author_required(view_func):
    """декоратор: доступ к объекту только его автору."""
    @wraps(view_func)
    @login_required
    def wrapper(request, post_id, *args, **kwargs):
        post = get_object_or_404(Post, id=post_id)
        if post.author != request.user:
            return redirect('blog:post_detail', post_id=post_id)
        return view_func(request, post_id, *args, **kwargs)
    return wrapper





def comment_author_required(view_func):
    """декоратор: доступ к комментарию только его автору."""
    @wraps(view_func)
    @login_required
    def wrapper(request, post_id, comment_id, *args, **kwargs):
        comment = get_object_or_404(Comment, id=comment_id, post_id=post_id)
        if comment.author != request.user:
            return redirect('blog:post_detail', post_id=post_id)
        return view_func(request, post_id, comment_id, *args, **kwargs)
    return wrapper


def published_queryset(posts=None):
    """queryset опубликованных публикаций (с учётом отсутствующей категории)."""
    if posts is None:
        posts = Post.objects.all()
    return posts.select_related('author', 'category', 'location').annotate(
        comment_count=Count('comments')
    ).filter(
        Q(category__is_published=True) | Q(category__isnull=True),
        is_published=True,
        pub_date__lte=now(),
    ).order_by('-pub_date')


def get_posts(posts=None):
    """общий queryset публикаций с аннотацией числа комментариев."""
    if posts is None:
        posts = Post.objects.all()
    return posts.select_related('author', 'category', 'location').annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')


def paginate(request, queryset):
    """разбивает queryset на страницы по POSTS_PER_PAGE."""
    paginator = Paginator(queryset, POSTS_PER_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request):
    """главная страница с пагинацией."""
    post_list = published_queryset()
    page_obj = paginate(request, post_list)
    return render(request, 'blog/index.html', {'page_obj': page_obj})


def post_detail(request, post_id):
    """страница отдельной публикации с комментариями."""
    post = get_object_or_404(Post, id=post_id)
    is_public = (
        post.is_published
        and (post.category is None or post.category.is_published)
        and post.pub_date <= now()
    )
    if not is_public and post.author != request.user:
        raise Http404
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
    post_list = published_queryset(category.posts)
    page_obj = paginate(request, post_list)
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
        post_list = get_posts(user.posts)
    else:
        post_list = published_queryset(user.posts)
    page_obj = paginate(request, post_list)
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


@author_required
def edit_post(request, post_id):
    """редактирование публикации (только автор)."""
    post = get_object_or_404(Post, id=post_id)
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
    post = get_object_or_404(published_queryset(), id=post_id)
    form = CommentForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    comments = post.comments.select_related('author')
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': comments,
        'form': form,
    })


@comment_author_required
def edit_comment(request, post_id, comment_id):
    """редактирование комментария (только автор)."""
    comment = get_object_or_404(Comment, id=comment_id, post_id=post_id)
    form = CommentForm(request.POST if request.method == 'POST' else None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    post = comment.post
    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment,
        'post': post,
    })


@author_required
def delete_post(request, post_id):
    """удаление публикации (только автор)."""
    post = get_object_or_404(Post, id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/delete_confirm.html', {'post': post})


@comment_author_required
def delete_comment(request, post_id, comment_id):
    """удаление комментария (только автор)."""
    comment = get_object_or_404(Comment, id=comment_id, post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    post = comment.post
    return render(request, 'blog/delete_confirm.html', {
        'comment': comment,
        'post': post,
    })
