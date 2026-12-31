# from django.db import models
# from django.contrib.auth import get_user_model

# from config import settings

# User = get_user_model()


# class Genre(models.Model):
#     name        = models.CharField(max_length=50, unique=True)
#     slug        = models.SlugField(unique=True)
#     description = models.TextField(blank=True)
#     cover_image = models.ImageField(upload_to='genres/', blank=True, null=True)

#     class Meta:
#         db_table = 'genres'

#     def __str__(self):
#         return self.name


# class Tag(models.Model):
#     name = models.CharField(max_length=50, unique=True)
#     slug = models.SlugField(unique=True)

#     class Meta:
#         db_table = 'tags'

#     def __str__(self):
#         return self.name


# class Story(models.Model):
#     STATUS_DRAFT     = 'draft'
#     STATUS_ONGOING   = 'ongoing'
#     STATUS_COMPLETED = 'completed'
#     STATUS_PAUSED    = 'paused'
#     STATUS_CHOICES   = [
#         (STATUS_DRAFT,     'Draft'),
#         (STATUS_ONGOING,   'Ongoing'),
#         (STATUS_COMPLETED, 'Completed'),
#         (STATUS_PAUSED,    'Paused'),
#     ]

#     LANG_CHOICES = [
#         ('en', 'English'), ('fr', 'French'), ('es', 'Spanish'),
#         ('pt', 'Portuguese'), ('yo', 'Yoruba'), ('ig', 'Igbo'),
#         ('ha', 'Hausa'), ('sw', 'Swahili'), ('ar', 'Arabic'),
#         ('zh', 'Chinese'),
#     ]

#     GENDER_CHOICES = [
#         ('male',             'Male'),
#         ('female',           'Female'),
#         ('prefer_not_to_say','Prefer not to say'),
#     ]
#     gender           = models.CharField(max_length=30, choices=GENDER_CHOICES,
#                            blank=True, default='')
#     author          = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stories')
#     title           = models.CharField(max_length=255)
#     slug            = models.SlugField(unique=True, max_length=300)
#     description     = models.TextField()
#     cover_image     = models.ImageField(upload_to='covers/', blank=True, null=True)
#     genre           = models.ForeignKey(Genre, on_delete=models.SET_NULL, null=True, related_name='stories')
#     tags            = models.ManyToManyField(Tag, blank=True, related_name='stories')
#     language        = models.CharField(max_length=5, choices=LANG_CHOICES, default='en')
#     status          = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT)
#     is_exclusive    = models.BooleanField(default=False)
#     is_featured     = models.BooleanField(default=False)
#     is_editors_pick = models.BooleanField(default=False)
#     is_world_famous = models.BooleanField(default=False)
#     is_completed    = models.BooleanField(default=False)
#     is_free_download = models.BooleanField(default=False)
#     is_african_folktale      = models.BooleanField(default=False)

#     # Stats (denormalized for performance)
#     total_views     = models.PositiveIntegerField(default=0)
#     total_unlocks   = models.PositiveIntegerField(default=0)
#     total_chapters  = models.PositiveIntegerField(default=0)
#     average_rating  = models.DecimalField(max_digits=3, decimal_places=2, default=0)
#     total_ratings   = models.PositiveIntegerField(default=0)
#     total_comments  = models.PositiveIntegerField(default=0)
#     total_tips      = models.PositiveIntegerField(default=0)
#     word_count      = models.PositiveIntegerField(default=0)

#     # Scheduling
#     update_schedule = models.CharField(max_length=100, blank=True, help_text='e.g. Mon/Wed/Fri')
#     plot_summary    = models.TextField(blank=True)
#     created_at      = models.DateTimeField(auto_now_add=True)
#     updated_at      = models.DateTimeField(auto_now=True)
#     published_at    = models.DateTimeField(blank=True, null=True)

#     class Meta:
#         db_table  = 'stories'
#         ordering  = ['-created_at']
#         indexes   = [
#             models.Index(fields=['status', 'language']),
#             models.Index(fields=['genre', 'status']),
#             models.Index(fields=['-total_views']),
#         ]

#     def __str__(self):
#         return self.title


# class Bookmark(models.Model):
#     user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookmarks')
#     story      = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='bookmarked_by')
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         db_table      = 'bookmarks'
#         unique_together = ('user', 'story')


# class ReadingProgress(models.Model):
#     user              = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reading_progress')
#     story             = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='readers_progress')
#     last_chapter      = models.PositiveIntegerField(default=0)
#     last_paragraph    = models.PositiveIntegerField(default=0)
#     updated_at        = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table      = 'reading_progress'
#         unique_together = ('user', 'story')


# class Rating(models.Model):
#     user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ratings')
#     story      = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='ratings')
#     score      = models.PositiveSmallIntegerField()   # 1–5
#     review     = models.TextField(blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         db_table      = 'ratings'
#         unique_together = ('user', 'story')

#     def save(self, *args, **kwargs):
#         super().save(*args, **kwargs)
#         # Update story average
#         from django.db.models import Avg
#         agg = Rating.objects.filter(story=self.story).aggregate(avg=Avg('score'), total=models.Count('id'))
#         self.story.average_rating = agg['avg'] or 0
#         self.story.total_ratings  = agg['total']
#         self.story.save(update_fields=['average_rating', 'total_ratings'])


# class PromoBanner(models.Model):
#     title      = models.CharField(max_length=200)
#     image      = models.ImageField(upload_to='banners/', null=True, blank=True)
#     image_url  = models.URLField(blank=True, default='')
#     slug       = models.SlugField(blank=True, default='',
#                     help_text='Story slug to navigate to on tap')
#     color      = models.CharField(max_length=10, default='#C15F3C')
#     is_active  = models.BooleanField(default=True)
#     order      = models.PositiveIntegerField(default=0)
#     created_at = models.DateTimeField(auto_now_add=True)
 
#     class Meta:
#         ordering = ['order']
 
#     def __str__(self):
#         return self.title
 
#     def get_image_url(self, request=None):
#         if self.image:
#             url = self.image.url
#             return request.build_absolute_uri(url) if request else url
#         return self.image_url
    

# class BookRequest(models.Model):
#     # \"\"\"Stores user requests for books not yet on the platform.\"\"\"
#     title      = models.CharField(max_length=300)
#     author     = models.CharField(max_length=200, blank=True, default='')
#     requested_by = models.ForeignKey(settings.AUTH_USER_MODEL,
#                        null=True, blank=True, on_delete=models.SET_NULL)
#     created_at = models.DateTimeField(auto_now_add=True)
 
#     class Meta:
#         ordering = ['-created_at']
 
#     def __str__(self):
#         return f'{self.title} (by {self.author or "unknown"})'


import secrets as _secrets
import string as _string

from django.db import models
from django.contrib.auth import get_user_model

from config import settings

User = get_user_model()

_BOOK_CODE_CHARS = _string.ascii_uppercase + _string.digits


def _gen_book_code():
    return 'B-' + ''.join(_secrets.choice(_BOOK_CODE_CHARS) for _ in range(7))


class Genre(models.Model):
    name        = models.CharField(max_length=50, unique=True)
    slug        = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to='genres/', blank=True, null=True)
    is_active   = models.BooleanField(
        default=True,
        help_text='Toggle OFF to hide this genre and all of its stories '
                  'from the app and website. Authors keep access to their '
                  'own stories.',
    )

    class Meta:
        db_table = 'genres'

    def __str__(self):
        return self.name


class Subgenre(models.Model):
    """A specific subgenre that belongs to a top-level Genre."""
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE, related_name='subgenres')
    name  = models.CharField(max_length=100, unique=True)
    slug  = models.SlugField(unique=True, max_length=120)

    class Meta:
        db_table = 'subgenres'
        ordering = ['name']

    def __str__(self):
        return f'{self.genre.name} → {self.name}'


class Tag(models.Model):
    name  = models.CharField(max_length=100, unique=True)
    slug  = models.SlugField(unique=True, max_length=120)
    genre = models.ForeignKey(
        Genre, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='tropes',
        help_text='The genre this trope/tag is most associated with.',
    )

    class Meta:
        db_table = 'tags'
        ordering = ['name']

    def __str__(self):
        return self.name


class Story(models.Model):
    STATUS_DRAFT     = 'draft'
    STATUS_ONGOING   = 'ongoing'
    STATUS_COMPLETED = 'completed'
    STATUS_PAUSED    = 'paused'
    STATUS_CHOICES   = [
        (STATUS_DRAFT,     'Draft'),
        (STATUS_ONGOING,   'Ongoing'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_PAUSED,    'Paused'),
    ]

    LANG_CHOICES = [
        ('en', 'English'), ('fr', 'French'), ('es', 'Spanish'),
        ('pt', 'Portuguese'), ('yo', 'Yoruba'), ('ig', 'Igbo'),
        ('ha', 'Hausa'), ('sw', 'Swahili'), ('ar', 'Arabic'),
        ('zh', 'Chinese'),
    ]

    GENDER_CHOICES = [
        ('male',             'Male'),
        ('female',           'Female'),
        ('prefer_not_to_say','Prefer not to say'),

    ]
    contract_status = models.CharField(
        max_length=20,
        choices=[
            ('none',                'None'),
            ('under_review',        'Under Review'),
            ('contract_sent',       'Contract Sent'),
            ('awaiting_signature',  'Awaiting Signature'),
            ('signed',              'Signed'),
            ('rejected',            'Rejected'),
            ('terminated',          'Terminated'),
        ],
        default='none',
    )
    contract_eligible = models.BooleanField(
        default=False,
        help_text='True when chapter threshold is hit and author can apply for contract.',
    )
    AGE_RATING_CHOICES = [
        ('13+', '13+ — Teen'),
        ('16+', '16+ — Older Teen'),
        ('18+', '18+ — Mature'),
    ]
    age_rating = models.CharField(
        max_length=4, choices=AGE_RATING_CHOICES, default='13+',
        help_text='Minimum reader age, declared by the author.',
    )
    is_explicit = models.BooleanField(
        default=False,
        help_text='Author-declared explicit sexual content. Explicit stories '
                  'are always 18+ and are excluded from store-restricted '
                  'catalogs (e.g. the iOS app).',
    )
    gender           = models.CharField(max_length=30, choices=GENDER_CHOICES,
                           blank=True, default='')
    author          = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stories')
    title           = models.CharField(max_length=255)
    slug            = models.SlugField(unique=True, max_length=300)
    description     = models.TextField()
    cover_image     = models.ImageField(upload_to='covers/', blank=True, null=True)
    # Optional wide picture for the home banner if the book is promoted
    # (about 1200×325); without it the banner falls back to the cover
    banner_image    = models.ImageField(upload_to='banners/books/', blank=True, null=True)
    genre           = models.ForeignKey(Genre, on_delete=models.SET_NULL, null=True, related_name='stories')
    subgenre        = models.ForeignKey(
        Subgenre, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='stories',
        help_text='Optional subgenre. Must belong to the selected genre.',
    )
    tags            = models.ManyToManyField(Tag, blank=True, related_name='stories')
    language        = models.CharField(max_length=5, choices=LANG_CHOICES, default='en')
    status          = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    is_exclusive    = models.BooleanField(default=False)
    is_featured          = models.BooleanField(default=False)
    is_library_banner    = models.BooleanField(default=False)
    is_editors_pick      = models.BooleanField(default=False)
    is_world_famous      = models.BooleanField(default=False)
    is_completed         = models.BooleanField(default=False)
    is_free_download     = models.BooleanField(default=False)
    is_african_folktale  = models.BooleanField(default=False)

    # CE-only timed promotion expiry — cleared by the expire_promotions management command
    editors_pick_expires_at     = models.DateTimeField(null=True, blank=True)
    world_famous_expires_at     = models.DateTimeField(null=True, blank=True)
    african_folktale_expires_at = models.DateTimeField(null=True, blank=True)
    featured_expires_at         = models.DateTimeField(null=True, blank=True)
    free_download_expires_at    = models.DateTimeField(null=True, blank=True)

    # Stats (denormalized for performance)
    total_views     = models.PositiveIntegerField(default=0)
    total_unlocks   = models.PositiveIntegerField(default=0)
    total_chapters  = models.PositiveIntegerField(default=0)
    average_rating  = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    total_ratings   = models.PositiveIntegerField(default=0)
    total_comments  = models.PositiveIntegerField(default=0)
    total_tips      = models.PositiveIntegerField(default=0)
    total_likes     = models.PositiveIntegerField(default=0)
    # Set hourly by apps/stories/ranking.py: how strongly the app should show
    # this book (quality, recent momentum, completeness, freshness)
    rank_score      = models.FloatField(default=0, db_index=True)
    rank_momentum   = models.FloatField(default=0, help_text='Recent (7-day) reads and unlocks — drives Trending.')
    word_count      = models.PositiveIntegerField(default=0)

    # Editorial override — CE can set a custom threshold for this story.
    # If null, the global PlatformSettings threshold is used instead.
    review_threshold_override = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text='Override the global review threshold for this story only. Leave blank to use the platform default.',
    )

    synopsis        = models.TextField(blank=True, default='', help_text='Short hook shown on the story listing page.')
    story_outline   = models.TextField(blank=True, default='', help_text='Full narrative outline: how the story begins, develops, and ends. Used by SEs during review.')

    # Scheduling
    update_schedule   = models.CharField(max_length=100, blank=True, help_text='e.g. Mon/Wed/Fri')
    chapters_per_week = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text='Author commitment: how many chapters they plan to publish per week (1–7).',
    )
    plot_summary      = models.TextField(blank=True)
    target_word_count = models.CharField(max_length=50, blank=True, default='')
    target_audience   = models.CharField(max_length=50, blank=True, default='')
    characters        = models.JSONField(default=list, blank=True)
    external_link     = models.URLField(max_length=500, blank=True, default='', help_text='Link to this story on another platform, e.g. Wattpad, AO3.')
    words_at_signing  = models.PositiveIntegerField(default=0, help_text='word_count snapshot taken when contract was signed; used to measure post-contract words only.')
    lock_from_chapter = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text='Chapter number at which locking starts. NULL = all free. 1 = all locked. 5 = chapters 1-4 free, 5+ locked.',
    )
    free_until      = models.DateTimeField(
        null=True, blank=True,
        help_text='If set, the story is temporarily free until this datetime.',
    )
    book_code       = models.CharField(
        max_length=12, unique=True, blank=True, db_index=True,
        help_text='Short unique code for searching this book (e.g. B-NLX4K8P).',
    )

    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)
    published_at    = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table  = 'stories'
        ordering  = ['-created_at']
        indexes   = [
            models.Index(fields=['status', 'language']),
            models.Index(fields=['genre', 'status']),
            models.Index(fields=['-total_views']),
        ]

    def save(self, *args, **kwargs):
        if not self.book_code:
            while True:
                code = _gen_book_code()
                if not Story.objects.filter(book_code=code).exists():
                    self.book_code = code
                    break
        # Explicit books are always 18+, however they were edited (admin,
        # CE/SE edit screens, API) — also when only some fields are saved
        if self.is_explicit and self.age_rating != '18+':
            self.age_rating = '18+'
            fields = kwargs.get('update_fields')
            if fields is not None and 'age_rating' not in fields:
                kwargs['update_fields'] = list(fields) + ['age_rating']
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class StoryCharacter(models.Model):
    ROLE_CHOICES = [
        ('protagonist', 'Protagonist'),
        ('antagonist',  'Antagonist'),
        ('supporting',  'Supporting'),
        ('love_interest', 'Love Interest'),
        ('mentor',      'Mentor'),
        ('villain',     'Villain'),
        ('other',       'Other'),
    ]

    story       = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='story_characters')
    name        = models.CharField(max_length=100)
    role        = models.CharField(max_length=20, choices=ROLE_CHOICES, blank=True, default='')
    age         = models.PositiveSmallIntegerField(null=True, blank=True)
    gender      = models.CharField(max_length=30, blank=True, default='')
    description = models.TextField(blank=True, default='')
    image       = models.ImageField(upload_to='characters/', blank=True, null=True)
    order       = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'story_characters'
        ordering = ['order', 'id']

    def __str__(self):
        return f'{self.name} ({self.story.title})'


class Bookmark(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookmarks')
    story      = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='bookmarked_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table      = 'bookmarks'
        unique_together = ('user', 'story')


class StoryLike(models.Model):
    """A reader liking a story. Story.total_likes is the denormalised count,
    kept in step by StoryLikeView."""
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='story_likes')
    story      = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table      = 'story_likes'
        unique_together = ('user', 'story')


class ReadingProgress(models.Model):
    user              = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reading_progress')
    story             = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='readers_progress')
    last_chapter      = models.PositiveIntegerField(default=0)
    last_paragraph    = models.PositiveIntegerField(default=0)
    updated_at        = models.DateTimeField(auto_now=True)

    class Meta:
        db_table      = 'reading_progress'
        unique_together = ('user', 'story')


class Rating(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ratings')
    story      = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='ratings')
    score      = models.PositiveSmallIntegerField()   # 1–5
    review     = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table      = 'ratings'
        unique_together = ('user', 'story')

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update story average
        from django.db.models import Avg
        agg = Rating.objects.filter(story=self.story).aggregate(avg=Avg('score'), total=models.Count('id'))
        self.story.average_rating = agg['avg'] or 0
        self.story.total_ratings  = agg['total']
        self.story.save(update_fields=['average_rating', 'total_ratings'])


class PromoBanner(models.Model):
    title      = models.CharField(max_length=200)
    image      = models.ImageField(upload_to='banners/', null=True, blank=True)
    image_url  = models.URLField(blank=True, default='')
    slug       = models.SlugField(blank=True, default='',
                    help_text='Story slug to navigate to on tap')
    color      = models.CharField(max_length=10, default='#C15F3C')
    is_active  = models.BooleanField(default=True)
    order      = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    # Timeline: shown only between these dates (blank = no limit)
    starts_at  = models.DateTimeField(null=True, blank=True)
    ends_at    = models.DateTimeField(null=True, blank=True)
 
    class Meta:
        ordering = ['order']
 
    def __str__(self):
        return self.title
 
    def get_image_url(self, request=None):
        if self.image:
            url = self.image.url
            return request.build_absolute_uri(url) if request else url
        if self.image_url:
            return self.image_url
        # No picture uploaded: use the linked book's banner, else its cover
        story = Story.objects.filter(slug=self.slug).only('banner_image', 'cover_image').first() if self.slug else None
        pic = story and (story.banner_image or story.cover_image)
        if pic:
            url = pic.url
            return request.build_absolute_uri(url) if request else url
        return ''
    

class BookRequest(models.Model):
    # \"\"\"Stores user requests for books not yet on the platform.\"\"\"
    title      = models.CharField(max_length=300)
    author     = models.CharField(max_length=200, blank=True, default='')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL,
                       null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        ordering = ['-created_at']
 
    def __str__(self):
        return f'{self.title} (by {self.author or "unknown"})'


class PlatformSettings(models.Model):
    """
    Singleton model — only one row should ever exist.
    Stores platform-wide configuration that admins can edit via Django admin.

    Access via:  PlatformSettings.get_threshold()
    Edit via:    /admin/stories/platformsettings/
    """
    review_threshold = models.PositiveSmallIntegerField(
        default=5,
        help_text=(
            'Number of chapters an author must upload before their first '
            'batch enters the SE review queue. Can be overridden per-story.'
        ),
    )
    post_contract_word_threshold = models.PositiveIntegerField(
        default=10000,
        help_text=(
            'Total word count a signed story must reach before it goes live '
            '(status → ongoing) and all held chapters are published. '
            'e.g. 10000 means the story needs 10 000 words total after signing.'
        ),
    )
    show_explicit_content = models.BooleanField(
        default=False,
        help_text='Master switch. When OFF, stories marked explicit are hidden '
                  'from all public listings, search, story pages and reading '
                  'endpoints on every platform (app and web). Authors always '
                  'keep access to their own stories, and editors to their queues.',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table     = 'platform_settings'
        verbose_name = 'Platform Settings'

    def __str__(self):
        return f'Platform Settings (chapter threshold: {self.review_threshold}, word threshold: {self.post_contract_word_threshold})'

    @classmethod
    def get_threshold(cls):
        """Return the global chapter review threshold, creating the singleton if needed."""
        obj, _ = cls.objects.get_or_create(pk=1, defaults={'review_threshold': 5})
        return obj.review_threshold

    @classmethod
    def get_word_threshold(cls):
        """Return the post-contract word count threshold, creating the singleton if needed."""
        obj, _ = cls.objects.get_or_create(pk=1, defaults={'post_contract_word_threshold': 10000})
        return obj.post_contract_word_threshold

    @classmethod
    def explicit_visible(cls):
        """Global admin switch: may explicit stories be shown publicly?"""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj.show_explicit_content

    def save(self, *args, **kwargs):
        # Enforce singleton — always use pk=1
        self.pk = 1
        super().save(*args, **kwargs)


def viewer_pin_locked(user=None):
    """True if the viewer has the parental PIN lock (restricted_mode_enabled)
    on. Falls back to the current request's user for callers that do not pass
    one (web listings, sitemap)."""
    if user is None:
        from apps.stories.middleware import get_current_request
        request = get_current_request()
        user = getattr(request, 'user', None)
    return bool(
        user is not None
        and getattr(user, 'is_authenticated', False)
        and getattr(user, 'restricted_mode_enabled', False)
    )


def hidden_from_public(story):
    """True when the app must not show or advertise this book to readers in
    general — the same rules as exclude_explicit (explicit while the switch is
    off, taken down, deactivated genre, banned author). Used where there's no
    single viewer, e.g. pushes."""
    return story is None or explicit_blocked(story, None)


def explicit_blocked(story, user=None, request=None):
    """True when this story must be hidden from the viewer: its genre is
    deactivated, it is explicit while the PlatformSettings
    show_explicit_content switch is OFF, or it is mature (explicit or 18+) and
    the viewer has the parental PIN lock on. Age rating, platform and
    territory do not hide stories by themselves.
    Authors and editorial staff always keep access."""
    genre_off = story.genre_id is not None and not story.genre.is_active
    pin_locked = viewer_pin_locked(user)
    explicit_off = story.is_explicit and (
        not PlatformSettings.explicit_visible() or pin_locked
    )
    adult_off = story.age_rating == '18+' and pin_locked
    # Taken down by the chief editor, or written by a banned author
    taken_down = story.status == 'rejected' or bool(getattr(story.author, 'is_banned', False))

    if not (genre_off or explicit_off or adult_off or taken_down):
        return False
    if user is not None and getattr(user, 'is_authenticated', False):
        if story.author_id == user.pk:
            return False
        if getattr(user, 'role', '') in ('se', 'ce') or user.is_staff:
            return False
    return True


class ContentReport(models.Model):
    """Reader-submitted report on a story (UGC safeguard required by the
    app stores). Reviewed by CE/admin via Django admin."""
    REASON_CHOICES = [
        ('sexual',    'Sexual or explicit content'),
        ('violence',  'Graphic violence'),
        ('hate',      'Hate speech or harassment'),
        ('copyright', 'Copyright infringement'),
        ('spam',      'Spam or misleading'),
        ('other',     'Other'),
    ]
    STATUS_PENDING  = 'pending'
    STATUS_REVIEWED = 'reviewed'
    STATUS_CHOICES  = [(STATUS_PENDING, 'Pending'), (STATUS_REVIEWED, 'Reviewed')]

    story          = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='content_reports')
    chapter_number = models.PositiveIntegerField(null=True, blank=True)
    reporter       = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='content_reports')
    reason         = models.CharField(max_length=20, choices=REASON_CHOICES)
    details        = models.TextField(blank=True, default='')
    status         = models.CharField(max_length=10, choices=STATUS_CHOICES,
                                      default=STATUS_PENDING, db_index=True)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'content_reports'
        ordering = ['-created_at']

    def __str__(self):
        return f'Report on "{self.story.title}" — {self.reason} [{self.status}]'


class CopyrightNotice(models.Model):
    """A DMCA takedown notice or counter-notice sent from /dmca/. The fields
    follow the Copyright Policy's list of what a valid notice must include.
    Reviewed by the copyright team in Django admin."""
    KIND_TAKEDOWN, KIND_COUNTER = 'takedown', 'counter'
    KINDS = [(KIND_TAKEDOWN, 'Takedown notice'), (KIND_COUNTER, 'Counter-notice')]
    STATUS_CHOICES = [('new', 'New'), ('reviewing', 'Reviewing'), ('removed', 'Content removed'),
                      ('restored', 'Content restored'), ('rejected', 'Rejected / invalid')]

    kind            = models.CharField(max_length=10, choices=KINDS, default=KIND_TAKEDOWN)
    full_name       = models.CharField(max_length=200)
    email           = models.EmailField()
    phone           = models.CharField(max_length=40)
    address         = models.TextField(help_text='Mailing address.')
    acting_for      = models.CharField(max_length=200, blank=True,
                                       help_text='Copyright owner they represent, if not themselves.')
    original_work   = models.TextField(blank=True, help_text='Takedown: the original work (title, author, ISBN, link).')
    content_urls    = models.TextField(help_text='The HuxNovel URL(s) — infringing content, or what was removed.')
    explanation     = models.TextField(blank=True)
    sworn_good_faith = models.BooleanField(default=False)
    sworn_accuracy  = models.BooleanField(default=False)
    consent_jurisdiction = models.BooleanField(default=False, help_text='Counter-notice only.')
    signature       = models.CharField(max_length=200, help_text='Typed full name as electronic signature.')
    status          = models.CharField(max_length=10, choices=STATUS_CHOICES, default='new', db_index=True)
    staff_notes     = models.TextField(blank=True)
    ip_address      = models.GenericIPAddressField(null=True, blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'copyright_notices'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_kind_display()} #{self.pk} from {self.full_name} [{self.status}]'

    @property
    def reference(self):
        return f'DMCA-{self.pk:05d}'


class StoryDailyStats(models.Model):
    """Snapshot of per-story engagement metrics for a single calendar day.
    Used to power Daily / Weekly / Monthly ranking endpoints."""
    story   = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='daily_stats')
    date    = models.DateField()
    views   = models.PositiveIntegerField(default=0)
    unlocks = models.PositiveIntegerField(default=0)

    class Meta:
        db_table        = 'story_daily_stats'
        unique_together = ('story', 'date')
        ordering        = ['-date']
        indexes         = [models.Index(fields=['story', 'date'])]

    def __str__(self):
        return f'{self.story.title} — {self.date}'


class UserStoryInteraction(models.Model):
    """Tracks how a reader has engaged with a story.
    Used by the Recommended For You endpoint to personalise results."""
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='story_interactions')
    story      = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='user_interactions')
    viewed     = models.BooleanField(default=False)
    bookmarked = models.BooleanField(default=False)
    unlocked   = models.BooleanField(default=False)
    rated      = models.BooleanField(default=False)
    completed  = models.BooleanField(default=False)
    last_seen  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table        = 'user_story_interactions'
        unique_together = ('user', 'story')

    def __str__(self):
        return f'{self.user.username} → {self.story.title}'


class FeaturedAuthor(models.Model):
    """CE-managed spotlight: one author shown in the Author Spotlight section."""
    user      = models.OneToOneField(User, on_delete=models.CASCADE, related_name='featured_author')
    headline  = models.CharField(max_length=200, blank=True,
                    help_text='Short tagline shown under the author\'s name.')
    order     = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'featured_authors'
        ordering = ['order']

    def __str__(self):
        return f'Featured: {self.user.username}'


class StoryCoverRequest(models.Model):
    """
    Holds a pending cover-image change for a published story.
    The live cover_image is untouched until SE approves.
    """
    STATUS_PENDING  = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES  = [
        (STATUS_PENDING,  'Pending SE Review'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    story        = models.ForeignKey(Story, on_delete=models.CASCADE,
                       related_name='cover_requests')
    author       = models.ForeignKey(User, on_delete=models.CASCADE,
                       related_name='cover_change_requests')
    pending_cover = models.ImageField(upload_to='covers/pending/')
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES,
                       default=STATUS_PENDING, db_index=True)
    se_note      = models.TextField(blank=True,
                       help_text='SE feedback to the author on this cover change.')
    reviewed_by  = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                       related_name='cover_request_reviews',
                       limit_choices_to={'role__in': ['se', 'ce']})
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at  = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'story_cover_requests'
        ordering = ['-submitted_at']

    def __str__(self):
        return f'Cover request — {self.story.title} [{self.status}]'