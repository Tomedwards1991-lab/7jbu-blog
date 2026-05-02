from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import datetime, timezone as datetime_timezone

from .models import BodyImage, Post, Vote


class BlogPublicViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="reader",
            password="test-password",
        )

    def test_list_only_shows_published_posts(self):
        Post.objects.create(
            title="Public post",
            body="Visible body",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        Post.objects.create(
            title="Draft post",
            body="Private body",
            status=Post.Status.DRAFT,
            published_at=timezone.now(),
        )

        response = self.client.get(reverse("blog:post_list"))

        self.assertContains(response, "Public post")
        self.assertNotContains(response, "Draft post")

    def test_published_post_detail_is_available(self):
        post = Post.objects.create(
            title="Published detail",
            body="<p>A <strong>full</strong> article body.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.get(post.get_absolute_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Published detail")
        self.assertContains(response, "<strong>full</strong>", html=True)

    def test_post_detail_shows_sources_and_justification(self):
        post = Post.objects.create(
            title="Sourced post",
            body="<p>Useful facts.</p>",
            sources="BBC Bitesize - https://www.bbc.co.uk/bitesize\nClass notes",
            source_justification="I used these because they are clear and match our lesson.",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.get(post.get_absolute_url())

        self.assertContains(response, "Sources")
        self.assertContains(response, "BBC Bitesize")
        self.assertContains(response, "Why these sources?")
        self.assertContains(response, "match our lesson")

    def test_post_image_appears_on_public_pages(self):
        post = Post.objects.create(
            title="Image post",
            body="<p>Image body.</p>",
            featured_image="post_images/example.jpg",
            featured_image_alt="A desk with a notebook",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        list_response = self.client.get(reverse("blog:post_list"))
        detail_response = self.client.get(post.get_absolute_url())

        self.assertContains(list_response, "/media/post_images/example.jpg")
        self.assertContains(detail_response, 'alt="A desk with a notebook"')

    def test_inline_body_image_renders_in_post_detail(self):
        post = Post.objects.create(
            title="Inline image post",
            body=(
                '<p>Look here.</p><figure class="inline-post-image">'
                '<img src="/media/body_images/example.svg" alt="A calm classroom">'
                "<figcaption>A calm classroom</figcaption></figure>"
            ),
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.get(post.get_absolute_url())

        self.assertContains(response, "/media/body_images/example.svg")
        self.assertContains(response, 'alt="A calm classroom"')

    def test_homepage_uses_7jbu_brand(self):
        response = self.client.get(reverse("blog:post_list"))

        self.assertContains(response, "7JBU Blogs")
        self.assertNotContains(response, "Field Notes")

    def test_summary_uses_ellipsis_and_read_more(self):
        Post.objects.create(
            title="Long post",
            excerpt=" ".join(["This is a helpful classroom sentence"] * 8),
            body="<p>Body</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.get(reverse("blog:post_list"))

        self.assertContains(response, "...")
        self.assertContains(response, "Read more")

    def test_logged_in_user_can_vote_and_posts_sort_by_score(self):
        popular = Post.objects.create(
            title="Popular post",
            body="<p>Popular body.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        quiet = Post.objects.create(
            title="Quiet post",
            body="<p>Quiet body.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        Vote.objects.create(post=popular, user=self.user, value=Vote.Value.UP)

        response = self.client.get(reverse("blog:post_list"))

        posts = list(response.context["posts"])
        self.assertEqual(posts[0], popular)
        self.assertEqual(posts[0].vote_total, 1)
        self.assertIn(quiet, posts)

    def test_vote_requires_login(self):
        post = Post.objects.create(
            title="Vote target",
            body="<p>Vote body.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.post(reverse("blog:vote_post", args=[post.pk, "up"]))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_voted_post_shows_undo_button_instead_of_vote_buttons(self):
        post = Post.objects.create(
            title="Already voted",
            body="<p>Body.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        Vote.objects.create(post=post, user=self.user, value=Vote.Value.UP)
        self.client.force_login(self.user)

        response = self.client.get(reverse("blog:post_list"))

        self.assertContains(response, "Undo vote")
        self.assertContains(response, "You voted up")
        self.assertNotContains(response, "Vote down")

    def test_user_can_undo_vote(self):
        post = Post.objects.create(
            title="Undo target",
            body="<p>Body.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        Vote.objects.create(post=post, user=self.user, value=Vote.Value.DOWN)
        self.client.force_login(self.user)

        response = self.client.post(reverse("blog:undo_vote", args=[post.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(Vote.objects.filter(post=post, user=self.user).exists())

    def test_homepage_search_filters_by_content(self):
        Post.objects.create(
            title="Calm reading",
            body="<p>Use a bookmark.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        Post.objects.create(
            title="Maths practice",
            body="<p>Number work.</p>",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.get(reverse("blog:post_list"), {"content": "bookmark"})

        self.assertContains(response, "Calm reading")
        self.assertNotContains(response, "Maths practice")

    def test_homepage_search_filters_by_creator(self):
        Post.objects.create(
            title="Teacher post",
            body="<p>Class note.</p>",
            author="Mrs Smith",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        Post.objects.create(
            title="Other post",
            body="<p>Other note.</p>",
            author="Mr Jones",
            status=Post.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        response = self.client.get(reverse("blog:post_list"), {"creator": "Smith"})

        self.assertContains(response, "Teacher post")
        self.assertNotContains(response, "Other post")

    def test_homepage_search_filters_by_date(self):
        Post.objects.create(
            title="May post",
            body="<p>May note.</p>",
            status=Post.Status.PUBLISHED,
            published_at=datetime(2026, 5, 1, 12, tzinfo=datetime_timezone.utc),
        )
        Post.objects.create(
            title="April post",
            body="<p>April note.</p>",
            status=Post.Status.PUBLISHED,
            published_at=datetime(2026, 4, 30, 12, tzinfo=datetime_timezone.utc),
        )

        response = self.client.get(reverse("blog:post_list"), {"date": "2026-05-01"})

        self.assertContains(response, "May post")
        self.assertNotContains(response, "April post")


class BlogManagementViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.teacher = User.objects.create_user(
            username="teacher_user",
            password="test-password",
            is_staff=True,
        )
        self.admin = User.objects.create_superuser(
            username="admin_user",
            password="test-password",
        )
        self.student = User.objects.create_user(
            username="student",
            password="test-password",
        )
        self.other_student = User.objects.create_user(
            username="other_student",
            password="test-password",
        )

    def test_standard_user_cannot_view_user_management(self):
        self.client.force_login(self.student)

        response = self.client.get(reverse("blog:manage_users"))

        self.assertEqual(response.status_code, 404)

    def test_admin_can_view_user_management(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("blog:manage_users"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Users")

    def test_standard_user_only_sees_their_posts(self):
        own_post = Post.objects.create(
            title="My post",
            body="<p>Mine.</p>",
            owner=self.student,
            status=Post.Status.DRAFT,
        )
        other_post = Post.objects.create(
            title="Other post",
            body="<p>Not mine.</p>",
            owner=self.other_student,
            status=Post.Status.DRAFT,
        )
        self.client.force_login(self.student)

        response = self.client.get(reverse("blog:manage_posts"))

        self.assertContains(response, own_post.title)
        self.assertNotContains(response, other_post.title)

    def test_standard_user_cannot_edit_another_users_post(self):
        post = Post.objects.create(
            title="Other post",
            body="<p>Not mine.</p>",
            owner=self.other_student,
            status=Post.Status.DRAFT,
        )
        self.client.force_login(self.student)

        response = self.client.get(reverse("blog:post_edit", args=[post.pk]))

        self.assertEqual(response.status_code, 404)

    def test_admin_can_edit_any_post(self):
        post = Post.objects.create(
            title="Student post",
            body="<p>Student work.</p>",
            owner=self.student,
            status=Post.Status.DRAFT,
        )
        self.client.force_login(self.teacher)

        response = self.client.get(reverse("blog:post_edit", args=[post.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Student post")

    def test_admin_can_change_post_author(self):
        post = Post.objects.create(
            title="Student post",
            body="<p>Student work.</p>",
            owner=self.student,
            author="student",
            status=Post.Status.DRAFT,
        )
        self.client.force_login(self.teacher)

        response = self.client.post(
            reverse("blog:post_edit", args=[post.pk]),
            {
                "title": "Student post",
                "excerpt": "",
                "body": "<p>Student work.</p>",
                "owner": self.other_student.pk,
                "status": Post.Status.DRAFT,
                "published_at": timezone.now().strftime("%Y-%m-%dT%H:%M"),
                "featured_image_alt": "",
            },
        )

        post.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(post.owner, self.other_student)
        self.assertEqual(post.author, self.other_student.username)

    def test_post_editor_saves_sources_and_justification(self):
        post = Post.objects.create(
            title="My post",
            body="<p>Mine.</p>",
            owner=self.student,
            status=Post.Status.DRAFT,
        )
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("blog:post_edit", args=[post.pk]),
            {
                "title": "My post",
                "excerpt": "",
                "body": "<p>Mine.</p>",
                "sources": "Book page 12\nTeacher notes",
                "source_justification": "These helped me check my ideas.",
                "status": Post.Status.DRAFT,
                "published_at": timezone.now().strftime("%Y-%m-%dT%H:%M"),
                "featured_image_alt": "",
            },
        )

        post.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertIn("Book page 12", post.sources)
        self.assertEqual(post.source_justification, "These helped me check my ideas.")

    def test_standard_user_does_not_see_author_field(self):
        post = Post.objects.create(
            title="My post",
            body="<p>Mine.</p>",
            owner=self.student,
            status=Post.Status.DRAFT,
        )
        self.client.force_login(self.student)

        response = self.client.get(reverse("blog:post_edit", args=[post.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="owner"')

    def test_standard_user_cannot_spoof_post_author(self):
        post = Post.objects.create(
            title="My post",
            body="<p>Mine.</p>",
            owner=self.student,
            author="student",
            status=Post.Status.DRAFT,
        )
        self.client.force_login(self.student)

        response = self.client.post(
            reverse("blog:post_edit", args=[post.pk]),
            {
                "title": "My post",
                "excerpt": "",
                "body": "<p>Mine.</p>",
                "owner": self.other_student.pk,
                "status": Post.Status.DRAFT,
                "published_at": timezone.now().strftime("%Y-%m-%dT%H:%M"),
                "featured_image_alt": "",
            },
        )

        post.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(post.owner, self.student)
        self.assertEqual(post.author, self.student.username)

    def test_logged_in_user_can_upload_body_image(self):
        self.client.force_login(self.student)
        image = SimpleUploadedFile(
            "classroom.svg",
            b'<svg xmlns="http://www.w3.org/2000/svg"></svg>',
            content_type="image/svg+xml",
        )

        response = self.client.post(
            reverse("blog:body_image_upload"),
            {"image": image, "alt_text": "A classroom"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(BodyImage.objects.count(), 1)
        self.assertEqual(response.json()["alt_text"], "A classroom")

    def test_body_image_upload_requires_login(self):
        image = SimpleUploadedFile(
            "classroom.svg",
            b'<svg xmlns="http://www.w3.org/2000/svg"></svg>',
            content_type="image/svg+xml",
        )

        response = self.client.post(reverse("blog:body_image_upload"), {"image": image})

        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_logout_returns_to_homepage(self):
        self.client.force_login(self.student)

        response = self.client.post(reverse("logout"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

    def test_user_create_rejects_password_missing_rules(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("blog:user_create"),
            {
                "username": "new_student",
                "first_name": "New",
                "last_name": "Student",
                "email": "new@example.com",
                "password1": "password",
                "password2": "password",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Password must contain")
        self.assertFalse(get_user_model().objects.filter(username="new_student").exists())

    def test_user_create_accepts_password_meeting_rules(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("blog:user_create"),
            {
                "username": "new_student",
                "first_name": "New",
                "last_name": "Student",
                "email": "new@example.com",
                "password1": "Chinchilla1!",
                "password2": "Chinchilla1!",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(get_user_model().objects.filter(username="new_student").exists())

    def test_user_list_labels_admin_and_teacher_roles(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("blog:manage_users"))

        self.assertContains(response, "Admin")
        self.assertContains(response, "Teacher")
        self.assertContains(response, "Pupil")
        self.assertNotContains(response, "Superuser")
        self.assertNotContains(response, "Standard user")

    def test_login_username_is_case_insensitive(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "STUDENT",
                "password": "test-password",
            },
        )

        self.assertEqual(response.status_code, 302)

    def test_user_create_rejects_username_that_only_differs_by_case(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("blog:user_create"),
            {
                "username": "STUDENT",
                "first_name": "Copy",
                "last_name": "Student",
                "email": "copy@example.com",
                "password1": "Chinchilla1!",
                "password2": "Chinchilla1!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")
        self.assertEqual(
            get_user_model().objects.filter(username__iexact="student").count(),
            1,
        )

    def test_user_edit_rejects_username_that_only_differs_by_case(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("blog:user_edit", args=[self.other_student.pk]),
            {
                "username": "STUDENT",
                "first_name": self.other_student.first_name,
                "last_name": self.other_student.last_name,
                "email": self.other_student.email,
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")

    def test_admin_can_create_another_admin(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("blog:user_create"),
            {
                "username": "new_admin",
                "first_name": "New",
                "last_name": "Admin",
                "email": "newadmin@example.com",
                "is_superuser": "on",
                "password1": "Chinchilla1!",
                "password2": "Chinchilla1!",
            },
        )

        new_admin = get_user_model().objects.get(username="new_admin")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(new_admin.is_superuser)
        self.assertTrue(new_admin.is_staff)

    def test_admin_can_promote_user_to_admin(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("blog:user_edit", args=[self.student.pk]),
            {
                "username": self.student.username,
                "first_name": self.student.first_name,
                "last_name": self.student.last_name,
                "email": self.student.email,
                "is_superuser": "on",
                "is_active": "on",
            },
        )

        self.student.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.student.is_superuser)
        self.assertTrue(self.student.is_staff)
