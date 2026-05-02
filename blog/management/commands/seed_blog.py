from django.core.management.base import BaseCommand
from django.utils import timezone

from blog.models import Post


class Command(BaseCommand):
    help = "Create a few sample published posts."

    def handle(self, *args, **options):
        posts = [
            {
                "title": "How to Plan Your Week",
                "excerpt": "Use a simple checklist to make school days feel easier.",
                "body": (
                    "<p>A weekly plan helps you see what is coming next.</p>"
                    "<p>Write down homework, clubs, and calm time. Tick each job when it is done.</p>"
                ),
                "featured_image": "post_images/week-planner.svg",
                "featured_image_alt": "A bright weekly planner with tick boxes",
            },
            {
                "title": "A Calm Reading Corner",
                "excerpt": "A quiet space can help reading feel safer and more focused.",
                "body": (
                    "<p>Some people read best when the room is quiet.</p>"
                    "<p>Choose a seat, lower the noise, and use a bookmark to track your place.</p>"
                ),
                "featured_image": "post_images/reading-corner.svg",
                "featured_image_alt": "A cosy reading chair with books and a lamp",
            },
            {
                "title": "Working Together Online",
                "excerpt": "Kind comments and clear votes help everyone share ideas.",
                "body": (
                    "<p>When we use a class blog, we can help each other.</p>"
                    "<p>Vote for useful posts. Use kind words. Ask for help when something is confusing.</p>"
                ),
                "featured_image": "post_images/teamwork-online.svg",
                "featured_image_alt": "Students sharing ideas on connected screens",
            },
            {
                "title": "Try a Brain Break",
                "excerpt": "Short breaks can help your brain get ready to learn again.",
                "body": (
                    "<p>A brain break is a short pause.</p>"
                    "<p>You might stretch, breathe slowly, drink water, or look away from the screen.</p>"
                ),
                "featured_image": "post_images/brain-break.svg",
                "featured_image_alt": "A calm timer, water bottle, and stretch icon",
            },
            {
                "title": "Show Your Best Work",
                "excerpt": "Small steps can help you finish and share your work.",
                "body": (
                    "<p>Start with one clear job. Then check your spelling and title.</p>"
                    "<p>When you are ready, share your work so others can learn from it too.</p>"
                ),
                "featured_image": "post_images/best-work.svg",
                "featured_image_alt": "A finished worksheet with a gold star",
            },
        ]

        created = 0
        for data in posts:
            _, was_created = Post.objects.update_or_create(
                title=data["title"],
                defaults={
                    **data,
                    "author": "7JBU Class",
                    "status": Post.Status.PUBLISHED,
                    "published_at": timezone.now(),
                },
            )
            created += int(was_created)

        self.stdout.write(self.style.SUCCESS(f"Created {created} sample posts."))
