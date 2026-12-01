"""IndexNow — tells Bing, Yandex, Seznam, Naver and the other IndexNow search
engines (and, through Bing, DuckDuckGo, Yahoo and Ecosia) which public pages
are new or changed, so they're crawled within hours instead of weeks.

Set INDEXNOW_KEY (any 8–128 letters, digits or dashes) in the environment.
The key is served at /<key>.txt to prove the site is ours, and submit_changed()
runs from the scheduled-jobs runner: books and articles changed since the last
run (a new chapter counts as a change to its book, and chapters are sent
themselves) go in one request.
Google and Brave don't use IndexNow; they read the sitemap.
"""
import logging
from datetime import timedelta
from urllib.parse import urlparse

import requests
from django.conf import settings
from django.http import Http404, HttpResponse
from django.urls import reverse
from django.utils import timezone

logger = logging.getLogger(__name__)
ENDPOINT = 'https://api.indexnow.org/indexnow'
MARK = 'indexnow:submitted_until'     # ScheduledJobRun row remembering how far we've submitted
MAX_URLS = 10_000                      # IndexNow's limit per request


def key():
    return (getattr(settings, 'INDEXNOW_KEY', '') or '').strip()


def key_file(request, key_name):
    """GET /<key>.txt — the file IndexNow fetches to check the key."""
    if not key() or key_name != key():
        raise Http404
    return HttpResponse(key(), content_type='text/plain')


def changed_urls(since):
    from apps.blog.models import BlogPost
    from apps.chapters.models import Chapter
    from apps.stories.models import Story
    from apps.stories.views import exclude_explicit
    base = settings.CANONICAL_BASE.rstrip('/')
    new_chapters = Chapter.objects.filter(is_published=True, updated_at__gt=since).values('story_id')
    stories = exclude_explicit(Story.objects.filter(status__in=['published', 'ongoing', 'completed']))
    stories = stories.filter(updated_at__gt=since) | stories.filter(pk__in=new_chapters)
    urls = [base + reverse('novelux:story_preview', kwargs={'slug': s})
            for s in stories.values_list('slug', flat=True).distinct()[:MAX_URLS]]
    # New or edited chapters (free ones in full, locked ones as a teaser)
    public = exclude_explicit(Story.objects.filter(status__in=['published', 'ongoing', 'completed']))
    for slug, n in (Chapter.objects.filter(story__in=public, is_published=True, updated_at__gt=since)
                    .exclude(content__isnull=True).exclude(content='')
                    .order_by().values_list('story__slug', 'chapter_number')[:MAX_URLS]):
        urls.append(base + reverse('novelux:book_chapter', kwargs={'slug': slug, 'number': n}))
    posts = BlogPost.objects.filter(status=BlogPost.STATUS_PUBLISHED, audience=BlogPost.AUDIENCE_PUBLIC,
                                    updated_at__gt=since)
    urls += [base + reverse('novelux:article_detail', kwargs={'slug': s}) for s in posts.values_list('slug', flat=True)]
    if urls:    # the lists that show them changed too
        urls += [base + reverse('novelux:index'), base + reverse('novelux:explore')]
        if posts.exists():
            urls.append(base + reverse('novelux:articles'))
    return list(dict.fromkeys(urls))[:MAX_URLS]


def submit(urls):
    """Send URLs to IndexNow. Returns the HTTP status (200/202 = accepted)."""
    base = settings.CANONICAL_BASE.rstrip('/')
    r = requests.post(ENDPOINT, timeout=20, json={
        'host': urlparse(base).netloc, 'key': key(), 'keyLocation': f'{base}/{key()}.txt', 'urlList': urls})
    if r.status_code not in (200, 202):
        raise RuntimeError(f'IndexNow said {r.status_code}: {r.text[:200]}')
    return r.status_code


def submit_changed():
    """Scheduled job: submit what changed since the last successful run."""
    from apps.analytics.models import ScheduledJobRun
    if not key():
        return 'skipped (INDEXNOW_KEY not set)'
    now = timezone.now()
    mark, _ = ScheduledJobRun.objects.get_or_create(name=MARK)
    since = mark.last_finished or now - timedelta(days=1)    # first run: the last day
    urls = changed_urls(since)
    if urls:
        submit(urls)
    mark.last_finished = now
    mark.save(update_fields=['last_finished'])
    return f'{len(urls)} URL(s) submitted'
