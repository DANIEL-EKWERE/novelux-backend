from django.contrib import admin
from django.urls import path, include, re_path
from apps.analytics import cron as analytics_cron
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from novelux_web import indexnow, views as web_views
from novelux_web.sitemaps import (StaticViewSitemap, ArticleSitemap, StorySitemap, ChapterSitemap, GenreSitemap,
                                  sitemap_index)

_sitemaps = {
    'static':   StaticViewSitemap,
    'genres':   GenreSitemap,
    'articles': ArticleSitemap,
    'stories':  StorySitemap,
    'chapters': ChapterSitemap,
}

urlpatterns = [
    # SEO
    # An index of per-section sitemaps, so big sections (chapters) page properly
    path('sitemap.xml', sitemap_index, {'sitemaps': _sitemaps}),
    path('sitemap-<section>.xml', sitemap, {'sitemaps': _sitemaps}, name='sitemap-section'),
    path('robots.txt',  TemplateView.as_view(template_name='robots.txt', content_type='text/plain')),

    # AdMob authorised sellers — must sit at the domain root to be found.
    path('app-ads.txt', TemplateView.as_view(template_name='app-ads.txt', content_type='text/plain')),

    # Deep link verification (Android App Links / iOS Universal Links)
    path('.well-known/assetlinks.json', web_views.well_known_assetlinks),
    path('.well-known/apple-app-site-association', web_views.well_known_apple_app_site_association),

    #home page
    path('', include('novelux_web.urls')),

    #admin dashboard
    path('admin/novelux/database/', admin.site.urls),

    # API schema & docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/',   SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),

    # Auth
    path('api/auth/',         include('apps.users.urls')),
    path('api/auth/social/',  include('allauth.socialaccount.urls')),
    path('api/auth/dj/',      include('dj_rest_auth.urls')),
    path('api/auth/dj/registration/', include('dj_rest_auth.registration.urls')),

    # Core features
    path('api/stories/',      include('apps.stories.urls')),
    path('api/chapters/',     include('apps.chapters.urls')),
    path('api/coins/',        include('apps.coins.urls')),
    path('api/audio/',        include('apps.audio.urls')),
    path('api/comments/',     include('apps.comments.urls')),
    path('api/tips/',         include('apps.tips.urls')),
    path('api/branching/',    include('apps.branching.urls')),
    path('api/notifications/',include('apps.notifications.urls')),
    path('api/stories/reviews/', include('apps.reviews.urls')),
    path('api/editorial/',    include('apps.editorial.urls')),  # AE/SE/CE editorial workflow
    path('api/blog/',         include('apps.blog.urls')),       # SE-authored blog / learning content
    path('api/master/',       include('apps.analytics.urls')),  # owner's master dashboard (admins only)
    path('api/investor/',     include('apps.analytics.investor_urls')),  # investor dashboard (read-only totals)
    path('api/social/',       include('apps.social.urls')),
    path('api/promos/',       include('apps.promos.urls')),
    path('api/promotion/',    include('apps.promotion.urls')),  # Promotion team dashboard API     # book promotions on app open     # team posting to social media
    # Scheduled jobs without a Celery worker (called by an outside scheduler)
    path('api/cron/run/',     analytics_cron.cron_run),
    path('api/cron/ping/',    analytics_cron.cron_ping),
    
     # Reading sessions & schedule (add to coins urls, NOT a separate file)
    path('api/reading/', include('apps.coins.reading_urls')),

    path('api/users/', include('apps.users.profile_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# IndexNow key file (/<key>.txt) — last, so it never shadows another route
urlpatterns += [re_path(r'^(?P<key_name>[A-Za-z0-9-]{8,128})\.txt$', indexnow.key_file)]

# Branded error pages (JSON for /api/) — used when DEBUG is off
handler400 = 'novelux_web.errors.bad_request'
handler403 = 'novelux_web.errors.permission_denied'
handler404 = 'novelux_web.errors.page_not_found'
handler500 = 'novelux_web.errors.server_error'
