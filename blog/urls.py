from django.urls import path

from . import views

app_name = "blog"

urlpatterns = [
    path("", views.PostListView.as_view(), name="post_list"),
    path("manage/", views.management_home, name="management_home"),
    path("manage/posts/", views.manage_posts, name="manage_posts"),
    path("manage/posts/new/", views.post_create, name="post_create"),
    path("manage/posts/<int:pk>/edit/", views.post_edit, name="post_edit"),
    path("manage/posts/<int:pk>/delete/", views.post_delete, name="post_delete"),
    path("manage/body-images/upload/", views.body_image_upload, name="body_image_upload"),
    path("manage/users/", views.manage_users, name="manage_users"),
    path("manage/users/new/", views.user_create, name="user_create"),
    path("manage/users/<int:pk>/edit/", views.user_edit, name="user_edit"),
    path("manage/users/<int:pk>/delete/", views.user_delete, name="user_delete"),
    path("posts/<int:pk>/vote/undo/", views.undo_vote, name="undo_vote"),
    path("posts/<int:pk>/vote/<str:direction>/", views.vote_post, name="vote_post"),
    path("posts/<slug:slug>/", views.PostDetailView.as_view(), name="post_detail"),
]
