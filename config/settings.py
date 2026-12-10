import json
import os
from pathlib import Path
from decouple import config
from datetime import timedelta

import dj_database_url

import firebase_admin
from firebase_admin import credentials

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-me-in-production')
# Off unless the environment says otherwise (set DEBUG=True only in a local .env)
DEBUG = config('DEBUG', default=False, cast=bool)
#ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='*').split(',')
ALLOWED_HOSTS = [
    'novelux-backend.onrender.com',
    'localhost',
    '127.0.0.1',
    'novelux.onrender.com',
    'novelux.app',
    'www.novelux.app',
]

DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'django.contrib.sitemaps',
    'django.contrib.humanize',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework.authtoken',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'allauth.socialaccount.providers.facebook',
    'dj_rest_auth',
    'dj_rest_auth.registration',
    'django_filters',
    'drf_spectacular',
    'storages',
    'ckeditor',
    'anymail',
]

LOCAL_APPS = [
    'apps.users',
    'apps.stories',
    'apps.chapters',
    'apps.coins',
    'apps.audio',
    'apps.comments',
    'apps.tips',
    'apps.branching',
    'apps.notifications',
    'apps.reviews',
    'apps.editorial',      # Editorial hierarchy — AE / SE / CE
    'apps.blog',           # SE-authored blog / learning content
    'apps.analytics',
    'apps.social',
    'apps.promos',
    'apps.promotion',      # Promotion team: shelves, scheduled placements         # Book promotions shown when the app opens         # Posting to HuxNovel's social accounts      # Visitor tracking
    'novelux_web',

]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'config.ratelimit.AuthRateLimitMiddleware',   # login / sign-up / reset limits
    'novelux_web.middleware.CanonicalHostRedirectMiddleware',
    'novelux_web.middleware.FreshAccessCookieMiddleware',
    'novelux_web.middleware.NoStoreDashboardsMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'apps.analytics.middleware.AnalyticsMiddleware',
    'apps.stories.middleware.RequestContextMiddleware',
]

# Path to the directory containing GeoLite2-City.mmdb
# Download free from https://dev.maxmind.com/geoip/geolite2-free-geolocation-data
GEOIP_PATH = BASE_DIR / 'geoip'

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'novelux_web.context_processors.site_globals',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
     'default': {
         'ENGINE': 'django.db.backends.postgresql',
         'NAME': 'postgres',#'novelux_backend',#config('m DB_NAME', default='novelplatform'),
         'USER': 'postgres',#config('DB_USER', default='postgres'),
         'PASSWORD': 'MKPOIKANA1dt',#config('DB_PASSWORD', default='password'),
         'HOST': 'database-1.cdcs8iswifke.eu-north-1.rds.amazonaws.com',#config('DB_HOST', default='localhost'),
         'PORT': '5432',#config('DB_PORT', default='5432'),
         # Reuse connections across requests instead of a new TLS handshake
         # to RDS each time; health checks drop connections that went stale.
         'CONN_MAX_AGE': 30,
         'CONN_HEALTH_CHECKS': True,
     }
 }
'''
you'll make some modifications
1. the ability set the boolean fields like editor's pick trending etc, comment out from the se dashbaord, only CE can do that, not add all the sections you've added as a field along others, they are for promotion.

the flow is this, the SE submits a promotion request to the CE, the CE now will be the one to tick to those sections.
shorebird release android --artifact=apk
the intension is that, when the CE ticks them in those sections for the purpose of promotion, after a certain period if time let's say a week
'''

# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
        
#     }
# }

# DATABASES = {
#     'default': dj_database_url.parse("postgresql://novelux_db_user:o1efbmKLxGZ6w0KvVw42fSGNlJOTN5pR@dpg-d6sq2895pdvs73e0dfs0-a.oregon-postgres.render.com/novelux_db")
# }

AUTH_USER_MODEL = 'users.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# firebase messgging config


# Canonical public host — every SEO signal (canonical tags, sitemap, og:url,
# host redirect) derives from this. Templates historically hardcoded the apex
# domain, so the apex is the canonical choice.
SITE_DOMAIN = config('SITE_DOMAIN', default='novelux.app')
SITE_URL = config('SITE_URL', default=f'https://{SITE_DOMAIN}')


def _canonical_site_base():
    """The public base URL search engines should index. Rejects hosting/dev
    hosts (onrender, localhost) even if SITE_URL is misconfigured to one."""
    from urllib.parse import urlparse
    for candidate in (SITE_URL, f'https://{SITE_DOMAIN}'):
        parsed = urlparse(candidate if '://' in candidate else f'https://{candidate}')
        host = (parsed.netloc or parsed.path).strip('/').split(':')[0].lower()
        if not host or host in {'example.com', 'localhost', '127.0.0.1', '0.0.0.0'}:
            continue
        if host.endswith('.onrender.com') or host.endswith('.render.com'):
            continue
        return f'https://{host}'
    return 'https://novelux.app'


CANONICAL_BASE = _canonical_site_base()

# IndexNow (Bing, Yandex…): any 8–128 letters/digits/dashes; served at /<key>.txt
INDEXNOW_KEY = config('INDEXNOW_KEY', default='')

# Where /dmca/ notices are emailed (comma-separated); superusers when empty
COPYRIGHT_NOTICE_EMAILS = config('COPYRIGHT_NOTICE_EMAILS', default='copyright@novelux.app')

# cred_path = os.path.join(BASE_DIR, 'novelux-credentials.json')

# cred = credentials.Certificate(cred_path)
# firebase_admin.initialize_app(cred)
# json.loads(os.getenv('FIREBASE_CONFIG'))
# FIREBASE_CREDENTIALS_PATH = os.path.join(BASE_DIR, 'novelux-1a13a-firebase-adminsdk-fbsvc-efebcdc03d.json')


GOOGLE_ANDROID_CLIENT_ID = '302060725266-pu3ql5kg9q4puq6k2inmn52qljf1j35k.apps.googleusercontent.com'
#'302060725266-si3i60jiots71onc2o075ta6c63gnkfu.apps.googleusercontent.com'
GOOGLE_IOS_CLIENT_ID = '302060725266-8r9c6525a9c810f75geigek68a5339u6.apps.googleusercontent.com'
GOOGLE_WEB_CLIENT_ID = '302060725266-8lm05k7jgm0dlbl1p2ht5hkfifdg1cq8.apps.googleusercontent.com'


_firebase_raw = os.getenv('FIREBASE_CONFIG', '')
try:
    FIREBASE_CREDENTIALS_PATH = json.loads(_firebase_raw) if _firebase_raw.strip().startswith('{') else {}
except (json.JSONDecodeError, AttributeError):
    FIREBASE_CREDENTIALS_PATH = {}

AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
AWS_S3_REGION_NAME = 'eu-north-1'  # Your RDS region

DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
AWS_S3_CUSTOM_DOMAIN = f'{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com'

GOOGLE_CLIENT_IDS = [
    os.environ.get('GOOGLE_ANDROID_CLIENT_ID'),
    os.environ.get('GOOGLE_WEB_CLIENT_ID'),
    os.environ.get('GOOGLE_IOS_CLIENT_ID'),
]
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
# STATIC_ROOT = os.path.join(BASE_DIR,'static')
'''
this shouldn't be here

# STATICFILES_DIRS = [
#    os.path.join(BASE_DIR, 'static')
# ]
STATIC_ROOT = os.path.join(BASE_DIR,'static')

'''

STATICFILES_DIRS = [BASE_DIR/ 'static']




'''
on the story preview on the site you did, let the whole of chapter 1 be free a
'''

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
SITE_ID = 1

# ── REST Framework ──────────────────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.FormParser',
        'rest_framework.parsers.MultiPartParser',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ),
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
    # Rate limits for the whole API (see config/ratelimit.py). Generous on
    # purpose — many mobile users share one carrier IP.
    'DEFAULT_THROTTLE_CLASSES': [
        'config.ratelimit.AnonBurstThrottle',
        'config.ratelimit.UserBurstThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '300/min',   # per IP, signed-out
        'user': '600/min',   # per account
    },
}

# ── JWT ──────────────────────────────────────────────────────────────────────
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(weeks=50),
    'REFRESH_TOKEN_LIFETIME': timedelta(weeks=300),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# ── CORS ─────────────────────────────────────────────────────────────────────
"""
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', default='https://novelux-backend.onrender.com').split(',')
CORS_ALLOW_CREDENTIALS = True
"""
CORS_ALLOWED_ORIGINS = [
    "https://novelux-backend.onrender.com",
    "https://novelux.onrender.com",
    "https://novelux.app",
    "https://www.novelux.app",
]

CORS_ALLOW_CREDENTIALS = True


# ── Allauth / Social Auth ────────────────────────────────────────────────────
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]
ACCOUNT_USER_MODEL_USERNAME_FIELD = 'username'
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_USERNAME_REQUIRED = True
ACCOUNT_AUTHENTICATION_METHOD = 'email'
ACCOUNT_EMAIL_VERIFICATION = 'optional'

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
        'APP': {
            'client_id': config('GOOGLE_CLIENT_ID', default=''),
            'secret': config('GOOGLE_CLIENT_SECRET', default=''),
        }
    },
    'facebook': {
        'METHOD': 'oauth2',
        'SCOPE': ['email', 'public_profile'],
        'APP': {
            'client_id': config('FACEBOOK_APP_ID', default=''),
            'secret': config('FACEBOOK_APP_SECRET', default=''),
        }
    }
}

REST_AUTH = {
    'USE_JWT': True,
    'JWT_AUTH_COOKIE': 'novel-auth',
    'JWT_AUTH_REFRESH_COOKIE': 'novel-refresh-token',
    'REGISTER_SERIALIZER': 'apps.users.serializers.RegisterSerializer',
}

# ── Redis & Celery ───────────────────────────────────────────────────────────
REDIS_URL = config('REDIS_URL', default='redis://localhost:6379/0')

# CACHES = {
#     'default': {
#         'BACKEND': 'django_redis.cache.RedisCache',
#         'LOCATION': REDIS_URL,
#         'OPTIONS': {'CLIENT_CLASS': 'django_redis.client.DefaultClient'},
#     }
# }


CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

#CELERY_BROKER_URL = REDIS_URL

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
# There is no Celery worker or Redis on Render, so tasks run right away in the
# request (as they always have). Set CELERY_TASK_ALWAYS_EAGER=False only once a
# worker and REDIS_URL are set up. Kept separate from DEBUG on purpose.
CELERY_TASK_ALWAYS_EAGER = config('CELERY_TASK_ALWAYS_EAGER', default=True, cast=bool)
# In production a failing task (e.g. a push) is logged instead of failing the request
CELERY_TASK_EAGER_PROPAGATES = DEBUG

# Scheduled jobs without celery beat: an outside scheduler calls
# /api/cron/run/?key=<CRON_SECRET> every hour (apps/analytics/cron.py).
# Leave CRON_SECRET empty to keep that URL switched off.
CRON_SECRET = config('CRON_SECRET', default='')


# CELERY_RESULT_BACKEND = REDIS_URL
# CELERY_ACCEPT_CONTENT = ['json']
# CELERY_TASK_SERIALIZER = 'json'

# ── AWS S3 Storage ───────────────────────────────────────────────────────────
USE_S3 = config('USE_S3', default=False, cast=bool)
if USE_S3:
    AWS_ACCESS_KEY_ID = config('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = config('AWS_SECRET_ACCESS_KEY')
    AWS_STORAGE_BUCKET_NAME = config('AWS_STORAGE_BUCKET_NAME')
    AWS_S3_REGION_NAME = config('AWS_S3_REGION_NAME', default='us-east-1')
    AWS_DEFAULT_ACL = 'public-read'
    AWS_S3_CUSTOM_DOMAIN = f'{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com'
    DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
    MEDIA_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/media/'

# ── Stripe ───────────────────────────────────────────────────────────────────
STRIPE_PUBLIC_KEY = config('STRIPE_PUBLIC_KEY', default='')
STRIPE_SECRET_KEY = config('STRIPE_SECRET_KEY', default='')
STRIPE_WEBHOOK_SECRET = config('STRIPE_WEBHOOK_SECRET', default='')

# ── In-App Purchase (IAP) ─────────────────────────────────────────────────────
# Apple: shared secret from App Store Connect → My Apps → In-App Purchases
APPLE_IAP_SHARED_SECRET = config('APPLE_IAP_SHARED_SECRET', default='')
# Google: service account JSON key (paste full JSON as a single-line env var)
GOOGLE_PLAY_SERVICE_ACCOUNT_JSON = config('GOOGLE_PLAY_SERVICE_ACCOUNT_JSON', default='')
GOOGLE_PLAY_PACKAGE_NAME = config('GOOGLE_PLAY_PACKAGE_NAME', default='com.novelux.app')

# ── RevenueCat ────────────────────────────────────────────────────────────────
# Secret API key (sk_…) from RevenueCat → Project settings → API keys
REVENUECAT_SECRET_KEY = config('REVENUECAT_SECRET_KEY', default='')
# Authorization header value configured on the webhook in the RevenueCat dashboard
REVENUECAT_WEBHOOK_AUTH = config('REVENUECAT_WEBHOOK_AUTH', default='')

# ── Coin System ──────────────────────────────────────────────────────────────
COIN_PACKAGES = [
    {'id': 'coins_100',  'coins': 100,  'price_usd': 0.99,  'label': '100 Coins'},
    {'id': 'coins_500',  'coins': 500,  'price_usd': 4.99,  'label': '500 Coins'},
    {'id': 'coins_1000', 'coins': 1000, 'price_usd': 9.99,  'label': '1,000 Coins'},
    {'id': 'coins_2500', 'coins': 2500, 'price_usd': 24.99, 'label': '2,500 Coins'},
    {'id': 'coins_5000', 'coins': 5000, 'price_usd': 49.99, 'label': '5,000 Coins'},
]

SUBSCRIPTION_PLANS = [
    {'id': 'vip_weekly',    'label': 'VIP Weekly',    'price_usd': 10.99,  'original_price_usd': 12.25,  'coins_per_month': 1375,  'bonus_coins': 25,  'discount_pct': 10, 'duration_days': 7},
    {'id': 'vip_monthly',   'label': 'VIP Monthly',   'price_usd': 43.99,  'original_price_usd': 48.99,  'coins_per_month': 5500,  'bonus_coins': 100, 'discount_pct': 10, 'duration_days': 30},
    {'id': 'vip_quarterly', 'label': 'VIP Quarterly', 'price_usd': 260.99, 'original_price_usd': 263.94, 'coins_per_month': 33000, 'bonus_coins': 200, 'discount_pct': 1,  'duration_days': 90},
    {'id': 'vip_yearly',    'label': 'VIP Yearly',    'price_usd': 479.99, 'original_price_usd': 587.88, 'coins_per_month': 66000, 'bonus_coins': 300, 'discount_pct': 18, 'duration_days': 365},
]

AUTHOR_REVENUE_SHARE = 0.15   # 15% of a chapter unlock goes to the author
TIP_AUTHOR_SHARE     = 0.15   # 15% of a tip goes to the author

# Deep links (App Links / Universal Links). Served at /.well-known/ so
# Android and iOS open www.novelux.app/explore/… and /story/… links in the app.
ANDROID_APP_PACKAGE = config('ANDROID_APP_PACKAGE', default='com.daniel.huxnovel')
# SHA-256 of the Play App Signing key (Play Console → App integrity). Add the
# upload key's fingerprint too (comma-separated) to test sideloaded builds.
ANDROID_CERT_FINGERPRINTS = config(
    'ANDROID_CERT_FINGERPRINTS',
    default='0C:8C:7E:87:18:54:FC:D4:A5:69:87:63:54:F5:78:51:3F:50:34:E9:E7:BB:C4:5A:7A:A6:F3:E3:13:D9:C9:9F',
    cast=lambda v: [f.strip().upper() for f in v.split(',') if f.strip()],
)
IOS_APP_ID = config('IOS_APP_ID', default='Q7MJNN6B4W.com.daniel.novelux.novelux')   # <Team ID>.<bundle id>

# Store listings, linked from the public book pages ("continue in the app").
PLAY_STORE_URL = config('PLAY_STORE_URL', default='https://play.google.com/store/apps/details?id=com.daniel.huxnovel')
APP_STORE_URL  = config('APP_STORE_URL',  default='https://apps.apple.com/app/novelux/id6787187018')

# Real-money gifts (store consumables). Author earns GIFT_AUTHOR_SHARE of what's
# left after Apple/Google take STORE_FEE_RATE (15% in the small-business tiers).
STORE_FEE_RATE    = config('STORE_FEE_RATE', default=0.15, cast=float)
GIFT_AUTHOR_SHARE = config('GIFT_AUTHOR_SHARE', default=TIP_AUTHOR_SHARE, cast=float)

# ── Celery Beat Schedule ──────────────────────────────────────────────────────
CELERY_BEAT_SCHEDULE = {
    'expire-promotions-hourly': {
        'task':     'apps.editorial.tasks.expire_promotions',
        'schedule': 3600,   # every hour
    },
    'send-promotion-reminders-daily': {
        'task':     'apps.editorial.tasks.send_promotion_reminders',
        'schedule': 86400,  # every 24 hours
    },
    'expire-bonus-coins-hourly': {
        'task':     'apps.coins.tasks.expire_bonus_coins',
        'schedule': 3600,   # bonus coins are valid for 7 days
    },
    'engagement-pushes': {
        'task':     'apps.notifications.tasks.send_engagement_pushes',
        'schedule': 900,    # check-in / rewards / VIP pushes at each reader's local hour
    },
    'continue-reading-reminders': {
        'task':     'apps.notifications.tasks.send_continue_reading_reminders',
        'schedule': 300,    # "continue reading" push ~30 min after a reader stops
    },
    'social-insights-hourly': {
        'task':     'apps.social.tasks.sync_social_insights',
        'schedule': 3600,   # post numbers, follower counts and new comments
    },
    'social-scheduled-posts': {
        'task':     'apps.social.tasks.publish_due_social_posts',
        'schedule': 60,     # send scheduled social posts on time
    },
    'vip-payout-daily-check': {
        'task':     'apps.chapters.tasks.run_monthly_vip_payout',
        'schedule': 86400,  # pays last month once; later runs do nothing
    },
}

# ── API Docs ─────────────────────────────────────────────────────────────────
SPECTACULAR_SETTINGS = {
    'TITLE': 'Novel Platform API',
    'DESCRIPTION': 'Backend API for a GoodNovel-style web fiction platform',
    'VERSION': '1.0.0',
}

# ── Email ────────────────────────────────────────────────────────────────────
# EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
# EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
# EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
# EMAIL_USE_TLS = True
# EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
# EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
# DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@novelplatform.com')


# RESEND_API_KEY = config('RESEND_API_KEY', default='')
 
# if RESEND_API_KEY:
#     EMAIL_BACKEND  = 'anymail.backends.resend.EmailBackend'
#     ANYMAIL = {
#         'RESEND_API_KEY': RESEND_API_KEY,
#     }
# else:
#     EMAIL_BACKEND = config(
#         'EMAIL_BACKEND',
#         default='django.core.mail.backends.console.EmailBackend'
#     )
 
# DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='HuxNovel <onboarding@resend.dev>')
 
# EMAIL_BACKEND       = 'django.core.mail.backends.smtp.EmailBackend'
# EMAIL_HOST          = 'smtp-relay.brevo.com'
# EMAIL_PORT          = 587
# EMAIL_USE_TLS       = True
# EMAIL_HOST_USER     = 'ab9630001@smtp-brevo.com'
# EMAIL_HOST_PASSWORD = config('BREVO_SMTP_PASSWORD', default='')
 
# DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='novelux<ekweredaniel8@gmail.com>')
 

import os
# ... (rest of your existing settings like BASE_DIR, SECRET_KEY, etc.) ...

# ==============================================================================
# EMAIL CONFIGURATION (BREVO VIA ANYMAIL API)
# ==============================================================================

# Tell Django to route all mail functions through Anymail's Brevo module
EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"

ANYMAIL = {
    "BREVO_API_KEY": config("BREVO_API_KEY", default=""),
}

DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="HuxNovel <ekweredaniel8@gmail.com>")

# Truehost mail relay: when both are set, every email goes through it and is
# sent from noreply@novelux.app (see docs/truehost_mail_relay.md). Otherwise
# Brevo (above) keeps sending as before.
MAIL_RELAY_URL = config('MAIL_RELAY_URL', default='')
MAIL_RELAY_SECRET = config('MAIL_RELAY_SECRET', default='')
if MAIL_RELAY_URL and MAIL_RELAY_SECRET:
    EMAIL_BACKEND = 'novelux_web.mail_relay.RelayEmailBackend'
    DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='HuxNovel <noreply@novelux.app>')

# Optional: Set a reply-to configuration if your business logic demands it
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# # Add these lines anywhere in settings.py
# ACCOUNT_EMAIL_VERIFICATION = 'none'
# ACCOUNT_EMAIL_REQUIRED = False


LOGIN_URL = '/login/'   # was '/api/auth/login/'


# Coin Packs (COIN_PRODUCTS):

# Product ID	Coins	Price
# novelux_coins_100	100 coins	$0.99
# novelux_coins_500	500 coins	$4.99
# novelux_coins_1000	1,000 coins	$9.99
# novelux_coins_2500	2,500 coins	$24.99
# novelux_coins_5000	5,000 coins	$49.99


# VIP Subscriptions (VIP_PRODUCTS):

# Product ID	Plan
# novelux_vip_weekly	Weekly VIP
# novelux_vip_monthly	Monthly VIP
# novelux_vip_quarterly	Quarterly VIP
# novelux_vip_yearly	Yearly VIP


CSRF_FAILURE_VIEW = 'novelux_web.errors.csrf_failure'

# ── Logging ───────────────────────────────────────────────────────────────────
# With DEBUG off Django prints nothing by default; send warnings and errors
# (with tracebacks for 500s) to the console so they show in Render's logs.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {'plain': {'format': '%(asctime)s %(levelname)s %(name)s: %(message)s'}},
    'handlers': {'console': {'class': 'logging.StreamHandler', 'formatter': 'plain'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
    'loggers': {
        'django': {'handlers': ['console'], 'level': config('DJANGO_LOG_LEVEL', default='INFO'), 'propagate': False},
        'django.request': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
    },
}
