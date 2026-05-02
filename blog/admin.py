from django.contrib import admin

from .models import BodyImage, Post, Vote


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "status", "published_at", "updated_at")
    list_filter = ("status", "published_at", "created_at")
    search_fields = ("title", "excerpt", "body", "author")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"
    fieldsets = (
        ("Post", {"fields": ("title", "slug", "excerpt", "body")}),
        ("Image", {"fields": ("featured_image", "featured_image_alt")}),
        ("Publishing", {"fields": ("author", "status", "published_at")}),
    )

    class Media:
        css = {"all": ("blog/admin/rich_editor.css",)}
        js = ("blog/admin/rich_editor.js",)


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("post", "user", "value", "updated_at")
    list_filter = ("value", "updated_at")
    search_fields = ("post__title", "user__username")


@admin.register(BodyImage)
class BodyImageAdmin(admin.ModelAdmin):
    list_display = ("image", "alt_text", "uploaded_by", "created_at")
    search_fields = ("image", "alt_text", "uploaded_by__username")
