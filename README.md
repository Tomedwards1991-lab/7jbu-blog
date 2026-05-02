# 7JBU Blogs

A small Django blog platform for 7JBU pupils, with published posts, drafts, styled management pages, public list/detail pages, voting, search, sources, inline images, pagination, and sample content.

Posts support formatted body content through the custom document-style editor, including bold text, underlined text, paragraphs, inline images, sources, and source justification. Each post can also include a featured image, which appears on the timeline and article page.

Logged-in users can vote posts up or down. The homepage sorts posts by vote score, so the most useful posts rise to the top.

The site includes custom management pages styled like the main blog:

- `/manage/` for the management dashboard.
- `/manage/posts/` for post management.
- `/manage/users/` for superuser-only user management.

Teachers can edit any post. Pupils can create posts and edit only posts they own. Admins can manage users and promote other admins.

## Quick Start

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py seed_blog
.venv/bin/python manage.py runserver
```

Open http://127.0.0.1:8000/ for the blog and http://127.0.0.1:8000/manage/ to manage posts.

## Deployment

This project is ready for a free deployment path using Render for Django, Supabase for Postgres, and Cloudinary for uploaded images.

Render settings:

- Build command: `./build.sh`
- Start command: `gunicorn blog_platform.wsgi:application --log-file -`
- Environment variables: see `.env.example`

For the custom domain, add `7jbu.edwards.phd` as a Render custom domain, then create a Squarespace DNS CNAME record with host `7jbu` pointing to the Render target.
