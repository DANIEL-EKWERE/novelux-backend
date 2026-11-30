"""Promotions shown when the app opens.

Two styles:
  • splash — a full-screen poster with a "Skip" countdown and "View more";
  • popup  — over the home screen: the book cover (or the team's own picture),
             an optional hook line, an optional button and a close button.
Tapping it opens a book, or a web page in the app's in-app browser (for
rewards, special tasks and the like).
Each promotion is shown once per reader, and at most one per app launch.
Admins, chief editors and senior editors create them at /promotions/.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


def _promo_path(instance, filename):
    return f'promos/{timezone.now():%Y/%m}/{filename}'


class InAppPromo(models.Model):
    KIND_SPLASH, KIND_POPUP = 'splash', 'popup'
    KINDS = [(KIND_SPLASH, 'Full screen (on open)'), (KIND_POPUP, 'Pop-up card')]

    kind         = models.CharField(max_length=10, choices=KINDS, default=KIND_POPUP)
    LINK_BOOK, LINK_WEB = 'book', 'web'
    LINKS = [(LINK_BOOK, 'A book'), (LINK_WEB, 'A web page')]

    link_type    = models.CharField(max_length=10, choices=LINKS, default=LINK_BOOK, help_text='What a tap opens.')
    story        = models.ForeignKey('stories.Story', on_delete=models.CASCADE, related_name='in_app_promos',
                                     null=True, blank=True, help_text='The book a tap opens (book links).')
    link_url     = models.URLField(max_length=500, blank=True, help_text='The page a tap opens (web links).')
    name         = models.CharField(max_length=120, blank=True, help_text='For the team only.')
    image        = models.ImageField(upload_to=_promo_path, blank=True,
                                     help_text='Full screen: the poster (tall, about 9:16). '
                                               'Pop-up: shown instead of the book cover (needed for web links).')
    tagline      = models.CharField(max_length=140, blank=True, help_text='Pop-up text, e.g. a hook line.')
    button_text  = models.CharField(max_length=30, default='View more')
    show_button  = models.BooleanField(default=True, help_text='Pop-up: show the button (the whole card is tappable anyway).')
    skip_seconds = models.PositiveSmallIntegerField(default=6, help_text='Full screen: countdown before it closes.')
    starts_at    = models.DateTimeField(default=timezone.now)
    ends_at      = models.DateTimeField(null=True, blank=True)
    is_active    = models.BooleanField(default=True)
    priority     = models.SmallIntegerField(default=0, help_text='Higher shows first.')
    created_by   = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name='+')
    created_at   = models.DateTimeField(auto_now_add=True)
    impressions  = models.PositiveIntegerField(default=0)
    clicks       = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'in_app_promos'
        ordering = ['-priority', '-starts_at']

    def __str__(self):
        return f'{self.get_kind_display()} — {self.story or self.link_url}'

    def is_live(self, now=None):
        now = now or timezone.now()
        return self.is_active and self.starts_at <= now and (self.ends_at is None or self.ends_at > now)


class PromoView(models.Model):
    """A signed-in reader saw a promotion (so it isn't shown to them again)."""
    promo      = models.ForeignKey(InAppPromo, on_delete=models.CASCADE, related_name='views')
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    seen_at    = models.DateTimeField(auto_now_add=True)
    clicked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'in_app_promo_views'
        unique_together = ('promo', 'user')


def _push_path(instance, filename):
    return f'promos/push/{timezone.now():%Y/%m}/{filename}'


class PromoPush(models.Model):
    """A push notification the promotion team sends (now or at a set time).
    A tap opens a book, or a web page in the app's in-app browser."""
    AUD_ALL, AUD_ANDROID, AUD_IOS, AUD_SAVED = 'all', 'android', 'ios', 'saved'
    AUDIENCES = [(AUD_ALL, 'Everyone with the app'), (AUD_ANDROID, 'Android only'), (AUD_IOS, 'iPhone only'),
                 (AUD_SAVED, "Readers who saved the book")]
    ST_SCHEDULED, ST_SENDING, ST_SENT, ST_FAILED = 'scheduled', 'sending', 'sent', 'failed'
    STATUSES = [(ST_SCHEDULED, 'Scheduled'), (ST_SENDING, 'Sending'), (ST_SENT, 'Sent'), (ST_FAILED, 'Failed')]

    title        = models.CharField(max_length=100)
    body         = models.CharField(max_length=240)
    image        = models.ImageField(upload_to=_push_path, blank=True,
                                     help_text='Big picture (optional — the book cover is used otherwise).')
    link_type    = models.CharField(max_length=10, choices=InAppPromo.LINKS, default=InAppPromo.LINK_BOOK)
    story        = models.ForeignKey('stories.Story', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='+')
    link_url     = models.URLField(max_length=500, blank=True)
    audience     = models.CharField(max_length=10, choices=AUDIENCES, default=AUD_ALL)
    send_at      = models.DateTimeField(default=timezone.now)
    status       = models.CharField(max_length=10, choices=STATUSES, default=ST_SCHEDULED)
    recipients   = models.PositiveIntegerField(default=0, help_text='Devices it was sent to.')
    delivered    = models.PositiveIntegerField(default=0)
    failed       = models.PositiveIntegerField(default=0)
    sent_at      = models.DateTimeField(null=True, blank=True)
    created_by   = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name='+')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'promo_pushes'
        ordering = ['-send_at']

    def __str__(self):
        return self.title
