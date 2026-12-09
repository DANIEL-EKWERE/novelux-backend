"""Sending the promotion team's push notifications.

A push goes out straight away (in the background, so the dashboard doesn't
wait on thousands of devices) or, if it has a later send time, when the
scheduled-jobs runner next calls send_due().
"""
import logging
import threading

from django.conf import settings
from django.db import connection
from django.utils import timezone

from .models import PromoPush

logger = logging.getLogger(__name__)
CHUNK = 500     # FCM's limit per multicast


def _url(f):
    try:
        url = f.url if f else ''
    except Exception:
        return ''
    return f"{settings.SITE_URL.rstrip('/')}{url}" if url.startswith('/') else url


def payload(push):
    """What a tap opens in the app (see the app's NotificationRouter)."""
    if push.link_type == 'web':
        return {'screen': 'web', 'url': push.link_url, 'promo_push': push.pk}
    return {'screen': 'story', 'slug': push.story.slug if push.story_id else '', 'promo_push': push.pk}


def tokens_for(push):
    from apps.users.models import FCMDevice
    qs = FCMDevice.objects.filter(is_active=True)
    if push.audience == PromoPush.AUD_ANDROID:
        qs = qs.filter(platform__iexact='android')
    elif push.audience == PromoPush.AUD_IOS:
        qs = qs.filter(platform__iexact='ios')
    elif push.audience == PromoPush.AUD_SAVED:
        from apps.stories.models import Bookmark
        qs = qs.filter(user_id__in=Bookmark.objects.filter(story_id=push.story_id).values('user_id'))
    return list(qs.values_list('token', flat=True).distinct())


def send(push_id):
    """Send one push. Claimed with a conditional UPDATE so it never goes twice."""
    from apps.notifications.fcm import send_to_tokens
    if not PromoPush.objects.filter(pk=push_id, status=PromoPush.ST_SCHEDULED).update(status=PromoPush.ST_SENDING):
        return
    push = PromoPush.objects.select_related('story').get(pk=push_id)
    from apps.stories.models import hidden_from_public
    if push.link_type != 'web' and hidden_from_public(push.story):
        # The app hides this book now (explicit while the switch is off, taken down…): don't send
        logger.warning('Promotion push %s not sent: its book is hidden in the app', push_id)
        PromoPush.objects.filter(pk=push_id).update(status=PromoPush.ST_FAILED, sent_at=timezone.now())
        return
    image = _url(push.image) or (_url(push.story.cover_image) if push.story_id else '')
    data, ok, bad = payload(push), 0, 0
    try:
        tokens = tokens_for(push)
        for i in range(0, len(tokens), CHUNK):
            r = send_to_tokens(tokens[i:i + CHUNK], push.title, push.body, data, image)
            ok += r.get('success', 0)
            bad += r.get('failed', 0)
        PromoPush.objects.filter(pk=push_id).update(
            status=PromoPush.ST_SENT, recipients=len(tokens), delivered=ok, failed=bad, sent_at=timezone.now())
    except Exception:
        logger.exception('Promotion push %s failed', push_id)
        PromoPush.objects.filter(pk=push_id).update(status=PromoPush.ST_FAILED, delivered=ok, failed=bad,
                                                    sent_at=timezone.now())


def send_in_background(push_id):
    if getattr(settings, 'CELERY_TASK_ALWAYS_EAGER', False):     # tests: send inline
        send(push_id)
        return

    def run():
        try:
            send(push_id)
        finally:
            connection.close()
    threading.Thread(target=run, daemon=True).start()


def send_due():
    """Scheduled pushes whose time has come (called by the scheduled-jobs runner)."""
    due = list(PromoPush.objects.filter(status=PromoPush.ST_SCHEDULED, send_at__lte=timezone.now())
               .values_list('pk', flat=True)[:10])
    for pk in due:
        send(pk)
    return f'{len(due)} promotion push(es) sent'
