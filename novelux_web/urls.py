from django.urls import path
from . import views

app_name = 'novelux'

urlpatterns = [
    # ── Public pages ──────────────────────────────────────────────────────────
    path('',                         views.index,               name='index'),
    path('articles/',                views.articles_page,       name='articles'),
    path('articles/<slug:slug>/',    views.article_detail,      name='article_detail'),
    path('become-author/',           views.become_author,       name='become_author'),
    path('author-benefits/',         views.author_benefits,     name='author_benefits'),
    path('faq/',                     views.faq,                 name='faq'),
    path('support/',                 views.support,             name='support'),
    path('privacy/',                 views.privacy,             name='privacy'),
    path('terms/',                   views.terms,               name='terms'),
    path('cookies/',                 views.cookies_page,        name='cookies'),
    path('content-guidelines/',      views.content_guidelines,  name='content_guidelines'),
    path('author-guide/',            views.author_guide,        name='author_guide'),
    path('copyright-policy/',        views.copyright_policy,    name='copyright_policy'),
    path('dmca/',                    views.dmca_notice,         name='dmca'),

    # ── Auth pages ────────────────────────────────────────────────────────────
    path('login/',                                views.login_page,            name='login'),
    path('register/',                             views.register_page,         name='register'),
    path('logout/',                               views.logout_view,           name='logout'),
    path('forgot-password/',                      views.forgot_password_page,  name='forgot_password'),
    path('reset-password/<str:uidb64>/<str:token>/', views.reset_password_page, name='reset_password'),

    # ── Auth AJAX (called by JS, returns JSON) ────────────────────────────────
    path('auth/login-web/',          views.ajax_login,              name='ajax_login'),
    path('auth/register-web/',       views.ajax_register,           name='ajax_register'),
    path('auth/google-web/',         views.ajax_google_auth,        name='ajax_google'),
    path('auth/refresh-web/',        views.ajax_refresh_token,      name='ajax_refresh'),
    path('auth/forgot-password/',    views.ajax_forgot_password,    name='ajax_forgot_password'),
    path('auth/reset-password/',     views.ajax_reset_password,     name='ajax_reset_password'),

    # ── Author dashboard ──────────────────────────────────────────────────────
    path('dashboard/',               views.author_dashboard,    name='dashboard'),
    path('welcome/',                 views.welcome,             name='welcome'),
    path('author/onboarding/',       views.author_onboarding,   name='author_onboarding'),

    # ── Editor dashboards (role-gated: ae / se / ce) ──────────────────────────
    path('editorial/',               views.editor_login_redirect, name='editorial_redirect'),
    path('editorial/se/',            views.se_dashboard,          name='se_dashboard'),
    path('editorial/ce/',            views.ce_dashboard,          name='ce_dashboard'),

    # ── Owner's master dashboard (superusers / admins) ───────────────────────
    path('master/',                  views.master_dashboard,      name='master_dashboard'),
    path('master/token/',            views.master_token,          name='master_token'),
    path('investor/',                views.investor_dashboard,    name='investor_dashboard'),
    path('social/',                  views.social_dashboard,      name='social_dashboard'),
    path('promotions/',              views.promos_dashboard,      name='promos_dashboard'),
    path('promotion/',               views.promotion_dashboard,   name='promotion_dashboard'),

    # ── Editor onboarding invites ────────────────────────────────────────────
    path('editorial/invite/create/',              views.ce_invite_create_web,  name='invite_create'),
    path('editorial/invite/<str:token>/',         views.editor_invite_page,    name='invite_accept'),

    # ── Story explorer ────────────────────────────────────────────────────────
    path('explore/',                              views.explore_stories,     name='explore'),
    path('genres/<slug:slug>/',                   views.genre_page,          name='genre_page'),
    path('explore/<slug:slug>/',                  views.story_preview,       name='story_preview'),
    path('explore/<slug:slug>/chapter/',          views.explore_chapter_api, name='explore_chapter_api'),
    path('explore/<slug:slug>/chapter/<int:number>/', views.book_chapter,   name='book_chapter'),

    # ── Shared story links (from the mobile app's share sheet) ────────────────
    path('story/<slug:slug>/',                    views.story_share,         name='story_share'),

    # ── APK download ──────────────────────────────────────────────────────────
    path('download/apk/',            views.download_apk,        name='download_apk'),

    # ── AJAX helpers ──────────────────────────────────────────────────────────
    path('book-request/',            views.book_request_web,    name='book_request'),
    path('my-books/<slug:slug>/contract/', views.contract_sign_page, name='contract_sign'),
    path('newsletter/',              views.newsletter_signup,   name='newsletter'),

    # ── KYC ───────────────────────────────────────────────────────────────────
    path('author/kyc/',              views.author_kyc_page,     name='author_kyc'),
    path('author/kyc/submit/',       views.ajax_kyc_submit,     name='ajax_kyc_submit'),
]