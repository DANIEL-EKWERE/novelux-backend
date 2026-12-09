from types import SimpleNamespace

from django.test import TestCase, override_settings

from .sitemaps import StaticViewSitemap


class SitemapDomainTests(TestCase):
    @override_settings(SITE_URL='https://www.novelux.app')
    def test_static_sitemap_uses_configured_site_url_domain(self):
        urls = StaticViewSitemap().get_urls(site=SimpleNamespace(domain='example.com'))

        self.assertTrue(urls)
        self.assertTrue(any(url['location'] == 'https://www.novelux.app/' for url in urls))


@override_settings(CANONICAL_BASE='https://www.novelux.app',
                   ALLOWED_HOSTS=['www.novelux.app', 'novelux.app', 'testserver'])
class DeepLinkVerificationTests(TestCase):
    """/.well-known files for Android App Links and iOS Universal Links."""

    def test_assetlinks(self):
        res = self.client.get('/.well-known/assetlinks.json', secure=True, HTTP_HOST='www.novelux.app')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res['Content-Type'], 'application/json')
        target = res.json()[0]['target']
        self.assertEqual(target['package_name'], 'com.daniel.huxnovel')
        self.assertIn('0C:8C:7E:87:18:54:FC:D4:A5:69:87:63:54:F5:78:51:3F:50:34:E9:E7:BB:C4:5A:7A:A6:F3:E3:13:D9:C9:9F',
                      target['sha256_cert_fingerprints'])

    def test_apple_app_site_association(self):
        res = self.client.get('/.well-known/apple-app-site-association', secure=True, HTTP_HOST='www.novelux.app')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res['Content-Type'], 'application/json')
        detail = res.json()['applinks']['details'][0]
        self.assertEqual(detail['appIDs'], ['Q7MJNN6B4W.com.daniel.novelux.novelux'])
        self.assertIn({'/': '/explore/?*'}, detail['components'])

    def test_not_redirected_on_other_domains(self):
        # novelux.app normally 301s to www — but phones refuse redirected files
        res = self.client.get('/.well-known/assetlinks.json', secure=True, HTTP_HOST='novelux.app')
        self.assertEqual(res.status_code, 200)
        page = self.client.get('/explore/', secure=True, HTTP_HOST='novelux.app')
        self.assertEqual(page.status_code, 301)


class ReaderWelcomeTests(TestCase):
    """Readers who log in on the website land on /welcome/, not the author dashboard."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework_simplejwt.tokens import RefreshToken
        U = get_user_model()
        self.tokens = {
            role: str(RefreshToken.for_user(
                U.objects.create_user(email=f'{role}@x.com', username=role, password='x', role=role,
                                      first_name=role.title())).access_token)
            for role in ('reader', 'author', 'se')
        }

    def _get(self, path, role=None):
        if role:
            self.client.cookies['nux_access'] = self.tokens[role]
        return self.client.get(path, secure=True)

    def test_reader_dashboard_goes_to_welcome(self):
        res = self._get('/dashboard/', 'reader')
        self.assertEqual((res.status_code, res['Location']), (302, '/welcome/'))

    def test_author_keeps_dashboard(self):
        self.assertEqual(self._get('/dashboard/', 'author').status_code, 200)

    def test_editor_goes_to_editorial_dashboard(self):
        self.assertEqual(self._get('/dashboard/', 'se')['Location'], '/editorial/se/')

    def test_welcome_shows_all_options(self):
        res = self._get('/welcome/', 'reader')
        self.assertEqual(res.status_code, 200)
        for text in ('Welcome, Reader', 'href="/explore/"', 'href="/become-author/"', 'href="/"',
                     'app-store-badge.svg', 'google-play-badge.png', '/download/apk/', 'Sign out'):
            self.assertContains(res, text)

    def test_welcome_requires_login(self):
        res = self._get('/welcome/')
        self.assertEqual(res['Location'], '/login/?next=/welcome/')


class DashboardRoutingTests(TestCase):
    """Everyone lands on their own dashboard — authors never on an editor's."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        U = get_user_model()
        self.author = U.objects.create_user(email='a@x.com', username='auth', password='pass12345', role='author')
        self.se = U.objects.create_user(email='s@x.com', username='sened', password='pass12345', role='se')
        self.ce = U.objects.create_user(email='c@x.com', username='ceed', password='pass12345', role='ce')
        self.reader = U.objects.create_user(email='r@x.com', username='rdr', password='pass12345')

    def login(self, email, nxt='/dashboard/'):
        import json
        res = self.client.post('/auth/login-web/', json.dumps({'email': email, 'password': 'pass12345', 'next': nxt}),
                               content_type='application/json', secure=True)
        self.assertEqual(res.status_code, 200, res.content)
        return res.json()['next']

    def as_user(self, user):
        from rest_framework_simplejwt.tokens import AccessToken
        self.client.cookies['nux_access'] = str(AccessToken.for_user(user))

    def test_login_lands_on_own_dashboard(self):
        self.assertEqual(self.login('a@x.com'), '/dashboard/')
        self.assertEqual(self.login('s@x.com'), '/editorial/se/')
        self.assertEqual(self.login('c@x.com'), '/editorial/ce/')
        self.assertEqual(self.login('r@x.com'), '/welcome/')

    def test_next_never_sends_someone_to_a_page_they_cant_open(self):
        self.assertEqual(self.login('a@x.com', '/editorial/se/'), '/dashboard/')
        self.assertEqual(self.login('a@x.com', '/editorial/ce/'), '/dashboard/')
        self.assertEqual(self.login('a@x.com', '/master/'), '/dashboard/')
        self.assertEqual(self.login('s@x.com', '/dashboard/'), '/editorial/se/')
        self.assertEqual(self.login('a@x.com', 'https://evil.example/'), '/dashboard/')
        self.assertEqual(self.login('a@x.com', '//evil.example/'), '/dashboard/')
        # A normal page is still honoured
        self.assertEqual(self.login('a@x.com', '/explore/some-book/'), '/explore/some-book/')

    def test_wrong_dashboard_redirects_to_your_own(self):
        self.as_user(self.author)
        for url in ('/editorial/se/', '/editorial/ce/', '/editorial/', '/login/'):
            res = self.client.get(url, secure=True)
            self.assertRedirects(res, '/dashboard/', fetch_redirect_response=False, msg_prefix=url)
        self.as_user(self.se)
        self.assertRedirects(self.client.get('/dashboard/', secure=True), '/editorial/se/', fetch_redirect_response=False)
        self.assertRedirects(self.client.get('/editorial/', secure=True), '/editorial/se/', fetch_redirect_response=False)

    def test_editorial_uses_the_current_role_not_the_token(self):
        from rest_framework_simplejwt.tokens import AccessToken
        tok = AccessToken.for_user(self.author)
        tok['role'] = 'se'                      # stale/forged role claim
        self.client.cookies['nux_access'] = str(tok)
        self.assertRedirects(self.client.get('/editorial/', secure=True), '/dashboard/', fetch_redirect_response=False)

    def test_dashboards_are_never_cached(self):
        self.as_user(self.se)
        res = self.client.get('/editorial/se/', secure=True)
        self.assertIn('no-store', res['Cache-Control'])

    def test_signup_cannot_create_editors_or_admins(self):
        import json
        from django.contrib.auth import get_user_model
        for i, role in enumerate(['se', 'ce', 'admin']):
            res = self.client.post('/auth/register-web/', json.dumps({
                'username': f'sneaky{i}', 'email': f'sneaky{i}@x.com', 'password1': 'pass12345', 'role': role,
            }), content_type='application/json', secure=True)
            self.assertEqual(res.status_code, 200, res.content)
            self.assertEqual(get_user_model().objects.get(username=f'sneaky{i}').role, 'reader')
        # Authors can still sign up as authors
        self.client.post('/auth/register-web/', json.dumps({
            'username': 'newauthor', 'email': 'na@x.com', 'password1': 'pass12345', 'role': 'author',
        }), content_type='application/json', secure=True)
        self.assertEqual(get_user_model().objects.get(username='newauthor').role, 'author')

    def test_app_signup_rejects_editor_roles(self):
        from apps.users.serializers import RegisterSerializer
        s = RegisterSerializer(data={'username': 'x1', 'email': 'x1@x.com', 'password1': 'Str0ng!pass9',
                                     'password2': 'Str0ng!pass9', 'role': 'ce', 'date_of_birth': '1995-01-01'})
        self.assertFalse(s.is_valid())
        self.assertIn('role', s.errors)


class DashboardRoutingTests(TestCase):
    """Everyone lands on their own dashboard — an author never ends up on an
    editor dashboard (or vice versa), whatever ?next= or old cookies say."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        U = get_user_model()
        self.author = U.objects.create_user(email='a@x.com', username='author', password='pass12345', role='author')
        self.se = U.objects.create_user(email='se@x.com', username='se', password='pass12345', role='se')
        self.reader = U.objects.create_user(email='r@x.com', username='reader', password='pass12345')

    def login_as(self, user):
        from rest_framework_simplejwt.tokens import AccessToken
        self.client.cookies['nux_access'] = str(AccessToken.for_user(user))

    def web_login(self, email, next_url=''):
        import json
        return self.client.post('/auth/login-web/', json.dumps({'email': email, 'password': 'pass12345', 'next': next_url}),
                                content_type='application/json', secure=True).json()

    def test_login_goes_to_own_dashboard_whatever_next_says(self):
        self.assertEqual(self.web_login('a@x.com', '/editorial/se/')['next'], '/dashboard/')
        self.assertEqual(self.web_login('a@x.com', '/editorial/ce/')['next'], '/dashboard/')
        self.assertEqual(self.web_login('a@x.com', '/master/')['next'], '/dashboard/')
        self.assertEqual(self.web_login('a@x.com', 'https://evil.example/x')['next'], '/dashboard/')
        self.assertEqual(self.web_login('se@x.com', '/dashboard/')['next'], '/editorial/se/')
        self.assertEqual(self.web_login('r@x.com')['next'], '/welcome/')
        # A safe page the account may open is still honoured
        self.assertEqual(self.web_login('a@x.com', '/explore/some-book/')['next'], '/explore/some-book/')

    def test_wrong_dashboard_sends_you_to_your_own(self):
        self.login_as(self.author)
        r = self.client.get('/editorial/se/', secure=True)
        self.assertEqual((r.status_code, r['Location']), (302, '/dashboard/'))
        self.assertEqual(self.client.get('/editorial/', secure=True)['Location'], '/dashboard/')
        self.assertEqual(self.client.get('/login/?next=/editorial/ce/', secure=True)['Location'], '/dashboard/')
        self.login_as(self.se)
        self.assertEqual(self.client.get('/dashboard/', secure=True)['Location'], '/editorial/se/')

    def test_role_changes_win_over_old_tokens(self):
        # Token minted while they were an SE; they're an author now
        self.login_as(self.se)
        self.se.role = 'author'
        self.se.save(update_fields=['role'])
        self.assertEqual(self.client.get('/editorial/', secure=True)['Location'], '/dashboard/')

    def test_dashboards_are_never_cached(self):
        self.login_as(self.author)
        r = self.client.get('/dashboard/', secure=True)
        self.assertIn('no-store', r['Cache-Control'])

    def test_signup_cannot_make_editors_or_admins(self):
        import json
        from django.contrib.auth import get_user_model
        for i, role in enumerate(['se', 'ce', 'admin']):
            self.client.post('/auth/register-web/', json.dumps({
                'username': f'sneaky{i}', 'email': f's{i}@x.com', 'password1': 'pass12345', 'role': role,
            }), content_type='application/json', secure=True)
            self.assertEqual(get_user_model().objects.get(username=f'sneaky{i}').role, 'reader')
        # App sign-up too
        from rest_framework.test import APIClient
        res = APIClient().post('/api/auth/dj/registration/', {
            'username': 'sneaky_app', 'email': 'sa@x.com', 'password1': 'Pass-word-123!', 'password2': 'Pass-word-123!',
            'role': 'ce', 'date_of_birth': '2000-01-01'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertFalse(get_user_model().objects.filter(username='sneaky_app', role='ce').exists())


@override_settings(INDEXNOW_KEY='abc123def456', CANONICAL_BASE='https://www.novelux.app')
class IndexNowTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from apps.stories.models import Story
        author = get_user_model().objects.create_user(email='a@x.com', username='amaka', password='x', role='author')
        self.live = Story.objects.create(author=author, title='Spare Luna', slug='spare-luna', status='ongoing')
        Story.objects.create(author=author, title='Draft', slug='draft-book', status='draft')

    def test_key_file(self):
        r = self.client.get('/abc123def456.txt')
        self.assertEqual((r.status_code, r.content), (200, b'abc123def456'))
        self.assertEqual(self.client.get('/wrongkey123.txt').status_code, 404)
        self.assertEqual(self.client.get('/robots.txt').status_code, 200)

    def test_submits_changed_public_pages_once(self):
        from unittest import mock
        from . import indexnow
        with mock.patch('novelux_web.indexnow.requests.post', return_value=SimpleNamespace(status_code=202, text='')) as post:
            self.assertEqual(indexnow.submit_changed(), '3 URL(s) submitted')
            body = post.call_args.kwargs['json']
            self.assertEqual(body['host'], 'www.novelux.app')
            self.assertEqual(body['keyLocation'], 'https://www.novelux.app/abc123def456.txt')
            self.assertIn('https://www.novelux.app/explore/spare-luna/', body['urlList'])
            self.assertFalse(any('draft-book' in u for u in body['urlList']))
            # Nothing changed since: nothing sent
            self.assertEqual(indexnow.submit_changed(), '0 URL(s) submitted')
            self.assertEqual(post.call_count, 1)

    @override_settings(INDEXNOW_KEY='')
    def test_off_without_a_key(self):
        from . import indexnow
        self.assertIn('skipped', indexnow.submit_changed())

    def test_sitemap_lists_author_pages(self):
        locs = [u['location'] for u in StaticViewSitemap().get_urls()]
        self.assertTrue(any(l.endswith('/author-benefits/') for l in locs))
        self.assertTrue(any(l.endswith('/support/') for l in locs))


@override_settings(CANONICAL_BASE='https://www.novelux.app', ALLOWED_HOSTS=['testserver', 'www.novelux.app'])
class SeoPagesTests(TestCase):
    """Genre pages, chapter descriptions, structured data and the sitemap."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from apps.chapters.models import Chapter
        from apps.stories.models import Genre, Story
        author = get_user_model().objects.create_user(email='a@x.com', username='amaka', password='x', role='author')
        self.genre = Genre.objects.create(name='Werewolf', slug='werewolf')
        self.book = Story.objects.create(author=author, title='Spare Luna', slug='spare-luna', status='ongoing',
                                         genre=self.genre, synopsis='An orphan wolf finds her mate.')
        Story.objects.create(author=author, title='Draft </script><script>alert(1)</script>', slug='draft-x',
                             status='ongoing', genre=self.genre)
        text = '<p>The moon rose red over the pack house that night.</p><p>Elena ran.</p>'
        c1 = Chapter.objects.create(story=self.book, title='Betrayal', chapter_number=1, content=text, is_published=True)
        c2 = Chapter.objects.create(story=self.book, title='Locked', chapter_number=2, content=text, is_published=True)
        Chapter.objects.filter(pk=c1.pk).update(is_locked=False)
        Chapter.objects.filter(pk=c2.pk).update(is_locked=True)

    def test_genre_page(self):
        r = self.client.get('/genres/werewolf/')
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn('<title>Free Werewolf Novels — Read Online | HuxNovel</title>', html)
        self.assertIn('href="/explore/spare-luna/"', html)
        self.assertIn('"@type": "ItemList"', html)
        self.assertEqual(self.client.get('/genres/nope/').status_code, 404)

    def test_chapter_has_its_own_description_and_data(self):
        html = self.client.get('/explore/spare-luna/chapter/1/').content.decode()
        self.assertIn('<meta name="description" content="The moon rose red over the pack house that night.', html)
        self.assertIn('"@type": "Chapter"', html)
        self.assertIn('"@type": "BreadcrumbList"', html)
        self.assertIn('https://www.novelux.app/genres/werewolf/', html)

    def test_book_page_shows_the_opening_and_links_the_genre(self):
        html = self.client.get('/explore/spare-luna/').content.decode()
        self.assertIn('Read the Opening', html)
        self.assertIn('The moon rose red over the pack house', html)
        self.assertIn('href="/genres/werewolf/"', html)

    def test_sitemap_index_lists_free_chapters_and_genres(self):
        index = self.client.get('/sitemap.xml').content.decode()
        self.assertIn('<loc>https://www.novelux.app/sitemap-chapters.xml</loc>', index)
        chapters = self.client.get('/sitemap-chapters.xml').content.decode()
        self.assertIn('/explore/spare-luna/chapter/1/', chapters)
        self.assertIn('/explore/spare-luna/chapter/2/', chapters)               # locked, but has a teaser
        self.assertIn('/genres/werewolf/', self.client.get('/sitemap-genres.xml').content.decode())

    def test_explore_data_cannot_close_the_script_tag(self):
        html = self.client.get('/explore/').content.decode()
        self.assertNotIn('</script><script>alert(1)', html)
        self.assertIn('href="/genres/werewolf/"', html)

    def test_unknown_or_hidden_book_is_a_404_not_a_copy_of_explore(self):
        from apps.stories.models import Story
        Story.objects.filter(slug='draft-x').update(status='draft')
        for slug in ('no-such-book', 'draft-x'):
            r = self.client.get(f'/explore/{slug}/')
            self.assertEqual(r.status_code, 404, slug)
            self.assertIn('Explore Stories', r.content.decode())
        self.assertEqual(self.client.get('/explore/spare-luna/').status_code, 200)

    def test_locked_chapter_shows_only_a_teaser(self):
        from apps.chapters.models import Chapter
        opening = ' '.join(f'w{i}' for i in range(120))
        secret = 'SECRET-PAID-SCENE ' * 200
        Chapter.objects.filter(chapter_number=2).update(content=f'<p>{opening}.</p><p>More {opening}.</p><p>{secret}</p>')
        html = self.client.get('/explore/spare-luna/chapter/2/').content.decode()
        self.assertIn('w0 w1 w2', html)                         # the opening is shown
        self.assertNotIn('SECRET-PAID-SCENE', html)             # the paid part never leaves the server
        self.assertNotIn('noindex', html)                       # indexable now
        self.assertIn('"isAccessibleForFree": false', html)
        self.assertIn('Continue reading in the app', html)
        # A locked chapter without text stays out of the index
        Chapter.objects.filter(chapter_number=2).update(content='')
        self.assertIn('noindex', self.client.get('/explore/spare-luna/chapter/2/').content.decode())

    def test_teaser_cuts_one_long_paragraph(self):
        from .views import _teaser
        long = ' '.join(['Word'] * 100) + '. ' + ' '.join(['more'] * 400)
        out = _teaser([long])
        self.assertEqual(len(out), 1)
        self.assertLessEqual(len(out[0].split()), 171)
        self.assertEqual(_teaser(['Short one.', 'Two.']), ['Short one.', 'Two.'])

    def test_home_structured_data_uses_the_canonical_host_and_a_real_search(self):
        html = self.client.get('/').content.decode()
        self.assertIn('"url": "https://www.novelux.app/"', html)
        self.assertIn('"target": "https://www.novelux.app/explore/?q={search_term_string}"', html)
        self.assertIn('"alternateName": ["NoveluX", "Novelux"]', html)


@override_settings(COPYRIGHT_NOTICE_EMAILS='copyright@x.com')
class DmcaNoticeTests(TestCase):
    GOOD = {'kind': 'takedown', 'full_name': 'Ada Obi', 'email': 'ada@x.com', 'phone': '+234 800',
            'address': '1 Marina, Lagos', 'original_work': 'My novel "Moonbound" (ISBN 123)',
            'content_urls': 'https://www.novelux.app/explore/copied-book/', 'sworn_good_faith': 'on',
            'sworn_accuracy': 'on', 'signature': 'Ada Obi'}

    def setUp(self):
        from django.core.cache import cache
        cache.clear()       # the per-connection limit is kept in the cache

    def test_page_loads_in_both_modes(self):
        self.assertContains(self.client.get('/dmca/'), 'Submit a DMCA notice')
        self.assertContains(self.client.get('/dmca/?type=counter'), 'consent to the jurisdiction')

    def test_valid_notice_is_saved_and_emailed(self):
        from django.core import mail
        from apps.stories.models import CopyrightNotice
        r = self.client.post('/dmca/', self.GOOD)
        self.assertContains(r, 'Notice received')
        n = CopyrightNotice.objects.get()
        self.assertEqual((n.kind, n.status), ('takedown', 'new'))
        self.assertContains(r, n.reference)
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['ada@x.com', 'copyright@x.com'])

    def test_incomplete_notice_is_rejected(self):
        from apps.stories.models import CopyrightNotice
        bad = {**self.GOOD, 'sworn_accuracy': '', 'content_urls': 'somewhere else', 'signature': 'A.O.'}
        r = self.client.post('/dmca/', bad)
        self.assertEqual(r.status_code, 400)
        for msg in ('Both statements are required', 'link(s) on HuxNovel', 'exactly as above'):
            self.assertContains(r, msg, status_code=400)
        r = self.client.post('/dmca/', {**self.GOOD, 'kind': 'counter'})
        self.assertContains(r, 'must include this consent', status_code=400)
        self.assertFalse(CopyrightNotice.objects.exists())

    def test_bots_and_floods_are_stopped(self):
        from django.core.cache import cache
        from apps.stories.models import CopyrightNotice
        cache.clear()
        self.client.post('/dmca/', {**self.GOOD, 'website': 'spam.example'})
        self.assertFalse(CopyrightNotice.objects.exists())
        for _ in range(5):
            self.client.post('/dmca/', self.GOOD)
        self.assertEqual(self.client.post('/dmca/', self.GOOD).status_code, 429)
        self.assertEqual(CopyrightNotice.objects.count(), 5)


class ErrorPagesTests(TestCase):
    def test_unknown_page_is_branded_404_and_api_gets_json(self):
        r = self.client.get('/no-such-page-xyz/')
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, 'Page not found', status_code=404)
        self.assertContains(r, 'href="/explore/"', status_code=404)
        r = self.client.get('/api/no-such-endpoint-xyz/')
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()['status'], 404)

    def test_every_handler_renders(self):
        from django.test import RequestFactory
        from . import errors
        rf = RequestFactory()
        for handler, code in ((errors.bad_request, 400), (errors.permission_denied, 403),
                              (errors.page_not_found, 404), (errors.server_error, 500), (errors.csrf_failure, 403)):
            r = handler(rf.get('/some/page/')) if handler is errors.server_error else handler(rf.get('/some/page/'), None)
            self.assertEqual(r.status_code, code)
            self.assertIn(b'HuxNovel', r.content)
            self.assertIn(b'noindex', r.content)
        r = errors.server_error(rf.get('/api/stories/'))
        self.assertEqual((r.status_code, r['Content-Type']), (500, 'application/json'))

    def test_a_crash_shows_the_500_page(self):
        from unittest import mock
        self.client.raise_request_exception = False
        with mock.patch('novelux_web.views.render', side_effect=RuntimeError('boom')):
            r = self.client.get('/faq/')
        self.assertEqual(r.status_code, 500)
        self.assertContains(r, 'Something went wrong', status_code=500)
        self.assertContains(r, 'Try again', status_code=500)


class MailRelayTests(TestCase):
    """deploy/truehost_mail_relay/passenger_wsgi.py (standard-library WSGI app)."""

    def setUp(self):
        import importlib.util, os, tempfile
        from pathlib import Path
        path = Path(__file__).resolve().parent.parent / 'deploy' / 'truehost_mail_relay' / 'passenger_wsgi.py'
        spec = importlib.util.spec_from_file_location('mail_relay_app', path)
        self.app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.app)
        self.app.COUNTER = os.path.join(tempfile.mkdtemp(), 'sent')
        self.env = {'RELAY_SECRET': 's' * 32, 'SMTP_PASSWORD': 'pw'}
        self.sent = []
        relay = self

        class FakeSMTP:
            def __init__(self, *a, **k): pass
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def login(self, user, pw): relay.login = (user, pw)
            def send_message(self, msg, to_addrs=None): relay.sent.append((msg, to_addrs))
        self.app.smtplib.SMTP_SSL = FakeSMTP

    def call(self, path, body=None, secret=None, method='POST'):
        import io, json, os
        from unittest import mock
        from wsgiref.util import setup_testing_defaults
        raw = json.dumps(body).encode() if body is not None else b''
        environ = {'PATH_INFO': path, 'REQUEST_METHOD': method, 'CONTENT_LENGTH': str(len(raw)),
                   'wsgi.input': io.BytesIO(raw)}
        if secret:
            environ['HTTP_AUTHORIZATION'] = f'Bearer {secret}'
        setup_testing_defaults(environ)
        out = {}
        with mock.patch.dict(os.environ, self.env):
            data = b''.join(self.app.application(environ, lambda s, h: out.update(status=s)))
        return int(out['status'][:3]), json.loads(data)

    GOOD = {'to': ['ada@x.com'], 'subject': 'Hello', 'text': 'Plain', 'html': '<b>Rich</b>', 'from_name': 'HuxNovel'}

    def test_health_and_auth(self):
        self.assertEqual(self.call('/mail-relay/health', method='GET'), (200, {'ok': True, 'service': 'huxnovel-mail-relay'}))
        self.assertEqual(self.call('/mail-relay/send', self.GOOD)[0], 401)
        status, data = self.call('/mail-relay/send', self.GOOD, secret='wrong')
        self.assertEqual((status, data['reason']), (401, 'secret does not match'))
        self.assertEqual(self.call('/mail-relay/send', self.GOOD)[1]['reason'], 'no secret received')
        self.assertEqual(self.sent, [])

    def test_secret_in_x_relay_secret_header(self):
        import io, json, os
        from unittest import mock
        from wsgiref.util import setup_testing_defaults
        raw = json.dumps(self.GOOD).encode()
        environ = {'PATH_INFO': '/send', 'REQUEST_METHOD': 'POST', 'CONTENT_LENGTH': str(len(raw)),
                   'wsgi.input': io.BytesIO(raw), 'HTTP_X_RELAY_SECRET': 's' * 32}
        setup_testing_defaults(environ)
        out = {}
        with mock.patch.dict(os.environ, self.env):
            self.app.application(environ, lambda st, h: out.update(status=st))
        self.assertTrue(out['status'].startswith('200'))
        self.assertEqual(len(self.sent), 1)

    def test_sends_from_the_mailbox_only(self):
        status, data = self.call('/mail-relay/send', {**self.GOOD, 'from_name': 'Evil\r\nBcc: x@y.com'}, secret='s' * 32)
        self.assertEqual((status, data['ok']), (200, True))
        msg, to = self.sent[0]
        self.assertEqual(to, ['ada@x.com'])
        self.assertIn('<noreply@novelux.app>', msg['From'])
        self.assertNotIn('\n', msg['From'])
        self.assertEqual(self.login, ('noreply@novelux.app', 'pw'))
        self.assertIn('<b>Rich</b>', msg.as_string())

    def test_rejects_bad_requests_and_floods(self):
        s = 's' * 32
        self.assertEqual(self.call('/mail-relay/send', {**self.GOOD, 'to': ['not-an-email']}, secret=s)[0], 400)
        self.assertEqual(self.call('/mail-relay/send', {**self.GOOD, 'subject': ''}, secret=s)[0], 400)
        self.app.MAX_PER_HOUR = 2
        codes = [self.call('/mail-relay/send', self.GOOD, secret=s)[0] for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])


@override_settings(EMAIL_BACKEND='novelux_web.mail_relay.RelayEmailBackend',
                   MAIL_RELAY_URL='https://relay.novelux.app/', MAIL_RELAY_SECRET='k' * 32)
class RelayEmailBackendTests(TestCase):
    def test_django_email_goes_to_the_relay(self):
        from unittest import mock
        from django.core.mail import EmailMultiAlternatives
        with mock.patch('novelux_web.mail_relay.requests.post',
                        return_value=SimpleNamespace(status_code=200, text='{"ok":true}')) as post:
            m = EmailMultiAlternatives('Reset your password', 'Plain body', 'HuxNovel <noreply@novelux.app>',
                                       ['ada@x.com'], bcc=['log@x.com'], reply_to=['help@novelux.app'])
            m.attach_alternative('<p>HTML body</p>', 'text/html')
            m.attach('note.txt', 'hello', 'text/plain')
            self.assertEqual(m.send(), 1)
        url, kw = post.call_args.args[0], post.call_args.kwargs
        self.assertEqual(url, 'https://relay.novelux.app/send')
        self.assertEqual(kw['headers']['Authorization'], 'Bearer ' + 'k' * 32)
        p = kw['json']
        self.assertEqual(p['to'], ['ada@x.com', 'log@x.com'])
        self.assertEqual((p['text'], p['html'], p['from_name']), ('Plain body', '<p>HTML body</p>', 'HuxNovel'))
        self.assertEqual(p['attachments'][0]['filename'], 'note.txt')

    def test_failures_are_reported(self):
        from unittest import mock
        from django.core.mail import send_mail
        with mock.patch('novelux_web.mail_relay.requests.post',
                        return_value=SimpleNamespace(status_code=502, text='mailbox login failed')):
            with self.assertRaises(RuntimeError):
                send_mail('Hi', 'Body', None, ['ada@x.com'])
            self.assertEqual(send_mail('Hi', 'Body', None, ['ada@x.com'], fail_silently=True), 0)


class MailRelayEnvFileTests(TestCase):
    def test_settings_can_come_from_relay_env(self):
        import importlib.util, os, shutil, tempfile
        from pathlib import Path
        from unittest import mock
        src = Path(__file__).resolve().parent.parent / 'deploy' / 'truehost_mail_relay' / 'passenger_wsgi.py'
        d = tempfile.mkdtemp()
        shutil.copy(src, os.path.join(d, 'passenger_wsgi.py'))
        with open(os.path.join(d, 'relay.env'), 'w') as f:
            f.write('# relay settings\nRELAY_SECRET="' + 'z' * 30 + '"\nSMTP_PASSWORD = pw\n')
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('RELAY_SECRET', None)
            os.environ.pop('SMTP_PASSWORD', None)
            spec = importlib.util.spec_from_file_location('relay_env_app', os.path.join(d, 'passenger_wsgi.py'))
            app = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(app)
            self.assertEqual(os.environ['RELAY_SECRET'], 'z' * 30)
            self.assertEqual(os.environ['SMTP_PASSWORD'], 'pw')


class AuthorGuideTests(TestCase):
    def test_guide_uses_live_figures(self):
        from apps.stories.models import PlatformSettings
        r = self.client.get('/author-guide/')
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn('<title>Author Writing Guide – HuxNovel</title>', html)
        self.assertIn('5 chapters', html)                       # default contract threshold
        self.assertIn('50,000+', html)                          # promotion suggestion length
        self.assertIn('150,000 words', html)                    # long-story bonus
        self.assertIn('20 coins', html)
        self.assertIn('$50 at $100 in royalties and $120 at $500', html)
        PlatformSettings.objects.filter(pk=1).update(review_threshold=8)
        self.assertIn('8 chapters', self.client.get('/author-guide/').content.decode())

    def test_guide_is_linked_and_in_the_sitemap(self):
        self.assertIn('/author-guide/', self.client.get('/content-guidelines/').content.decode())
        self.assertIn('/author-guide/', self.client.get('/sitemap-static.xml').content.decode())
