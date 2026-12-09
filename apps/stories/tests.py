from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.editorial.models import StoryPromotion, SEPromotionRequest
from .models import Story, StoryDailyStats

User = get_user_model()


class MyPromotionsTests(TestCase):
    def setUp(self):
        self.se     = User.objects.create_user(email='se@x.com', username='se', password='x', role='se',
                                               first_name='Tola', last_name='A')
        self.author = User.objects.create_user(email='a@x.com', username='author', password='x', role='author')
        self.other  = User.objects.create_user(email='o@x.com', username='other', password='x', role='author')
        self.story  = Story.objects.create(author=self.author, title='Moon', slug='moon')
        self.theirs = Story.objects.create(author=self.other, title='Theirs', slug='theirs')
        now = timezone.now()
        self.live = StoryPromotion.objects.create(
            se=self.se, story=self.story, category='trending',
            starts_at=now - timedelta(days=2), expires_at=now + timedelta(days=5))
        StoryPromotion.objects.create(
            se=self.se, story=self.story, category='featured', status=StoryPromotion.STATUS_QUEUED,
            starts_at=now, expires_at=now + timedelta(days=7), queue_position=1)
        StoryPromotion.objects.create(
            se=self.se, story=self.theirs, category='trending',
            starts_at=now - timedelta(days=1), expires_at=now + timedelta(days=1))
        today = timezone.localdate()
        for days_ago, views in [(0, 50), (1, 40), (2, 30), (3, 10), (4, 10), (5, 10)]:
            StoryDailyStats.objects.create(story=self.story, date=today - timedelta(days=days_ago),
                                           views=views, unlocks=1)
        SEPromotionRequest.objects.create(se=self.se, story=self.story, tab='werewolf',
                                          section='picks-for-you', message='internal reasoning')
        self.client = APIClient()
        self.client.force_authenticate(self.author)

    def test_lists_only_my_promotions_with_details(self):
        res = self.client.get('/api/stories/my-promotions/')
        self.assertEqual(res.status_code, 200)
        titles = {p['story']['title'] for p in res.data['promotions']}
        self.assertEqual(titles, {'Moon'})
        live = next(p for p in res.data['promotions'] if p['state'] == 'live')
        self.assertEqual((live['section'], live['promoted_by'], live['days_left']), ('Trending Now', 'Tola A', 4))
        # 3 days measured: 120 views during vs 30 in the 3 days before → +300%
        self.assertEqual(live['performance']['during']['views'], 120)
        self.assertEqual(live['performance']['before']['views'], 30)
        self.assertEqual(live['performance']['views_change_pct'], 300)
        self.assertEqual(res.data['summary']['live'], 1)

    def test_queued_promotion_shows_position(self):
        res = self.client.get('/api/stories/my-promotions/')
        queued = next(p for p in res.data['promotions'] if p['state'] == 'queued')
        self.assertEqual((queued['queue_position'], queued['performance']), (1, None))

    def test_editor_notes_are_not_exposed(self):
        res = self.client.get('/api/stories/my-promotions/')
        self.assertEqual(len(res.data['requests']), 1)
        self.assertNotIn('internal reasoning', str(res.data))

    def test_requires_login(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get('/api/stories/my-promotions/').status_code, (401, 403))


class HiddenBooksInTheAppTests(TestCase):
    """Every way the app gets a book goes through exclude_explicit: pinned
    sections, banners, library, reading history, profiles, pushes."""

    def setUp(self):
        from apps.editorial.models import ExploreTabPin
        from .models import PlatformSettings, Genre
        PlatformSettings.objects.update_or_create(pk=1, defaults={'show_explicit_content': False})
        self.ce = User.objects.create_user(email='ce@x.com', username='chief', password='x', role='ce')
        self.author = User.objects.create_user(email='a@x.com', username='amaka', password='x', role='author')
        self.reader = User.objects.create_user(email='r@x.com', username='ada', password='x')
        wolf = Genre.objects.create(name='Werewolf', slug='werewolf')
        now = timezone.now()
        self.hidden = Story.objects.create(author=self.author, title='Fated to the Cursed King', slug='fated',
                                           status='ongoing', genre=wolf, is_explicit=True, published_at=now)
        self.clean = Story.objects.create(author=self.author, title='Clean Luna', slug='clean', status='ongoing',
                                          genre=wolf, published_at=now)
        for st in (self.hidden, self.clean):
            ExploreTabPin.objects.create(tab='werewolf', section='fresh-reads', story=st, pinned_by=self.ce)
        self.c = APIClient()

    def titles(self, data):
        out = []
        for s in data.get('sections', []):
            for it in s.get('stories', []) + ([s['featured']] if isinstance(s.get('featured'), dict) else []) \
                    + ([s['hero']] if isinstance(s.get('hero'), dict) else []):
                out.append(it.get('slug'))
        return out

    def test_pinned_explicit_book_is_hidden_while_the_switch_is_off(self):
        slugs = self.titles(self.c.get('/api/stories/explore-tab/werewolf/').data)
        self.assertIn('clean', slugs)
        self.assertNotIn('fated', slugs)
        from .models import PlatformSettings
        PlatformSettings.objects.filter(pk=1).update(show_explicit_content=True)
        self.assertIn('fated', self.titles(self.c.get('/api/stories/explore-tab/werewolf/').data))

    def test_explicit_books_are_always_18_plus(self):
        self.hidden.refresh_from_db()
        self.assertEqual(self.hidden.age_rating, '18+')
        self.hidden.age_rating = '16+'
        self.hidden.save(update_fields=['age_rating'])           # even a partial save
        self.hidden.refresh_from_db()
        self.assertEqual(self.hidden.age_rating, '18+')

    def test_banner_library_history_and_profile_leave_it_out(self):
        from apps.coins.models import ReadingHistory
        from .models import Bookmark, PromoBanner
        PromoBanner.objects.create(title='Hidden one', slug='fated', image_url='https://x.com/a.jpg')
        PromoBanner.objects.create(title='Clean one', slug='clean', image_url='https://x.com/b.jpg')
        self.assertEqual([b['title'] for b in self.c.get('/api/stories/banners/').data], ['Clean one'])
        for st in (self.hidden, self.clean):
            Bookmark.objects.create(user=self.reader, story=st)
            ReadingHistory.objects.create(user=self.reader, story=st, chapter_number=1)
        self.c.force_authenticate(self.reader)
        lib = self.c.get('/api/stories/bookmarks/').data
        lib = lib.get('results', lib) if isinstance(lib, dict) else lib
        self.assertEqual([b['slug'] for b in lib], ['clean'])
        hist = self.c.get('/api/coins/history/').data['results']
        self.assertEqual(len(hist), 1)
        prof = self.c.get(f'/api/auth/profile/{self.author.username}/').data
        self.assertNotIn('fated', str(prof))
        # The author still sees their own book on their profile
        self.c.force_authenticate(self.author)
        self.assertIn('fated', str(self.c.get(f'/api/auth/profile/{self.author.username}/').data))

    def test_no_pushes_for_a_hidden_book(self):
        from unittest import mock
        from apps.notifications.models import Notification
        from apps.notifications.services import on_book_signed_live, on_new_chapter
        from .models import Bookmark
        Bookmark.objects.create(user=self.reader, story=self.hidden)
        with mock.patch('apps.notifications.services.send_to_tokens') as push:
            on_new_chapter(self.hidden, 'Chapter 9')
            on_book_signed_live(self.hidden)
        self.assertFalse(push.called)
        self.assertFalse(Notification.objects.filter(recipient=self.reader).exists())
