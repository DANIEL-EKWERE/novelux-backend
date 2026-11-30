from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.stories.models import Story
from .models import InAppPromo, PromoPush, PromoView

User = get_user_model()
MEM = {'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
       'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
PNG = (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
       b'\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82')


@override_settings(STORAGES=MEM)
class PromoTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(email='a@x.com', username='amaka', password='x', role='author')
        self.se = User.objects.create_user(email='se@x.com', username='se', password='x', role='se')
        self.se2 = User.objects.create_user(email='se2@x.com', username='se2', password='x', role='se')
        self.reader = User.objects.create_user(email='r@x.com', username='ada', password='x')
        self.story = Story.objects.create(author=self.author, title='The Spare Luna', slug='spare-luna',
                                          status='ongoing')
        self.c = APIClient()

    def create(self, user, **data):
        self.c.force_authenticate(user)
        payload = {'story_id': self.story.pk, 'kind': 'popup', 'tagline': 'Moon Goddess granted me the King', **data}
        return self.c.post('/api/promos/manage/', payload, format='multipart')

    def test_only_editors_and_admins_manage(self):
        self.assertEqual(self.create(self.reader).status_code, 403)
        self.assertEqual(self.create(self.author).status_code, 403)
        self.assertEqual(self.create(self.se).status_code, 201)

    def test_splash_needs_a_poster(self):
        r = self.create(self.se, kind='splash')
        self.assertEqual(r.status_code, 400)
        self.assertIn('poster', r.data['detail'])
        r = self.create(self.se, kind='splash', image=SimpleUploadedFile('p.png', PNG, 'image/png'))
        self.assertEqual(r.status_code, 201, r.data)
        self.assertTrue(r.data['image'])

    def test_promotions_take_turns_one_at_a_time(self):
        first = self.create(self.se, priority=5).data['id']
        second = self.create(self.se).data['id']
        c = APIClient()
        c.force_authenticate(self.reader)
        p = c.get('/api/promos/next/').data['promo']
        self.assertEqual(p['id'], first)                          # highest priority first, one at a time
        self.assertEqual(p['story']['slug'], 'spare-luna')
        c.post(f'/api/promos/{first}/seen/')
        self.assertEqual(c.get('/api/promos/next/').data['promo']['id'], second)
        from datetime import timedelta as _td
        PromoView.objects.filter(promo_id=first).update(seen_at=timezone.now() - _td(minutes=5))
        c.post(f'/api/promos/{second}/seen/')
        c.post(f'/api/promos/{second}/click/')
        self.assertEqual(c.get('/api/promos/next/').data['promo']['id'], first)   # back to book 1
        self.assertTrue(PromoView.objects.get(promo_id=second, user=self.reader).clicked_at)
        p2 = InAppPromo.objects.get(pk=second)
        self.assertEqual((p2.impressions, p2.clicks), (1, 1))

    def test_guests_use_the_device_seen_list(self):
        first = self.create(self.se).data['id']
        second = self.create(self.se).data['id']
        guest = APIClient()
        self.assertEqual(guest.get('/api/promos/next/').data['promo']['id'], first)
        self.assertEqual(guest.get(f'/api/promos/next/?seen={first}').data['promo']['id'], second)
        self.assertEqual(guest.get(f'/api/promos/next/?seen={first},{second}').data['promo']['id'], first)

    def test_schedule_pause_and_drafts(self):
        pid = self.create(self.se, starts_at=(timezone.now() + timedelta(days=1)).isoformat()).data['id']
        guest = APIClient()
        self.assertIsNone(guest.get('/api/promos/next/').data['promo'])          # not started
        InAppPromo.objects.filter(pk=pid).update(starts_at=timezone.now() - timedelta(minutes=1))
        self.assertIsNotNone(guest.get('/api/promos/next/').data['promo'])
        self.c.force_authenticate(self.se)
        self.c.patch(f'/api/promos/manage/{pid}/', {'is_active': False}, format='json')
        self.assertIsNone(guest.get('/api/promos/next/').data['promo'])          # paused
        InAppPromo.objects.filter(pk=pid).update(is_active=True)
        Story.objects.filter(pk=self.story.pk).update(status='draft')
        self.assertIsNone(guest.get('/api/promos/next/').data['promo'])          # book unpublished

    def test_senior_editors_edit_only_their_own(self):
        pid = self.create(self.se).data['id']
        self.c.force_authenticate(self.se2)
        self.assertEqual(self.c.patch(f'/api/promos/manage/{pid}/', {'tagline': 'x'}, format='json').status_code, 403)
        ce = User.objects.create_user(email='ce@x.com', username='ce', password='x', role='ce')
        self.c.force_authenticate(ce)
        self.assertEqual(self.c.patch(f'/api/promos/manage/{pid}/', {'tagline': 'Better hook'},
                                      format='json').data['tagline'], 'Better hook')

    def test_dashboard_page(self):
        self.client.force_login(self.se)
        from unittest import mock
        with mock.patch('novelux_web.views._user_from_request', return_value=self.se):
            r = self.client.get('/promotions/')
        self.assertEqual(r.status_code, 200)
        with mock.patch('novelux_web.views._user_from_request', return_value=self.reader):
            r = self.client.get('/promotions/')
        self.assertEqual(r.status_code, 302)

    def test_web_link_promotion(self):
        img = lambda: SimpleUploadedFile('p.png', PNG, 'image/png')
        # A web page needs its address and a picture; no book needed
        r = self.create(self.se, story_id='', link_type='web', link_url='https://novelux.app/rewards')
        self.assertIn('picture', r.data['detail'])
        r = self.create(self.se, story_id='', link_type='web', link_url='rewards', image=img())
        self.assertIn('https://', r.data['detail'])
        r = self.create(self.se, story_id='', link_type='web', link_url='https://novelux.app/rewards',
                        image=img(), show_button='false', tagline='')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertIsNone(r.data['story'])
        self.assertFalse(r.data['show_button'])
        # A book promotion still needs its book
        self.assertIn('book', self.create(self.se, story_id='').data['detail'])
        # The app gets it, with where a tap goes
        self.c.force_authenticate(None)
        promo = self.c.get('/api/promos/next/').data['promo']
        self.assertEqual((promo['link_type'], promo['link_url']), ('web', 'https://novelux.app/rewards'))


@override_settings(STORAGES=MEM, CELERY_TASK_ALWAYS_EAGER=True)
class PromoPushTests(TestCase):
    def setUp(self):
        from apps.stories.models import Bookmark
        from apps.users.models import FCMDevice
        author = User.objects.create_user(email='a@x.com', username='amaka', password='x', role='author')
        self.promo = User.objects.create_user(email='p@x.com', username='pt', password='x', role='promo')
        self.reader = User.objects.create_user(email='r@x.com', username='ada', password='x')
        self.story = Story.objects.create(author=author, title='The Spare Luna', slug='spare-luna', status='ongoing')
        Bookmark.objects.create(user=self.reader, story=self.story)
        FCMDevice.objects.create(user=self.reader, token='t-reader', platform='Android')
        FCMDevice.objects.create(user=None, token='t-guest', platform='iOS')
        self.c = APIClient()
        self.c.force_authenticate(self.promo)

    def post(self, **data):
        return self.c.post('/api/promos/manage/pushes/', {'title': 'New on HuxNovel', 'body': 'Read it now',
                                                         **data}, format='multipart')

    def test_send_now_to_a_book(self):
        from unittest import mock
        with mock.patch('apps.notifications.fcm.send_to_tokens', return_value={'success': 2, 'failed': 0}) as s:
            r = self.post(story_id=self.story.pk)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data['status'], r.data['recipients'], r.data['delivered']), ('sent', 2, 2))
        tokens, title, body, data, _ = s.call_args.args
        self.assertEqual(sorted(tokens), ['t-guest', 't-reader'])
        self.assertEqual((data['screen'], data['slug']), ('story', 'spare-luna'))

    def test_web_link_and_audiences(self):
        from unittest import mock
        self.assertIn('https://', self.post(link_type='web', link_url='rewards').data['detail'])
        self.assertIn('book', self.post().data['detail'])
        with mock.patch('apps.notifications.fcm.send_to_tokens', return_value={'success': 1, 'failed': 0}) as s:
            r = self.post(link_type='web', link_url='https://novelux.app/tasks', audience='ios')
        self.assertEqual(r.data['recipients'], 1)
        self.assertEqual(s.call_args.args[0], ['t-guest'])
        self.assertEqual(s.call_args.args[3]['screen'], 'web')
        with mock.patch('apps.notifications.fcm.send_to_tokens', return_value={'success': 1, 'failed': 0}) as s:
            self.post(story_id=self.story.pk, audience='saved')
        self.assertEqual(s.call_args.args[0], ['t-reader'])
        r = self.c.get('/api/promos/manage/pushes/reach/', {'audience': 'saved', 'story_id': self.story.pk})
        self.assertEqual(r.data['devices'], 1)

    def test_scheduled_push_waits_then_goes_once(self):
        from unittest import mock
        from .pushes import send_due
        later = (timezone.now() + timedelta(hours=2)).isoformat()
        with mock.patch('apps.notifications.fcm.send_to_tokens', return_value={'success': 2, 'failed': 0}) as s:
            r = self.post(story_id=self.story.pk, send_at=later)
            self.assertEqual(r.data['status'], 'scheduled')
            send_due()
            self.assertFalse(s.called)
            PromoPush.objects.update(send_at=timezone.now())
            send_due(); send_due()
        self.assertEqual(s.call_count, 1)
        self.assertEqual(PromoPush.objects.get().status, 'sent')

    def test_cancel_and_permissions(self):
        later = (timezone.now() + timedelta(hours=2)).isoformat()
        pk = self.post(story_id=self.story.pk, send_at=later).data['id']
        self.c.force_authenticate(self.reader)
        self.assertEqual(self.post(story_id=self.story.pk).status_code, 403)
        self.c.force_authenticate(self.promo)
        self.assertEqual(self.c.delete(f'/api/promos/manage/pushes/{pk}/').status_code, 204)
