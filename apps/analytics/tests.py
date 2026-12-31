from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.analytics.models import PageVisit

User = get_user_model()


class MasterDashboardTests(TestCase):
    """The owner's dashboard: admins only, and every section loads."""

    def setUp(self):
        from apps.chapters.models import Chapter, ChapterUnlock
        from apps.coins.models import Purchase, ReadingHistory
        from apps.editorial.models import AuthorEditorLink, ContractApplication
        from apps.stories.models import Story

        self.admin = User.objects.create_superuser(email='boss@x.com', username='boss', password='x')
        self.se = User.objects.create_user(email='se@x.com', username='se', password='x', role='se')
        self.author = User.objects.create_user(email='a@x.com', username='author', password='x', role='author')
        self.reader = User.objects.create_user(email='r@x.com', username='reader', password='x', coin_balance=40)
        AuthorEditorLink.objects.create(author=self.author, assigned_se=self.se)
        story = Story.objects.create(author=self.author, title='Tale', slug='tale', contract_status='signed')
        ch = Chapter.objects.create(story=story, title='One', chapter_number=1, is_published=True,
                                    reviewed_by_se=self.se, reviewed_at=timezone.now())
        ChapterUnlock.objects.create(user=self.reader, chapter=ch, coins_spent=20)
        ReadingHistory.objects.create(user=self.reader, story=story, chapter_number=1, chapter_title='One')
        Purchase.objects.create(user=self.reader, purchase_type='coin_pack', amount_paid_usd='4.99',
                                coins_granted=500, status='completed', completed_at=timezone.now())
        ContractApplication.objects.create(story=story, author=self.author, assigned_se=self.se,
                                           status='signed', signed_at=timezone.now())
        now = timezone.now()
        for user, path, mins in [(self.reader, '/api/chapters/tale/chapters/1/', 1),
                                 (self.reader, '/api/coins/checkin/', 90),
                                 (self.se, '/api/editorial/earnings/pending/', 3),
                                 (None, '/explore/tale/', 2)]:
            v = PageVisit.objects.create(user=user, path=path, ip_address='10.0.0.5', country='Nigeria',
                                         country_code='NG', city='Lagos', device_type='mobile', os='Android')
            PageVisit.objects.filter(pk=v.pk).update(created_at=now - timedelta(minutes=mins))
        # The visit worker (and the backfill migration) keep users' last_seen
        from django.db.models import Max
        for row in PageVisit.objects.filter(user__isnull=False).values('user').annotate(m=Max('created_at')):
            User.objects.filter(pk=row['user']).update(last_seen=row['m'])
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def test_every_section_loads(self):
        for url in ['/api/master/overview/?days=30', '/api/master/realtime/', '/api/master/audience/?days=7',
                    '/api/master/users/', f'/api/master/users/{self.reader.pk}/', f'/api/master/users/{self.author.pk}/',
                    f'/api/master/users/{self.se.pk}/', '/api/master/team/', f'/api/master/team/{self.se.pk}/',
                    '/api/master/books/', '/api/master/revenue/']:
            res = self.client.get(url)
            self.assertEqual(res.status_code, 200, (url, getattr(res, 'data', None)))

    def test_numbers(self):
        k = self.client.get('/api/master/overview/?days=30').data['kpis']
        self.assertEqual(k['online_now'], 2)            # reader + SE active in the last 5 minutes
        self.assertEqual(k['revenue_usd'], 4.99)
        self.assertEqual(k['chapter_reads'], 1)        # one chapter opened (from the request log)
        top = self.client.get('/api/master/overview/?days=30').data['top_books']
        self.assertEqual((top[0]['story__slug'], top[0]['reads'], top[0]['readers']), ('tale', 1, 1))
        rt = self.client.get('/api/master/realtime/').data
        self.assertEqual({u['username'] for u in rt['online']}, {'reader', 'se'})
        self.assertIn('Read chapter 1 of tale', [u['doing'] for u in rt['online']])

        users = self.client.get('/api/master/users/?status=online').data
        self.assertEqual({u['username'] for u in users['results']}, {'reader', 'se'})
        row = next(u for u in users['results'] if u['username'] == 'reader')
        self.assertEqual((row['country'], row['city'], row['spent_usd']), ('Nigeria', 'Lagos', 4.99))

        d = self.client.get(f'/api/master/users/{self.reader.pk}/').data
        self.assertTrue(d['status']['online'])
        self.assertEqual(d['reading']['unlocks'], 1)
        self.assertEqual(d['location']['places'][0]['city'], 'Lagos')

        team = self.client.get('/api/master/team/').data['editors']
        se = next(e for e in team if e['username'] == 'se')
        self.assertEqual((se['stats']['authors'], se['stats']['chapters_reviewed'], se['stats']['contracts_signed']), (1, 1, 1))
        member = self.client.get(f'/api/master/team/{self.se.pk}/').data
        self.assertEqual([a['username'] for a in member['authors']], ['author'])
        self.assertTrue(any('Contract signed' in x['what'] for x in member['log']))

    def test_replay(self):
        res = self.client.get(f'/api/master/users/{self.reader.pk}/replay/?live=1')
        self.assertEqual(res.status_code, 200, res.data)
        kinds = [x['type'] for x in res.data['screens']]
        self.assertIn('read', kinds)
        read = next(x for x in res.data['screens'] if x['type'] == 'read')
        self.assertEqual((read['story']['title'], read['chapter']['number']), ('Tale', 1))
        # Past sessions are listed and each can be replayed
        full = self.client.get(f'/api/master/users/{self.reader.pk}/replay/').data
        self.assertEqual(len(full['sessions']), 2)   # visits 90 minutes apart
        from urllib.parse import quote
        older = self.client.get(f"/api/master/users/{self.reader.pk}/replay/?start={quote(full['sessions'][1]['start'])}").data
        self.assertEqual([x['type'] for x in older['screens']], ['rewards'])
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.get(f'/api/master/users/{self.reader.pk}/replay/').status_code, 403)

    def test_screen_grouping(self):
        from apps.analytics.master import _screen_of
        self.assertEqual(_screen_of('/api/stories/trending/')[0], 'home')
        self.assertEqual(_screen_of('/api/stories/tale/')[0], 'book')
        self.assertEqual(_screen_of('/api/chapters/tale/chapters/4/unlock/')[0], 'unlock')
        self.assertEqual(_screen_of('/api/coins/checkin/')[0], 'rewards')

    def test_search_and_filters(self):
        self.assertEqual([u['username'] for u in self.client.get('/api/master/users/?q=read').data['results']], ['reader'])
        self.assertEqual([u['username'] for u in self.client.get('/api/master/users/?status=paying').data['results']], ['reader'])
        dormant = {u['username'] for u in self.client.get('/api/master/users/?status=dormant').data['results']}
        self.assertEqual(dormant, {'boss', 'author'})

    def test_admins_only(self):
        for who in (self.reader, self.se, self.author):
            self.client.force_authenticate(who)
            self.assertEqual(self.client.get('/api/master/overview/').status_code, 403)
        self.client.force_authenticate(None)
        self.assertIn(self.client.get('/api/master/users/').status_code, (401, 403))
        # role "admin" (not superuser) is allowed
        boss2 = User.objects.create_user(email='b2@x.com', username='boss2', password='x', role='admin')
        self.client.force_authenticate(boss2)
        self.assertEqual(self.client.get('/api/master/revenue/').status_code, 200)

    def test_web_page_is_gated(self):
        self.assertEqual(self.client.get('/master/').status_code, 302)  # no login cookie


class RateLimitTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def test_login_is_limited_per_ip_but_refresh_is_not(self):
        from unittest import mock
        c = APIClient()
        hdr = {'HTTP_X_FORWARDED_FOR': '203.0.113.7'}
        # Freeze the clock inside one window (fixed one-minute windows)
        self._clock = mock.patch('config.ratelimit.time.time', return_value=1_800_000_010)
        self._clock.start()
        self.addCleanup(self._clock.stop)
        codes = [c.post('/api/auth/token/', {'email': 'x@x.com', 'password': 'bad'}, format='json', **hdr).status_code
                 for _ in range(21)]
        self.assertNotIn(429, codes[:20])
        self.assertEqual(codes[20], 429)
        # Another network isn't affected
        self.assertNotEqual(c.post('/api/auth/token/', {'email': 'x@x.com', 'password': 'bad'}, format='json',
                                   HTTP_X_FORWARDED_FOR='198.51.100.9').status_code, 429)
        # Token refresh never counts as a login attempt
        self.assertNotEqual(c.post('/api/auth/token/refresh/', {'refresh': 'x'}, format='json', **hdr).status_code, 429)

    def test_api_throttle_is_per_account(self):
        from unittest import mock
        from rest_framework.settings import api_settings
        u = User.objects.create_user(email='t@x.com', username='t', password='x')
        c = APIClient()
        c.force_authenticate(u)
        rates = {'anon': '300/min', 'user': '3/min'}
        with mock.patch.object(api_settings, 'DEFAULT_THROTTLE_RATES', rates), \
             mock.patch('rest_framework.throttling.SimpleRateThrottle.THROTTLE_RATES', rates):
            codes = [c.get('/api/auth/me/').status_code for _ in range(4)]
        self.assertEqual(codes[:3], [200, 200, 200])
        self.assertEqual(codes[3], 429)

    def test_client_ip_behind_proxy(self):
        from django.test import RequestFactory
        from config.ratelimit import client_ip
        r = RequestFactory().get('/', HTTP_X_FORWARDED_FOR='102.89.4.4, 10.0.0.1', REMOTE_ADDR='10.0.0.1')
        self.assertEqual(client_ip(r), '102.89.4.4')


from django.test import override_settings  # noqa: E402


class CronTests(TestCase):
    """Scheduled jobs run through /api/cron/run/ when there's no Celery worker."""

    def test_switched_off_without_a_secret(self):
        with override_settings(CRON_SECRET=''):
            self.assertEqual(self.client.get('/api/cron/run/?key=anything').status_code, 503)

    @override_settings(CRON_SECRET='s3cret')
    def test_needs_the_secret(self):
        self.assertEqual(self.client.get('/api/cron/run/').status_code, 403)
        self.assertEqual(self.client.get('/api/cron/run/?key=wrong').status_code, 403)

    @override_settings(CRON_SECRET='s3cret')
    def test_runs_due_jobs_once(self):
        from apps.analytics.models import ScheduledJobRun
        res = self.client.get('/api/cron/run/?key=s3cret')
        self.assertEqual(res.status_code, 200, res.content)
        jobs = res.json()['jobs']
        self.assertEqual(set(jobs), {'expire_promotions', 'expire_bonus_coins', 'send_promotion_reminders', 'vip_payout',
                                     'social_scheduled_posts', 'social_insights',
                                     'continue_reading', 'engagement_pushes', 'promo_pushes', 'indexnow', 'outreach_emails',
                                     'story_rank_scores'})
        self.assertTrue(all(v == 'ok' for v in jobs.values()), jobs)
        # Called again straight away: nothing is due
        again = self.client.get('/api/cron/run/', HTTP_X_CRON_KEY='s3cret').json()['jobs']
        self.assertEqual(set(again.values()), {'not due'})
        # An hour later the hourly jobs run again, the daily ones don't
        ScheduledJobRun.objects.update(last_started=timezone.now() - timedelta(minutes=58))
        later = self.client.get('/api/cron/run/?key=s3cret').json()['jobs']
        self.assertEqual(later['expire_bonus_coins'], 'ok')
        self.assertEqual(later['vip_payout'], 'not due')

    @override_settings(CRON_SECRET='s3cret')
    def test_one_failing_job_does_not_stop_the_rest(self):
        from unittest import mock
        with mock.patch('apps.coins.tasks.expire_bonus_coins.run', side_effect=RuntimeError('boom')):
            jobs = self.client.get('/api/cron/run/?key=s3cret').json()['jobs']
        self.assertTrue(jobs['expire_bonus_coins'].startswith('failed'))
        self.assertEqual(jobs['expire_promotions'], 'ok')

    def test_ping(self):
        self.assertEqual(self.client.get('/api/cron/ping/').json(), {'ok': True})


class InlineTaskTests(TestCase):
    def test_inline_mode_runs_tasks_in_a_thread(self):
        import threading
        from unittest import mock
        import config.celery as cc
        from apps.notifications.tasks import notify_followers_new_chapter
        started = []
        real_thread = threading.Thread

        class _Spy(real_thread):
            def start(self):
                started.append(self.name)
                # run synchronously so the test can check it
                self.run()

        with mock.patch.object(cc, 'CELERY_INLINE', True), mock.patch('config.celery.threading.Thread', _Spy), \
                mock.patch('django.db.connection.close'):
            self.assertIsNone(notify_followers_new_chapter.delay(999999))  # unknown chapter → task just returns
        self.assertEqual(started, ['task:apps.notifications.tasks.notify_followers_new_chapter'])


@override_settings(STORE_FEE_RATE=0.15, GIFT_AUTHOR_SHARE=0.15)
class InvestorDashboardTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        from apps.coins.models import Purchase
        from apps.stories.models import Story
        cache.clear()
        U = get_user_model()
        self.investor = U.objects.create_user(email='inv@x.com', username='inv', password='x', role='investor')
        self.reader = U.objects.create_user(email='ada@secret.com', username='ada_private', password='x')
        author = U.objects.create_user(email='a@x.com', username='amaka', password='x', role='author')
        Story.objects.create(author=author, title='Spare Luna', slug='spare-luna', status='ongoing')
        now = timezone.now()
        PageVisit.objects.create(user=self.reader, path='/api/chapters/spare-luna/chapters/1/', ip_address='1.1.1.1',
                                 country='Nigeria', referrer='https://www.google.com/')
        PageVisit.objects.create(user=None, path='/explore/spare-luna/', ip_address='2.2.2.2',
                                 referrer='https://www.facebook.com/')
        Purchase.objects.create(user=self.reader, purchase_type=Purchase.TYPE_COIN_PACK, amount_paid_usd='10.00',
                                status=Purchase.STATUS_COMPLETED, completed_at=now)
        Purchase.objects.create(user=self.reader, purchase_type=Purchase.TYPE_SUBSCRIPTION, amount_paid_usd='5.00',
                                status=Purchase.STATUS_COMPLETED, completed_at=now)
        self.c = APIClient()

    def test_only_investors_and_admins(self):
        self.c.force_authenticate(self.reader)
        self.assertEqual(self.c.get('/api/investor/summary/').status_code, 403)
        self.c.force_authenticate(self.investor)
        self.assertEqual(self.c.get('/api/investor/summary/').status_code, 200)

    def test_numbers_add_up_and_no_personal_data(self):
        import json
        self.c.force_authenticate(self.investor)
        d = self.c.get('/api/investor/summary/?months=6').data
        self.assertEqual(len(d['monthly']), 6)
        this = d['monthly'][-1]
        self.assertEqual((this['revenue_coins'], this['revenue_vip'], this['revenue_gross']), (10.0, 5.0, 15.0))
        self.assertEqual(this['store_fees'], 2.25)
        self.assertEqual(this['revenue_net'], 12.75)
        self.assertEqual(d['headline']['paying_users'], 1)
        self.assertEqual(d['money']['funnel'][3], {'step': 'First purchase', 'value': 1})
        self.assertEqual({s['name'] for s in d['growth']['sources']}, {'Social'})   # app calls have no referrer
        for section in ('headline', 'growth', 'retention', 'engagement', 'money', 'content', 'efficiency', 'updates'):
            self.assertIn(section, d)
        blob = json.dumps(d, default=str)
        self.assertNotIn('ada@secret.com', blob)
        self.assertNotIn('ada_private', blob)

    def test_marketing_spend_gives_cac(self):
        from .models import MarketingSpend
        MarketingSpend.objects.create(month=timezone.localdate(), channel='meta_ads', amount_usd='30.00')
        self.c.force_authenticate(self.investor)
        f = self.c.get('/api/investor/summary/?refresh=1').data['efficiency']
        self.assertTrue(f['has_spend'])
        self.assertEqual(f['blended_cac'], 10.0)           # $30 ÷ 3 sign-ups this month

    def test_csv_export(self):
        self.c.force_authenticate(self.investor)
        r = self.c.get('/api/investor/export.csv?months=3')
        self.assertEqual(r['Content-Type'], 'text/csv')
        lines = r.content.decode().strip().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith('Month,Signups'))

    def test_page_and_sign_in_routing(self):
        from unittest import mock
        from novelux_web.views import _home_for, _safe_next
        self.assertEqual(_home_for(self.investor), '/investor/')
        self.assertEqual(_safe_next(self.investor, '/master/'), '/investor/')
        self.assertEqual(_safe_next(self.reader, '/investor/'), _home_for(self.reader))
        with mock.patch('novelux_web.views._user_from_request', return_value=self.investor), \
                mock.patch('novelux_web.views._jwt_from_request', return_value='t'):
            r = self.client.get('/investor/')
        self.assertContains(r, 'investor overview')
        with mock.patch('novelux_web.views._user_from_request', return_value=self.reader):
            self.assertEqual(self.client.get('/investor/').status_code, 302)


@override_settings(STORE_FEE_RATE=0.15, GIFT_AUTHOR_SHARE=0.15)
class InvestorReturnsTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        from apps.coins.models import Purchase
        from .models import CompanyExpense, InvestorStake
        cache.clear()
        U = get_user_model()
        self.admin = U.objects.create_user(email='ad@x.com', username='boss', password='x', role='admin')
        self.inv = U.objects.create_user(email='inv@x.com', username='inv', password='x', role='investor')
        self.other = U.objects.create_user(email='o@x.com', username='other', password='x', role='investor')
        reader = U.objects.create_user(email='r@x.com', username='r', password='x')
        today = timezone.localdate()
        # This month: $100 gross → $15 fees → $85 net − $45 costs = $40 profit
        Purchase.objects.create(user=reader, purchase_type=Purchase.TYPE_COIN_PACK, amount_paid_usd='100.00',
                                status=Purchase.STATUS_COMPLETED, completed_at=timezone.now())
        CompanyExpense.objects.create(month=today, category='editor_pay', amount_usd='45.00')
        # Last month: no revenue, $20 costs = −$20 profit
        last = (today.replace(day=1) - timedelta(days=1))
        CompanyExpense.objects.create(month=last, category='hosting', amount_usd='20.00')
        self.stake = InvestorStake.objects.create(investor=self.inv, percentage='10.00', start_date=last)
        InvestorStake.objects.create(investor=self.other, percentage='5.00', start_date=last, show_breakdown=False)
        self.c = APIClient()

    def mine(self):
        self.c.force_authenticate(self.inv)
        return self.c.get('/api/investor/returns/').data

    def test_gain_after_everything_with_negative_losses_by_default(self):
        d = self.mine()
        self.assertEqual(d['mode'], 'investor')
        self.assertEqual(len(d['stakes']), 1)                       # only their own stake
        st = d['stakes'][0]
        self.assertEqual([m['profit'] for m in st['months']], [-20.0, 40.0])
        self.assertEqual([m['gain'] for m in st['months']], [-2.0, 4.0])
        self.assertEqual((st['total_gain'], st['this_month'], st['owed']), (2.0, 4.0, 2.0))
        self.assertIn('expenses_by_category', st['months'][1])     # full breakdown by default

    def test_loss_months_as_zero_and_hidden_breakdown(self):
        self.stake.loss_handling = 'zero'
        self.stake.show_breakdown = False
        self.stake.save()
        st = self.mine()['stakes'][0]
        self.assertEqual([m['gain'] for m in st['months']], [0.0, 4.0])
        self.assertEqual(st['total_gain'], 4.0)
        self.assertNotIn('gross', st['months'][0])
        self.assertNotIn('expenses_by_category', st['months'][0])

    def test_admin_manages_stakes_and_payouts(self):
        self.c.force_authenticate(self.admin)
        d = self.c.get('/api/investor/returns/').data
        self.assertEqual((d['mode'], d['active_percentage'], d['over_allocated']), ('admin', 15.0, False))
        sid = self.stake.pk
        self.assertEqual(self.c.patch(f'/api/investor/stakes/{sid}/', {'percentage': '96'}, format='json').status_code, 200)
        self.assertTrue(self.c.get('/api/investor/returns/').data['over_allocated'])       # 96 + 5 > 100
        self.assertEqual(self.c.post(f'/api/investor/stakes/{sid}/payouts/',
                                     {'amount_usd': '1.50', 'date': str(timezone.localdate())}, format='json').status_code, 201)
        prev = self.c.get(f'/api/investor/returns/?stake={sid}').data
        self.assertEqual(prev['mode'], 'preview')
        self.assertEqual(prev['stakes'][0]['paid'], 1.5)
        r = self.c.post('/api/investor/stakes/', {'investor_id': self.other.pk, 'percentage': '150',
                                                  'start_date': '2026-01-01'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.c.delete(f'/api/investor/stakes/{sid}/').status_code, 200)

    def test_investors_cannot_manage_stakes(self):
        self.c.force_authenticate(self.inv)
        self.assertEqual(self.c.patch(f'/api/investor/stakes/{self.stake.pk}/', {'percentage': '50'},
                                      format='json').status_code, 403)
        self.assertEqual(self.c.get(f'/api/investor/returns/?stake={self.stake.pk + 1}').data['mode'], 'investor')


class VisitRecordingTests(TestCase):
    """Visits are saved by one background worker with one connection, not a
    thread (and a database connection) per request."""

    def test_one_worker_saves_batches_and_closes_its_connection(self):
        import threading
        from unittest import mock
        from apps.analytics import middleware as mw
        saved = []
        with mock.patch.object(mw, '_save_batch', side_effect=lambda rows, close=True: saved.extend(rows)):
            before = threading.active_count()
            for i in range(50):
                mw._record(f'10.0.0.{i}', '/explore/', '', 'mobile', 'Chrome', 'Android', 'Nigeria', 'NG', 'Lagos', None)
            for _ in range(100):
                if len(saved) == 50:
                    break
                threading.Event().wait(0.02)
            after = threading.active_count()
        self.assertEqual(len(saved), 50)
        self.assertLessEqual(after - before, 1)          # at most the one worker thread, not 50

    @override_settings(ANALYTICS_RECORD_INLINE=True)
    def test_inline_mode_saves_straight_away(self):
        from apps.analytics import middleware as mw
        mw._record('1.2.3.4', '/faq/', '', 'desktop', 'Firefox', 'Linux', '', '', '', None)
        self.assertTrue(PageVisit.objects.filter(path='/faq/', ip_address='1.2.3.4').exists())

    def test_background_helper_closes_the_threads_connection(self):
        from unittest import mock
        from config.background import run_in_background
        done = []
        with mock.patch('config.background.connections') as conns:
            run_in_background(done.append, 1).join(2)
        self.assertEqual(done, [1])
        conns.close_all.assert_called_once()


class MasterUsersListTests(TestCase):
    """The Users page sorts and filters on the stored last_seen, and only looks
    up visit details for the people on the page (the old query timed out)."""

    def test_sorted_by_last_seen_with_details(self):
        from django.core.cache import cache
        cache.clear()
        U = get_user_model()
        admin = U.objects.create_user(email='ad@x.com', username='boss', password='x', role='admin')
        now = timezone.now()
        old = U.objects.create_user(email='o@x.com', username='olu', password='x')
        new = U.objects.create_user(email='n@x.com', username='nkem', password='x')
        U.objects.filter(pk=old.pk).update(last_seen=now - timedelta(days=40))
        U.objects.filter(pk=new.pk).update(last_seen=now - timedelta(minutes=1))
        PageVisit.objects.create(user=new, path='/api/stories/moonbound/', ip_address='1.1.1.1',
                                 country='Ghana', country_code='GH', city='Accra', os='Android', device_type='mobile')
        c = APIClient()
        c.force_authenticate(admin)
        d = c.get('/api/master/users/').data
        names = [r['username'] for r in d['results']]
        self.assertLess(names.index('nkem'), names.index('olu'))
        top = d['results'][names.index('nkem')]
        self.assertTrue(top['online'])
        self.assertEqual((top['country'], top['city']), ('Ghana', 'Accra'))
        self.assertIn('moonbound', top['doing'])
        self.assertEqual([r['username'] for r in c.get('/api/master/users/?status=online').data['results']], ['nkem'])
        self.assertIn('olu', [r['username'] for r in c.get('/api/master/users/?status=dormant').data['results']])

    def test_visit_worker_updates_last_seen(self):
        from apps.analytics import middleware as mw
        u = get_user_model().objects.create_user(email='z@x.com', username='zee', password='x')
        mw._save_batch([dict(ip_address='2.2.2.2', path='/explore/', referrer='', device_type='mobile', browser='',
                             os='', country='', country_code='', city='', user_id=u.pk)], close=False)
        u.refresh_from_db()
        self.assertIsNotNone(u.last_seen)


@override_settings(DEFAULT_FROM_EMAIL='HuxNovel <noreply@novelux.app>')
class MasterBooksCatalogTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        from apps.chapters.models import Chapter
        from apps.stories.models import Story
        cache.clear()
        U = get_user_model()
        self.admin = U.objects.create_user(email='boss@x.com', username='boss', password='x', role='admin')
        self.reader = U.objects.create_user(email='r@x.com', username='ada', password='x')
        self.busy = U.objects.create_user(email='busy@x.com', username='busy', password='x', role='author')
        self.quiet = U.objects.create_user(email='quiet@x.com', username='quiet', password='x', role='author',
                                           first_name='Kemi', last_name='Ade')
        now = timezone.now()
        self.fresh = Story.objects.create(author=self.busy, title='Fresh One', slug='fresh', status='ongoing')
        self.stale = Story.objects.create(author=self.quiet, title='Old Flame', slug='old', status='ongoing')
        self.stale2 = Story.objects.create(author=self.quiet, title='Second Wind', slug='second', status='ongoing')
        Story.objects.create(author=self.busy, title='Empty', slug='empty', status='draft')
        c1 = Chapter.objects.create(story=self.fresh, title='One', chapter_number=1, content='x', is_published=True)
        for n in (1, 2, 3):
            ch = Chapter.objects.create(story=self.stale, title=f'C{n}', chapter_number=n, content='x', is_published=True)
            Chapter.objects.filter(pk=ch.pk).update(created_at=now - timedelta(days=45))
        Chapter.objects.create(story=self.stale, title='Draft', chapter_number=4, content='x', is_published=False)
        ch = Chapter.objects.create(story=self.stale2, title='C1', chapter_number=1, content='x', is_published=True)
        Chapter.objects.filter(pk=ch.pk).update(created_at=now - timedelta(days=20))
        Story.objects.filter(pk__in=[self.stale.pk, self.stale2.pk]).update(created_at=now - timedelta(days=90))
        self.c = APIClient()
        self.c.force_authenticate(self.admin)

    def test_admins_only(self):
        self.c.force_authenticate(self.reader)
        self.assertEqual(self.c.get('/api/master/catalog/').status_code, 403)

    def test_list_details_filters_and_summary(self):
        d = self.c.get('/api/master/catalog/').data
        self.assertEqual(d['results'][0]['slug'], 'empty')                 # no chapters → most neglected first
        row = next(r for r in d['results'] if r['slug'] == 'old')
        self.assertEqual((row['chapters'], row['chapters_all'], row['days_since_update']), (3, 4, 45))
        self.assertEqual(row['author']['name'], 'Kemi Ade')
        self.assertIsNone(row['last_contacted'])
        slugs = lambda q: [r['slug'] for r in self.c.get('/api/master/catalog/?' + q).data['results']]
        self.assertEqual(slugs('activity=stale30'), ['old'])
        self.assertEqual(slugs('activity=active7'), ['fresh'])
        self.assertEqual(slugs('activity=never'), ['empty'])
        self.assertEqual(slugs('q=kemi&sort=title'), ['old', 'second'])
        s = d['summary']
        self.assertEqual((s['books'], s['updated_7'], s['stale_30'], s['no_chapters']), (4, 1, 1, 1))
        self.assertEqual((s['authors_active_30'], s['authors_total']), (2, 2))

    def test_template_and_email_authors(self):
        from django.core import mail
        t = self.c.get('/api/master/message-template/').data
        self.assertIn('{book}', t['body'])                                  # a sensible default to start from
        self.c.put('/api/master/message-template/', {'subject': 'About {book}', 'body': 'Hi {name}, {days} days since chapter {chapters}.'}, format='json')
        self.assertEqual(self.c.get('/api/master/message-template/').data['subject'], 'About {book}')
        r = self.c.post('/api/master/catalog/email/', {'story_ids': [self.stale.pk, self.stale2.pk, self.fresh.pk],
                                                       'subject': 'About {book}', 'body': 'Hi {name}, {days} days since chapter {chapters}.'},
                        format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['count'], 2)                                # one email per author
        by_to = {m.to[0]: m for m in mail.outbox}
        quiet = by_to['quiet@x.com']
        self.assertIn('Second Wind', quiet.subject)                         # both of their books, together
        self.assertIn('Old Flame', quiet.subject)
        self.assertIn('Hi Kemi Ade', quiet.body)
        self.assertEqual(quiet.reply_to, ['boss@x.com'])
        self.assertIn('About Fresh One', by_to['busy@x.com'].subject)
        row = next(x for x in self.c.get('/api/master/catalog/').data['results'] if x['slug'] == 'old')
        self.assertIsNotNone(row['last_contacted'])

    def test_activity_groups_and_contract_filter(self):
        from apps.stories.models import Story
        Story.objects.filter(pk=self.stale.pk).update(contract_status='signed')
        slugs = lambda q: sorted(r['slug'] for r in self.c.get('/api/master/catalog/?' + q).data['results'])
        self.assertEqual(slugs('activity=active1'), ['fresh'])                  # last 24 hours
        self.assertEqual(slugs('activity=active30'), ['fresh', 'second'])       # within a month
        self.assertEqual(slugs('activity=stale14'), ['old', 'second'])
        self.assertEqual(slugs('activity=stale90'), [])                         # nobody 3 months+ yet
        self.assertEqual(slugs('activity=stale30&contract=signed'), ['old'])
        self.assertEqual(slugs('contract=none&activity=stale14'), ['second'])

    def test_select_all_matching(self):
        d = self.c.get('/api/master/catalog/?activity=stale14&ids_only=1').data
        self.assertEqual(d['total'], 2)
        self.assertEqual({b['id'] for b in d['books']}, {self.stale.pk, self.stale2.pk})
        self.assertEqual({b['author_id'] for b in d['books']}, {self.quiet.pk})


class MasterBookActionsTests(TestCase):
    """Master → Books: suspend a book / its author, terminate the contract."""
    def setUp(self):
        from apps.editorial.models import ContractApplication
        from apps.stories.models import Story
        U = get_user_model()
        self.admin = U.objects.create_user(email='boss@x.com', username='boss', password='x', role='admin')
        self.author = U.objects.create_user(email='au@x.com', username='au', password='x', role='author')
        self.book = Story.objects.create(author=self.author, title='Signed Book', slug='signed', status='ongoing',
                                         contract_status='signed')
        self.app = ContractApplication.objects.create(story=self.book, author=self.author, status='signed')
        self.c = APIClient()
        self.c.force_authenticate(self.admin)

    def act(self, action, **extra):
        return self.c.post(f'/api/master/catalog/{self.book.pk}/action/', {'action': action, **extra}, format='json')

    def test_admins_only(self):
        self.c.force_authenticate(self.author)
        self.assertEqual(self.act('suspend_book').status_code, 403)

    def test_suspend_and_restore_book(self):
        from apps.notifications.models import Notification, OutreachRecipient
        r = self.act('suspend_book', reason='Inactive for 3 months')
        self.assertEqual(r.status_code, 200, r.data)
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, 'rejected')
        self.assertTrue(Notification.objects.filter(recipient=self.author).exists())
        self.assertTrue(OutreachRecipient.objects.filter(email='au@x.com').exists())
        self.assertEqual(self.act('suspend_book').status_code, 400)          # already suspended
        rows = self.c.get('/api/master/catalog/?suspended=book').data['results']
        self.assertEqual([x['id'] for x in rows], [self.book.pk])
        self.assertEqual(self.act('restore_book').status_code, 200)
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, 'ongoing')

    def test_suspend_author_without_notifying(self):
        from apps.notifications.models import OutreachRecipient
        r = self.act('suspend_author', reason='Plagiarism', notify=False)
        self.assertEqual(r.status_code, 200, r.data)
        self.author.refresh_from_db()
        self.assertTrue(self.author.is_banned)
        self.assertFalse(self.author.is_active)
        self.assertFalse(OutreachRecipient.objects.exists())
        row = self.c.get('/api/master/catalog/?suspended=author').data['results'][0]
        self.assertTrue(row['author']['suspended'])
        self.assertEqual(self.act('unsuspend_author').status_code, 200)
        self.author.refresh_from_db()
        self.assertFalse(self.author.is_banned)
        self.assertTrue(self.author.is_active)

    def test_cannot_suspend_an_admin(self):
        from apps.stories.models import Story
        own = Story.objects.create(author=self.admin, title='Mine', slug='mine', status='ongoing')
        r = self.c.post(f'/api/master/catalog/{own.pk}/action/', {'action': 'suspend_author'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_terminate_and_reinstate_contract(self):
        r = self.act('terminate_contract', reason='No updates for 3 months')
        self.assertEqual(r.status_code, 200, r.data)
        self.book.refresh_from_db(); self.app.refresh_from_db()
        self.assertEqual((self.book.contract_status, self.book.status), ('terminated', 'rejected'))
        self.assertEqual(self.app.status, 'terminated')
        self.assertIsNotNone(self.app.terminated_at)
        self.assertEqual(self.app.termination_reason, 'No updates for 3 months')
        self.assertEqual(self.act('terminate_contract').status_code, 400)
        rows = self.c.get('/api/master/catalog/?contract=terminated').data['results']
        self.assertEqual([x['id'] for x in rows], [self.book.pk])
        self.assertEqual(self.act('reinstate_contract').status_code, 200)
        self.book.refresh_from_db(); self.app.refresh_from_db()
        self.assertEqual((self.book.contract_status, self.book.status), ('signed', 'rejected'))   # still down
        self.assertEqual(self.app.status, 'signed')

    def test_terminate_keeping_the_book_up(self):
        self.assertEqual(self.act('terminate_contract', take_down=False).status_code, 200)
        self.book.refresh_from_db()
        self.assertEqual((self.book.contract_status, self.book.status), ('terminated', 'ongoing'))

    def test_suspended_book_stays_down_when_author_signs_again(self):
        from apps.chapters.models import Chapter
        self.act('suspend_book', notify=False)
        Chapter.publish_held_chapters_for_author(self.author)
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, 'rejected')
