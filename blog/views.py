from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView
from datetime import date

from .forms import ManagedUserCreationForm, ManagedUserEditForm, PostForm
from .models import BodyImage, Post, Vote


class PostListView(ListView):
    model = Post
    context_object_name = "posts"
    paginate_by = 6
    template_name = "blog/post_list.html"

    def get_queryset(self):
        queryset = Post.published.all().select_related("owner")
        content = self.request.GET.get("content", "").strip()
        creator = self.request.GET.get("creator", "").strip()
        published_date = self.request.GET.get("date", "").strip()

        if content:
            queryset = queryset.filter(
                Q(title__icontains=content)
                | Q(excerpt__icontains=content)
                | Q(body__icontains=content)
            )

        if creator:
            queryset = queryset.filter(
                Q(author__icontains=creator)
                | Q(owner__username__icontains=creator)
                | Q(owner__first_name__icontains=creator)
                | Q(owner__last_name__icontains=creator)
            )

        if published_date:
            try:
                queryset = queryset.filter(published_at__date=date.fromisoformat(published_date))
            except ValueError:
                queryset = queryset.none()

        return queryset.annotate(vote_total=Coalesce(Sum("votes__value"), 0)).order_by(
            "-vote_total",
            "-published_at",
            "-created_at",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_vote_map = {}
        if self.request.user.is_authenticated:
            post_ids = [post.pk for post in context["posts"]]
            user_vote_map = dict(
                Vote.objects.filter(
                    post_id__in=post_ids,
                    user=self.request.user,
                ).values_list("post_id", "value")
            )

            for post in context["posts"]:
                post.user_vote = user_vote_map.get(post.pk)

        filters = {
            "content": self.request.GET.get("content", "").strip(),
            "creator": self.request.GET.get("creator", "").strip(),
            "date": self.request.GET.get("date", "").strip(),
        }
        context["filters"] = filters
        context["has_filters"] = any(filters.values())
        context["querystring"] = self.request.GET.copy()
        context["querystring"].pop("page", None)
        context["querystring"] = context["querystring"].urlencode()
        return context


class PostDetailView(DetailView):
    model = Post
    context_object_name = "post"
    template_name = "blog/post_detail.html"

    def get_queryset(self):
        return Post.published.all().annotate(vote_total=Coalesce(Sum("votes__value"), 0))


@login_required
@require_POST
def vote_post(request, pk, direction):
    post = get_object_or_404(Post.published.all(), pk=pk)
    if direction not in {"up", "down"}:
        raise Http404("Unknown vote direction")

    value = Vote.Value.UP if direction == "up" else Vote.Value.DOWN

    Vote.objects.update_or_create(
        post=post,
        user=request.user,
        defaults={"value": value},
    )

    return redirect("blog:post_list")


@login_required
@require_POST
def undo_vote(request, pk):
    post = get_object_or_404(Post.published.all(), pk=pk)
    Vote.objects.filter(post=post, user=request.user).delete()
    return redirect("blog:post_list")


def can_manage_post(user, post):
    return user.is_superuser or user.is_staff or post.owner_id == user.id


def manageable_posts_for(user):
    queryset = Post.objects.all().select_related("owner")
    if user.is_superuser or user.is_staff:
        return queryset
    return queryset.filter(owner=user)


@login_required
def management_home(request):
    posts = manageable_posts_for(request.user)[:6]
    users = get_user_model().objects.order_by("username")[:6] if request.user.is_superuser else []
    return render(
        request,
        "blog/manage/dashboard.html",
        {"posts": posts, "managed_users": users},
    )


@login_required
def manage_posts(request):
    return render(
        request,
        "blog/manage/post_manage_list.html",
        {"posts": manageable_posts_for(request.user)},
    )


@login_required
def post_create(request):
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            post = form.save(commit=False)
            if not (request.user.is_staff or request.user.is_superuser):
                post.owner = request.user
            elif not post.owner_id:
                post.owner = request.user
            post.author = post.owner.get_full_name() or post.owner.username
            post.save()
            return redirect("blog:manage_posts")
    else:
        form = PostForm(user=request.user)

    return render(request, "blog/manage/post_form.html", {"form": form, "post": None})


@login_required
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if not can_manage_post(request.user, post):
        raise Http404("Post not found")

    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post, user=request.user)
        if form.is_valid():
            edited_post = form.save(commit=False)
            if not edited_post.owner_id:
                edited_post.owner = request.user
            edited_post.author = (
                edited_post.owner.get_full_name() or edited_post.owner.username
            )
            edited_post.save()
            return redirect("blog:manage_posts")
    else:
        form = PostForm(instance=post, user=request.user)

    return render(request, "blog/manage/post_form.html", {"form": form, "post": post})


@login_required
@require_POST
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if not can_manage_post(request.user, post):
        raise Http404("Post not found")

    post.delete()
    return redirect("blog:manage_posts")


def superuser_required(user):
    return user.is_authenticated and user.is_superuser


@login_required
def manage_users(request):
    if not request.user.is_superuser:
        raise Http404("Page not found")

    users = get_user_model().objects.order_by("username")
    return render(request, "blog/manage/user_manage_list.html", {"managed_users": users})


@login_required
def user_create(request):
    if not request.user.is_superuser:
        raise Http404("Page not found")

    if request.method == "POST":
        form = ManagedUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("blog:manage_users")
    else:
        form = ManagedUserCreationForm()

    return render(request, "blog/manage/user_form.html", {"form": form, "managed_user": None})


@login_required
def user_edit(request, pk):
    if not request.user.is_superuser:
        raise Http404("Page not found")

    managed_user = get_object_or_404(get_user_model(), pk=pk)
    if request.method == "POST":
        form = ManagedUserEditForm(request.POST, instance=managed_user)
        if form.is_valid():
            form.save()
            return redirect("blog:manage_users")
    else:
        form = ManagedUserEditForm(instance=managed_user)

    return render(
        request,
        "blog/manage/user_form.html",
        {"form": form, "managed_user": managed_user},
    )


@login_required
@require_POST
def user_delete(request, pk):
    if not request.user.is_superuser:
        raise Http404("Page not found")

    managed_user = get_object_or_404(get_user_model(), pk=pk)
    if managed_user.pk != request.user.pk:
        managed_user.delete()
    return redirect("blog:manage_users")


@login_required
@require_POST
def body_image_upload(request):
    image_file = request.FILES.get("image")
    alt_text = request.POST.get("alt_text", "").strip()
    if not image_file:
        return JsonResponse({"error": "Choose an image first."}, status=400)

    body_image = BodyImage(
        image=image_file,
        alt_text=alt_text,
        uploaded_by=request.user,
    )
    try:
        body_image.full_clean()
    except ValidationError as exc:
        return JsonResponse({"error": exc.messages[0]}, status=400)

    body_image.save()
    return JsonResponse(
        {
            "url": body_image.image.url,
            "alt_text": body_image.alt_text,
        }
    )
