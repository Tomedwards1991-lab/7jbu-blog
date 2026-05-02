from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.core.validators import FileExtensionValidator
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import slugify


class PublishedPostManager(models.Manager):
    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(status=Post.Status.PUBLISHED, published_at__lte=timezone.now())
        )


class Post(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    excerpt = models.TextField(max_length=320, blank=True)
    body = models.TextField(
        help_text="Use the editor toolbar to add paragraphs, bold text, and underlines."
    )
    sources = models.TextField(
        blank=True,
        help_text="Add one source per line. Include a title, link, book, or person.",
    )
    source_justification = models.TextField(
        blank=True,
        help_text="Explain why these sources were useful and trustworthy.",
    )
    featured_image = models.FileField(
        upload_to="post_images/",
        blank=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=["jpg", "jpeg", "png", "gif", "webp", "svg"]
            )
        ],
        help_text="Upload a JPG, PNG, GIF, WebP, or SVG image for this post.",
    )
    featured_image_alt = models.CharField(max_length=180, blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="posts",
    )
    author = models.CharField(max_length=120, default="Editorial Team")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    published_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()
    published = PublishedPostManager()

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog:post_detail", kwargs={"slug": self.slug})

    @property
    def summary(self):
        text = self.excerpt or strip_tags(self.body)
        text = " ".join(text.split())
        limit = 64

        if len(text) <= limit:
            return text

        shortened = text[: limit - 3].rsplit(" ", 1)[0] or text[: limit - 3]
        return f"{shortened}..."

    @property
    def is_summary_truncated(self):
        text = self.excerpt or strip_tags(self.body)
        return len(" ".join(text.split())) > 64


class Vote(models.Model):
    class Value(models.IntegerChoices):
        DOWN = -1, "Down"
        UP = 1, "Up"

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="votes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    value = models.SmallIntegerField(choices=Value.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["post", "user"], name="one_vote_per_post_user")
        ]

    def __str__(self):
        username = get_user_model().USERNAME_FIELD
        user_label = getattr(self.user, username, self.user_id)
        return f"{user_label} voted {self.get_value_display()} on {self.post}"


class BodyImage(models.Model):
    image = models.FileField(
        upload_to="body_images/",
        validators=[
            FileExtensionValidator(
                allowed_extensions=["jpg", "jpeg", "png", "gif", "webp", "svg"]
            )
        ],
    )
    alt_text = models.CharField(max_length=180, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="body_images",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.alt_text or self.image.name
