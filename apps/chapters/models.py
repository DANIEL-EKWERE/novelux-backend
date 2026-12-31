# # from django.db import models
# # from django.contrib.auth import get_user_model
# # from ckeditor.fields import RichTextField

# # User = get_user_model()

# # from html.parser import HTMLParser

# # class HTMLStripper(HTMLParser):
# #     def __init__(self):
# #         super().__init__()
# #         self.reset()
# #         self.fed = []
# #     def handle_data(self, d):
# #         self.fed.append(d)
# #     def get_data(self):
# #         return ' '.join(self.fed)

# # def strip_html(html):
# #     s = HTMLStripper()
# #     s.feed(html or '')
# #     return s.get_data()

# # def count_words(html):
# #     text = strip_html(html)
# #     return len([w for w in text.split() if w.strip()])



# # import re
# # import bleach

# # ALLOWED_TAGS = [
# #     'p', 'br', 'strong', 'em', 'u', 's', 'h1', 'h2', 'h3',
# #     'ul', 'ol', 'li', 'blockquote', 'span', 'div',
# # ]

# # ALLOWED_ATTRS = {
# #     '*': ['style'],
# #     'a': ['href', 'title'],
# # }

# # def strip_html(html: str) -> str:
# #     """Remove all HTML tags, returning plain text."""
# #     return re.sub(r'<[^>]+>', ' ', html or '')

# # def clean_chapter_content(html: str) -> str:
# #     """Sanitise HTML: remove disallowed tags and strip hardcoded black/white colors."""
# #     cleaned = bleach.clean(html or '', tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS, strip=True)
# #     cleaned = re.sub(
# #         r'color\s*:\s*(#000(000)?|#fff(fff)?|black|white|rgb\(0,\s*0,\s*0\)|rgb\(255,\s*255,\s*255\))\s*;?',
# #         '',
# #         cleaned,
# #         flags=re.IGNORECASE,
# #     )
# #     return cleaned

# # def count_words(html: str) -> int:
# #     """Count words from HTML content by stripping tags first."""
# #     plain = strip_html(html)
# #     return len(plain.split())


# # class Chapter(models.Model):
# #     story          = models.ForeignKey('stories.Story', on_delete=models.CASCADE, related_name='chapters')
# #     title          = models.CharField(max_length=255)
# #     chapter_number = models.PositiveIntegerField()
# #     content        = RichTextField()
# #     word_count     = models.PositiveIntegerField(default=0)
# #     is_locked      = models.BooleanField(default=True)
# #     coin_cost      = models.PositiveSmallIntegerField(default=20)
# #     is_published   = models.BooleanField(default=False)
# #     views          = models.PositiveIntegerField(default=0)
# #     unlocks        = models.PositiveIntegerField(default=0)
# #     scheduled_at   = models.DateTimeField(blank=True, null=True)
# #     created_at     = models.DateTimeField(auto_now_add=True)
# #     updated_at     = models.DateTimeField(auto_now=True)

# #     @property
# #     def estimated_read_minutes(self):
# #         return max(1, self.word_count // 200)

# #     class Meta:
# #         db_table        = 'chapters'
# #         ordering        = ['chapter_number']
# #         unique_together = ('story', 'chapter_number')

# #     def __str__(self):
# #         return f'{self.story.title} — Ch.{self.chapter_number}: {self.title}'

# #     def save(self, *args, **kwargs):
# #         self.content    = clean_chapter_content(self.content)   # sanitise before saving
# #         self.word_count = count_words(self.content)             # count from clean HTML
# #         super().save(*args, **kwargs)

# #         from apps.stories.models import Story
# #         Story.objects.filter(pk=self.story_id).update(
# #             total_chapters=Chapter.objects.filter(
# #                 story_id=self.story_id, is_published=True
# #             ).count(),
# #             word_count=Chapter.objects.filter(
# #                 story_id=self.story_id
# #             ).aggregate(
# #                 total=models.Sum('word_count')
# #             )['total'] or 0,
# #         )



# # # class Chapter(models.Model):
# # #     story        = models.ForeignKey('stories.Story', on_delete=models.CASCADE, related_name='chapters')
# # #     title        = models.CharField(max_length=255)
# # #     chapter_number = models.PositiveIntegerField()
# # #     content      = RichTextField()#= models.TextField()
# # #     word_count   = models.PositiveIntegerField(default=0)
# # #     is_locked    = models.BooleanField(default=True)
# # #     coin_cost    = models.PositiveSmallIntegerField(default=20)
# # #     is_published = models.BooleanField(default=False)
# # #     views        = models.PositiveIntegerField(default=0)
# # #     unlocks      = models.PositiveIntegerField(default=0)
# # #     scheduled_at = models.DateTimeField(blank=True, null=True)
# # #     created_at   = models.DateTimeField(auto_now_add=True)
# # #     updated_at   = models.DateTimeField(auto_now=True)

# # #     @property
# # #     def estimated_read_minutes(self):
# # #         return max(1, self.word_count // 200)
          

# # #     class Meta:
# # #         db_table      = 'chapters'
# # #         ordering      = ['chapter_number']
# # #         unique_together = ('story', 'chapter_number')

# # #     def __str__(self):
# # #         return f'{self.story.title} — Ch.{self.chapter_number}: {self.title}'

# # #     def save(self, *args, **kwargs):
# # #        self.word_count = count_words(self.content)  # ← replaces len(self.content.split())
# # #        super().save(*args, **kwargs)
# # #        # Update story word count and chapter count
# # #        from apps.stories.models import Story
# # #        Story.objects.filter(pk=self.story_id).update(
# # #            total_chapters=Chapter.objects.filter(story_id=self.story_id, is_published=True).count(),
# # #            word_count=Chapter.objects.filter(story_id=self.story_id).aggregate(
# # #                total=models.Sum('word_count')
# # #            )['total'] or 0
# # #        )
# # """
# #       @property
# #       def estimated_read_minutes(self):
# #           return max(1, self.word_count // 200)
# # """

# # class ChapterUnlock(models.Model):
# #     user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='unlocked_chapters')
# #     chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='unlocked_by')
# #     coins_spent= models.PositiveSmallIntegerField()
# #     created_at = models.DateTimeField(auto_now_add=True)

# #     class Meta:
# #         db_table      = 'chapter_unlocks'
# #         unique_together = ('user', 'chapter')


# # class FreeChapterSchedule(models.Model):
# #     """One free chapter per story per day for a user."""
# #     user       = models.ForeignKey(User, on_delete=models.CASCADE)
# #     story      = models.ForeignKey('stories.Story', on_delete=models.CASCADE)
# #     date       = models.DateField(auto_now_add=True)
# #     chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE)

# #     class Meta:
# #         db_table      = 'free_chapter_schedules'
# #         unique_together = ('user', 'story', 'date')

# from django.db import models
# from django.contrib.auth import get_user_model
# from ckeditor.fields import RichTextField

# User = get_user_model()

# from html.parser import HTMLParser

# class HTMLStripper(HTMLParser):
#     def __init__(self):
#         super().__init__()
#         self.reset()
#         self.fed = []
#     def handle_data(self, d):
#         self.fed.append(d)
#     def get_data(self):
#         return ' '.join(self.fed)

# def strip_html(html):
#     s = HTMLStripper()
#     s.feed(html or '')
#     return s.get_data()

# def count_words(html):
#     text = strip_html(html)
#     return len([w for w in text.split() if w.strip()])


# class Chapter(models.Model):
#     story        = models.ForeignKey('stories.Story', on_delete=models.CASCADE, related_name='chapters')
#     title        = models.CharField(max_length=255)
#     chapter_number = models.PositiveIntegerField()
#     content      = RichTextField()
#     word_count   = models.PositiveIntegerField(default=0)
#     is_locked    = models.BooleanField(default=True)
#     coin_cost    = models.PositiveSmallIntegerField(default=20)
#     is_published = models.BooleanField(default=False)

#     # ── Editorial workflow status ─────────────────────────────────────────────
#     #
#     # Flow for authors WITHOUT a contract:
#     #   draft → submitted → pending_review (threshold hit) →
#     #   se_reviewing → se_revision (back to author) OR se_approved →
#     #   contract_sent → contracted → published
#     #
#     # Flow for authors WITH a contract (has_contract=True on AuthorProfile):
#     #   draft → published  (immediate, no review)
#     #
#     STATUS_DRAFT          = 'draft'           # author is still writing
#     STATUS_SUBMITTED      = 'submitted'       # author saved/submitted, awaiting threshold
#     STATUS_PENDING_REVIEW = 'pending_review'  # threshold hit — in SE queue
#     STATUS_SE_REVIEWING   = 'se_reviewing'    # SE has opened and is actively reviewing
#     STATUS_SE_REVISION    = 'se_revision'     # SE sent back to author for edits
#     STATUS_SE_APPROVED    = 'se_approved'     # SE approved — CE can now send contract
#     STATUS_CONTRACT_SENT  = 'contract_sent'   # CE sent contract, awaiting author signature
#     STATUS_CONTRACTED     = 'contracted'      # author signed contract
#     STATUS_PUBLISHED      = 'published'       # live on platform
#     STATUS_REJECTED       = 'rejected'        # removed / does not meet standards

#     STATUS_CHOICES = [
#         (STATUS_DRAFT,          'Draft'),
#         (STATUS_SUBMITTED,      'Submitted'),
#         (STATUS_PENDING_REVIEW, 'Pending SE Review'),
#         (STATUS_SE_REVIEWING,   'SE Reviewing'),
#         (STATUS_SE_REVISION,    'Revision Requested by SE'),
#         (STATUS_SE_APPROVED,    'SE Approved'),
#         (STATUS_CONTRACT_SENT,  'Contract Sent'),
#         (STATUS_CONTRACTED,     'Contracted'),
#         (STATUS_PUBLISHED,      'Published'),
#         (STATUS_REJECTED,       'Rejected'),
#     ]

#     status = models.CharField(
#         max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT,
#         db_index=True,
#     )

#     # ── SE review fields ──────────────────────────────────────────────────────
#     reviewed_by_se  = models.ForeignKey(
#         User, on_delete=models.SET_NULL, null=True, blank=True,
#         related_name='se_reviewed_chapters',
#         limit_choices_to={'role': 'se'},
#     )
#     se_note         = models.TextField(
#         blank=True,
#         help_text='SE feedback visible to the author — revision notes or approval message.',
#     )
#     reviewed_at     = models.DateTimeField(null=True, blank=True)

#     views        = models.PositiveIntegerField(default=0)
#     unlocks      = models.PositiveIntegerField(default=0)
#     scheduled_at = models.DateTimeField(blank=True, null=True)
#     created_at   = models.DateTimeField(auto_now_add=True)
#     updated_at   = models.DateTimeField(auto_now=True)

#     @property
#     def estimated_read_minutes(self):
#         return max(1, self.word_count // 200)

#     class Meta:
#         db_table      = 'chapters'
#         ordering      = ['chapter_number']
#         unique_together = ('story', 'chapter_number')

#     def __str__(self):
#         return f'{self.story.title} — Ch.{self.chapter_number}: {self.title}'

#     def save(self, *args, **kwargs):
#         self.word_count = count_words(self.content)

#         # If the parent story has a signed contract, auto-publish this chapter
#         try:
#             from apps.stories.models import Story
#             st = Story.objects.get(pk=self.story_id)
#             if getattr(st, 'contract_status', None) == 'signed':
#                 self.status = self.STATUS_PUBLISHED
#                 self.is_published = True
#         except Exception:
#             # If story lookup fails for any reason, continue without raising.
#             pass

#         super().save(*args, **kwargs)

#         # Auto-trigger review threshold or auto-publish contracted authors
#         self._check_editorial_trigger()

#         from apps.stories.models import Story
#         Story.objects.filter(pk=self.story_id).update(
#             total_chapters=Chapter.objects.filter(story_id=self.story_id).count(),
#             word_count=Chapter.objects.filter(story_id=self.story_id).aggregate(
#                 total=models.Sum('word_count')
#             )['total'] or 0
#         )
        

#     def _check_editorial_trigger(self):
#         """
#         Called after every save.

#         Case A — author has a signed contract:
#             Any chapter saved as 'submitted' is immediately published.

#         Case B — author has NO contract yet:
#             Count how many submitted/draft chapters this story has.
#             Once the count hits the platform threshold, flip ALL of them
#             to 'pending_review' so they enter the SE queue together.
#             The threshold is set globally in PlatformSettings (default 5)
#             but can be overridden per-story via Story.review_threshold_override.
#         """
#         from apps.stories.models import Story, PlatformSettings
#         try:
#             story   = Story.objects.select_related('author__author_profile').get(pk=self.story_id)
#             profile = story.author.author_profile
#         except Exception:
#             return

#         # Case A: contracted author — publish immediately
#         if profile.has_contract and self.status == self.STATUS_SUBMITTED:
#             Chapter.objects.filter(pk=self.pk).update(
#                 status=self.STATUS_PUBLISHED,
#                 is_published=True,
#             )
#             return

#         # Case B: no contract — check threshold
#         if profile.has_contract:
#             return  # already handled above or not submitted

#         # Determine threshold (story override → platform setting → hard default)
#         threshold = (
#             story.review_threshold_override
#             if story.review_threshold_override
#             else PlatformSettings.get_threshold()
#         )

#         # Count ALL chapters on this story (regardless of status)
#         # so that the threshold fires correctly even if some chapters
#         # have already moved past draft/submitted in a prior cycle.
#         pool_count = Chapter.objects.filter(story=story).count()

#         if pool_count >= threshold:
#             # Mark story as contract-eligible so the dashboard shows the Apply button.
#             # Do NOT auto-submit — the author must click Apply manually.
#             Story.objects.filter(pk=story.pk).update(contract_eligible=True)

#             # Notify the author once (only on the exact chapter that hits the threshold)
#             if pool_count == threshold:
#                 try:
#                     from apps.notifications.services import notify_user
#                     notify_user(
#                         story.author,
#                         title='Your story is ready for a contract! 🎉',
#                         body=f'"{story.title}" has reached {threshold} chapters. Go to My Books to apply.',
#                         data={'screen': 'my_books', 'slug': story.slug, 'action': 'apply_contract'},
#                     )
#                 except Exception:
#                     pass

#     @classmethod
#     def publish_held_chapters_for_author(cls, author):
#         held_statuses = [
#             cls.STATUS_DRAFT,
#             cls.STATUS_SUBMITTED,
#             cls.STATUS_PENDING_REVIEW,
#             cls.STATUS_SE_REVIEWING,
#             cls.STATUS_SE_REVISION,
#             cls.STATUS_SE_APPROVED,
#             cls.STATUS_CONTRACT_SENT,
#         ]
#         held_qs = cls.objects.filter(
#             story__author=author,
#             status__in=held_statuses,
#             is_published=False,
#         )
#         story_ids = list(held_qs.values_list('story_id', flat=True).distinct())
#         published_count = held_qs.update(
#             status=cls.STATUS_PUBLISHED,
#             is_published=True,
#         )

#         from apps.stories.models import Story

#         # Always mark all this author's contract-eligible stories as ongoing/signed
#         # regardless of whether chapters were found above
#         Story.objects.filter(
#             author=author,
#         ).exclude(
#             contract_status='none',
#         ).update(
#             status='ongoing',
#             contract_status='signed',
#         )

#         # Recalculate chapter counts for affected stories
#         all_story_ids = list(
#             Story.objects.filter(author=author).exclude(contract_status='none')
#             .values_list('pk', flat=True)
#         )
#         for story_id in set(story_ids + all_story_ids):
#             Story.objects.filter(pk=story_id).update(
#                 total_chapters=Chapter.objects.filter(story_id=story_id).count(),
#                 word_count=Chapter.objects.filter(story_id=story_id).aggregate(
#                     total=models.Sum('word_count')
#                 )['total'] or 0
#             )
#         return published_count

# class ChapterUnlock(models.Model):
#     user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='unlocked_chapters')
#     chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='unlocked_by')
#     coins_spent= models.PositiveSmallIntegerField()
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         db_table      = 'chapter_unlocks'
#         unique_together = ('user', 'chapter')


# class FreeChapterSchedule(models.Model):
#     """One free chapter per story per day for a user."""
#     user       = models.ForeignKey(User, on_delete=models.CASCADE)
#     story      = models.ForeignKey('stories.Story', on_delete=models.CASCADE)
#     date       = models.DateField(auto_now_add=True)
#     chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE)

#     class Meta:
#         db_table      = 'free_chapter_schedules'
#         unique_together = ('user', 'story', 'date')


# from django.db import models
# from django.contrib.auth import get_user_model
# from ckeditor.fields import RichTextField

# User = get_user_model()

# from html.parser import HTMLParser

# class HTMLStripper(HTMLParser):
#     def __init__(self):
#         super().__init__()
#         self.reset()
#         self.fed = []
#     def handle_data(self, d):
#         self.fed.append(d)
#     def get_data(self):
#         return ' '.join(self.fed)

# def strip_html(html):
#     s = HTMLStripper()
#     s.feed(html or '')
#     return s.get_data()

# def count_words(html):
#     text = strip_html(html)
#     return len([w for w in text.split() if w.strip()])



# import re
# import bleach

# ALLOWED_TAGS = [
#     'p', 'br', 'strong', 'em', 'u', 's', 'h1', 'h2', 'h3',
#     'ul', 'ol', 'li', 'blockquote', 'span', 'div',
# ]

# ALLOWED_ATTRS = {
#     '*': ['style'],
#     'a': ['href', 'title'],
# }

# def strip_html(html: str) -> str:
#     """Remove all HTML tags, returning plain text."""
#     return re.sub(r'<[^>]+>', ' ', html or '')

# def clean_chapter_content(html: str) -> str:
#     """Sanitise HTML: remove disallowed tags and strip hardcoded black/white colors."""
#     cleaned = bleach.clean(html or '', tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS, strip=True)
#     cleaned = re.sub(
#         r'color\s*:\s*(#000(000)?|#fff(fff)?|black|white|rgb\(0,\s*0,\s*0\)|rgb\(255,\s*255,\s*255\))\s*;?',
#         '',
#         cleaned,
#         flags=re.IGNORECASE,
#     )
#     return cleaned

# def count_words(html: str) -> int:
#     """Count words from HTML content by stripping tags first."""
#     plain = strip_html(html)
#     return len(plain.split())


# class Chapter(models.Model):
#     story          = models.ForeignKey('stories.Story', on_delete=models.CASCADE, related_name='chapters')
#     title          = models.CharField(max_length=255)
#     chapter_number = models.PositiveIntegerField()
#     content        = RichTextField()
#     word_count     = models.PositiveIntegerField(default=0)
#     is_locked      = models.BooleanField(default=True)
#     coin_cost      = models.PositiveSmallIntegerField(default=20)
#     is_published   = models.BooleanField(default=False)
#     views          = models.PositiveIntegerField(default=0)
#     unlocks        = models.PositiveIntegerField(default=0)
#     scheduled_at   = models.DateTimeField(blank=True, null=True)
#     created_at     = models.DateTimeField(auto_now_add=True)
#     updated_at     = models.DateTimeField(auto_now=True)

#     @property
#     def estimated_read_minutes(self):
#         return max(1, self.word_count // 200)

#     class Meta:
#         db_table        = 'chapters'
#         ordering        = ['chapter_number']
#         unique_together = ('story', 'chapter_number')

#     def __str__(self):
#         return f'{self.story.title} — Ch.{self.chapter_number}: {self.title}'

#     def save(self, *args, **kwargs):
#         self.content    = clean_chapter_content(self.content)   # sanitise before saving
#         self.word_count = count_words(self.content)             # count from clean HTML
#         super().save(*args, **kwargs)

#         from apps.stories.models import Story
#         Story.objects.filter(pk=self.story_id).update(
#             total_chapters=Chapter.objects.filter(
#                 story_id=self.story_id, is_published=True
#             ).count(),
#             word_count=Chapter.objects.filter(
#                 story_id=self.story_id
#             ).aggregate(
#                 total=models.Sum('word_count')
#             )['total'] or 0,
#         )



# # class Chapter(models.Model):
# #     story        = models.ForeignKey('stories.Story', on_delete=models.CASCADE, related_name='chapters')
# #     title        = models.CharField(max_length=255)
# #     chapter_number = models.PositiveIntegerField()
# #     content      = RichTextField()#= models.TextField()
# #     word_count   = models.PositiveIntegerField(default=0)
# #     is_locked    = models.BooleanField(default=True)
# #     coin_cost    = models.PositiveSmallIntegerField(default=20)
# #     is_published = models.BooleanField(default=False)
# #     views        = models.PositiveIntegerField(default=0)
# #     unlocks      = models.PositiveIntegerField(default=0)
# #     scheduled_at = models.DateTimeField(blank=True, null=True)
# #     created_at   = models.DateTimeField(auto_now_add=True)
# #     updated_at   = models.DateTimeField(auto_now=True)

# #     @property
# #     def estimated_read_minutes(self):
# #         return max(1, self.word_count // 200)
          

# #     class Meta:
# #         db_table      = 'chapters'
# #         ordering      = ['chapter_number']
# #         unique_together = ('story', 'chapter_number')

# #     def __str__(self):
# #         return f'{self.story.title} — Ch.{self.chapter_number}: {self.title}'

# #     def save(self, *args, **kwargs):
# #        self.word_count = count_words(self.content)  # ← replaces len(self.content.split())
# #        super().save(*args, **kwargs)
# #        # Update story word count and chapter count
# #        from apps.stories.models import Story
# #        Story.objects.filter(pk=self.story_id).update(
# #            total_chapters=Chapter.objects.filter(story_id=self.story_id, is_published=True).count(),
# #            word_count=Chapter.objects.filter(story_id=self.story_id).aggregate(
# #                total=models.Sum('word_count')
# #            )['total'] or 0
# #        )
# """
#       @property
#       def estimated_read_minutes(self):
#           return max(1, self.word_count // 200)
# """

# class ChapterUnlock(models.Model):
#     user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='unlocked_chapters')
#     chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='unlocked_by')
#     coins_spent= models.PositiveSmallIntegerField()
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         db_table      = 'chapter_unlocks'
#         unique_together = ('user', 'chapter')


# class FreeChapterSchedule(models.Model):
#     """One free chapter per story per day for a user."""
#     user       = models.ForeignKey(User, on_delete=models.CASCADE)
#     story      = models.ForeignKey('stories.Story', on_delete=models.CASCADE)
#     date       = models.DateField(auto_now_add=True)
#     chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE)

#     class Meta:
#         db_table      = 'free_chapter_schedules'
#         unique_together = ('user', 'story', 'date')

from django.db import models
from django.contrib.auth import get_user_model
from ckeditor.fields import RichTextField

User = get_user_model()

from html.parser import HTMLParser

class HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reset()
        self.fed = []
    def handle_data(self, d):
        self.fed.append(d)
    def get_data(self):
        return ' '.join(self.fed)

def strip_html(html):
    s = HTMLStripper()
    s.feed(html or '')
    return s.get_data()

def count_words(html):
    text = strip_html(html)
    return len([w for w in text.split() if w.strip()])


def apply_lock_from_chapter(story):
    """Set is_locked on all chapters of a story based on story.lock_from_chapter.
    lock_from_chapter=None → all unlocked.
    lock_from_chapter=5    → chapters 1-4 unlocked, 5+ locked.
    """
    lock_from = story.lock_from_chapter
    if lock_from is None:
        # No locking — unlock everything
        Chapter.objects.filter(story=story).update(is_locked=False)
    else:
        Chapter.objects.filter(story=story, chapter_number__lt=lock_from).update(is_locked=False)
        Chapter.objects.filter(story=story, chapter_number__gte=lock_from).update(is_locked=True)


class Chapter(models.Model):
    story        = models.ForeignKey('stories.Story', on_delete=models.CASCADE, related_name='chapters')
    title        = models.CharField(max_length=255)
    chapter_number = models.PositiveIntegerField()
    content      = RichTextField()
    word_count   = models.PositiveIntegerField(default=0)
    is_locked    = models.BooleanField(default=False)
    coin_cost    = models.PositiveSmallIntegerField(default=20)
    is_published = models.BooleanField(default=False)

    # ── Editorial workflow status ─────────────────────────────────────────────
    #
    # Flow for authors WITHOUT a contract:
    #   draft → submitted → pending_review (threshold hit) →
    #   se_reviewing → se_revision (back to author) OR se_approved →
    #   contract_sent → contracted → published
    #
    # Flow for authors WITH a contract (has_contract=True on AuthorProfile):
    #   draft → published  (immediate, no review)
    #
    STATUS_DRAFT          = 'draft'           # author is still writing
    STATUS_SUBMITTED      = 'submitted'       # author saved/submitted, awaiting threshold
    STATUS_PENDING_REVIEW = 'pending_review'  # threshold hit — in SE queue
    STATUS_SE_REVIEWING   = 'se_reviewing'    # SE has opened and is actively reviewing
    STATUS_SE_REVISION    = 'se_revision'     # SE sent back to author for edits
    STATUS_SE_APPROVED    = 'se_approved'     # SE approved — CE can now send contract
    STATUS_CONTRACT_SENT  = 'contract_sent'   # CE sent contract, awaiting author signature
    STATUS_CONTRACTED     = 'contracted'      # author signed contract
    STATUS_PUBLISHED      = 'published'       # live on platform
    STATUS_REJECTED       = 'rejected'        # removed / does not meet standards

    STATUS_CHOICES = [
        (STATUS_DRAFT,          'Draft'),
        (STATUS_SUBMITTED,      'Submitted'),
        (STATUS_PENDING_REVIEW, 'Pending SE Review'),
        (STATUS_SE_REVIEWING,   'SE Reviewing'),
        (STATUS_SE_REVISION,    'Revision Requested by SE'),
        (STATUS_SE_APPROVED,    'SE Approved'),
        (STATUS_CONTRACT_SENT,  'Contract Sent'),
        (STATUS_CONTRACTED,     'Contracted'),
        (STATUS_PUBLISHED,      'Published'),
        (STATUS_REJECTED,       'Rejected'),
    ]

    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT,
        db_index=True,
    )

    # ── SE review fields ──────────────────────────────────────────────────────
    reviewed_by_se  = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='se_reviewed_chapters',
        limit_choices_to={'role': 'se'},
    )
    se_note         = models.TextField(
        blank=True,
        help_text='SE feedback visible to the author — revision notes or approval message.',
    )
    reviewed_at     = models.DateTimeField(null=True, blank=True)

    views        = models.PositiveIntegerField(default=0)
    unlocks      = models.PositiveIntegerField(default=0)
    scheduled_at = models.DateTimeField(blank=True, null=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    @property
    def estimated_read_minutes(self):
        return max(1, self.word_count // 200)

    class Meta:
        db_table      = 'chapters'
        ordering      = ['chapter_number']
        unique_together = ('story', 'chapter_number')

    def __str__(self):
        return f'{self.story.title} — Ch.{self.chapter_number}: {self.title}'

    def save(self, *args, **kwargs):
        _is_new = self.pk is None
        # Editor-typed (<div> lines) and pasted (Google Docs/Word inline
        # styles) content is normalised to the plain paragraphs bulk upload
        # produces, so every reader shows it the same way.
        update_fields = kwargs.get('update_fields')
        if update_fields is None or 'content' in update_fields:
            from .html_clean import clean_chapter_html
            self.content = clean_chapter_html(self.content)
        self.word_count = count_words(self.content)

        # When the story has "lock from chapter N", every chapter follows it —
        # including chapters added or published later, and whatever lock
        # switch value the author's app sends. (Without this, chapters added
        # after the lock was set stayed free.)
        from apps.stories.models import Story
        lock_from = (Story.objects.filter(pk=self.story_id)
                     .values_list('lock_from_chapter', flat=True).first())
        if lock_from:
            self.is_locked = self.chapter_number >= lock_from
            update_fields = kwargs.get('update_fields')
            if update_fields is not None and 'is_locked' not in update_fields:
                kwargs['update_fields'] = list(update_fields) + ['is_locked']

        super().save(*args, **kwargs)

        # Auto-trigger review threshold or auto-publish contracted authors
        self._check_editorial_trigger(is_new=_is_new)

        from apps.stories.models import Story
        Story.objects.filter(pk=self.story_id).update(
            total_chapters=Chapter.objects.filter(story_id=self.story_id).count(),
            word_count=Chapter.objects.filter(story_id=self.story_id).aggregate(
                total=models.Sum('word_count')
            )['total'] or 0
        )

    def _check_editorial_trigger(self, is_new=True):
        """
        Called after every save.

        Case A — author has a signed contract:
            NEW chapters are published immediately.
            EDITS to existing chapters go through the edit-request review flow
            (handled by the view layer) — we do nothing here.

        Case B — author has NO contract yet:
            Count how many submitted/draft chapters this story has.
            Once the count hits the platform threshold, flip ALL of them
            to 'pending_review' so they enter the SE queue together.
            The threshold is set globally in PlatformSettings (default 5)
            but can be overridden per-story via Story.review_threshold_override.
        """
        from apps.stories.models import Story, PlatformSettings
        try:
            story   = Story.objects.select_related('author__author_profile').get(pk=self.story_id)
            profile = story.author.author_profile
        except Exception:
            return

        # Case A: contracted author — auto-save/manual save always stays a
        # draft. Publishing happens only on explicit intent (Publish button →
        # PublishChapterView, or the is_publish flag). Held chapters are still
        # published in bulk by the contract-signing flow, which calls
        # publish_held_chapters_for_author directly.
        if profile.has_contract:
            return

        # Case B: no contract — check chapter threshold

        # Determine threshold (story override → platform setting → hard default)
        threshold = (
            story.review_threshold_override
            if story.review_threshold_override
            else PlatformSettings.get_threshold()
        )

        # Count ALL chapters on this story (regardless of status)
        # so that the threshold fires correctly even if some chapters
        # have already moved past draft/submitted in a prior cycle.
        pool_count = Chapter.objects.filter(story=story).count()

        if pool_count >= threshold:
            # Mark story as contract-eligible so the dashboard shows the Apply button.
            # Do NOT auto-submit — the author must click Apply manually.
            Story.objects.filter(pk=story.pk).update(contract_eligible=True)

            # Notify the author once (only on the exact chapter that hits the threshold)
            if pool_count == threshold:
                try:
                    from apps.notifications.services import on_contract_threshold_reached
                    on_contract_threshold_reached(story.author, story)
                except Exception:
                    pass

    @classmethod
    def publish_held_chapters_for_author(cls, author):
        held_statuses = [
            cls.STATUS_DRAFT,
            cls.STATUS_SUBMITTED,
            cls.STATUS_PENDING_REVIEW,
            cls.STATUS_SE_REVIEWING,
            cls.STATUS_SE_REVISION,
            cls.STATUS_SE_APPROVED,
            cls.STATUS_CONTRACT_SENT,
        ]
        held_qs = cls.objects.filter(
            story__author=author,
            status__in=held_statuses,
            is_published=False,
        )
        story_ids = list(held_qs.values_list('story_id', flat=True).distinct())
        published_count = held_qs.update(
            status=cls.STATUS_PUBLISHED,
            is_published=True,
        )

        from apps.stories.models import Story

        # Mark signing-pipeline stories as ongoing/signed — explicitly skip rejected ones
        _signing_statuses = ['under_review', 'se_approved', 'contract_sent', 'awaiting_signature', 'signed']
        # (books taken down / suspended stay down)
        Story.objects.filter(
            author=author,
            contract_status__in=_signing_statuses,
        ).exclude(status='rejected').update(
            status='ongoing',
            contract_status='signed',
        )

        # Apply per-story lock_from_chapter setting to all published chapters
        for story in Story.objects.filter(author=author, contract_status='signed'):
            apply_lock_from_chapter(story)

        # Recalculate chapter counts for affected stories
        all_story_ids = list(
            Story.objects.filter(author=author, contract_status='signed')
            .values_list('pk', flat=True)
        )
        for story_id in set(story_ids + all_story_ids):
            Story.objects.filter(pk=story_id).update(
                total_chapters=Chapter.objects.filter(story_id=story_id).count(),
                word_count=Chapter.objects.filter(story_id=story_id).aggregate(
                    total=models.Sum('word_count')
                )['total'] or 0
            )

        # Push notifications to bookmarkers for each story that had chapters published
        if story_ids and published_count > 0:
            try:
                from apps.notifications.services import on_new_chapter as _on_new_chapter
                for sid in story_ids:
                    s = Story.objects.filter(pk=sid).first()
                    if not s:
                        continue
                    latest_ch = cls.objects.filter(
                        story=s, is_published=True
                    ).order_by('-chapter_number').first()
                    if latest_ch:
                        _on_new_chapter(s, latest_ch.title)
            except Exception:
                pass

        return published_count

class ChapterUnlock(models.Model):
    METHOD_COINS, METHOD_FREE_DAILY, METHOD_DOWNLOAD = 'coins', 'free_daily', 'download'
    METHOD_CHOICES = [(METHOD_COINS, 'Coins'), (METHOD_FREE_DAILY, 'Daily free chapter'),
                      (METHOD_DOWNLOAD, 'Bought with the book download')]
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='unlocked_chapters')
    chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='unlocked_by')
    coins_spent= models.PositiveSmallIntegerField()
    # Of coins_spent, how many were bonus coins (the rest were purchased).
    # Null on unlocks made before this was recorded.
    bonus_spent = models.PositiveSmallIntegerField(null=True, blank=True)
    method     = models.CharField(max_length=12, choices=METHOD_CHOICES, default=METHOD_COINS, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table      = 'chapter_unlocks'
        unique_together = ('user', 'chapter')


class ChapterUnlockEarning(models.Model):
    """An author's share of one chapter unlock, held until editorial releases it.

    The reader's coins are debited at unlock time, but the author's cut is only
    recorded here — nothing reaches their balance until an SE, CE or admin calls
    `release()`. Holding the money rather than paying it out and clawing it back
    means a refund or a fraud reversal is a status change, not a negative
    balance, and it gives editorial a checkpoint on unlock revenue.
    """
    STATUS_HELD     = 'held'
    STATUS_RELEASED = 'released'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES  = [
        (STATUS_HELD,     'Held — awaiting editorial release'),
        (STATUS_RELEASED, 'Released to author'),
        (STATUS_REJECTED, 'Rejected — never paid'),
    ]

    author      = models.ForeignKey(User, on_delete=models.CASCADE,
                      related_name='chapter_unlock_earnings')
    chapter     = models.ForeignKey(Chapter, on_delete=models.CASCADE,
                      related_name='unlock_earnings')
    unlock      = models.OneToOneField('ChapterUnlock', on_delete=models.SET_NULL,
                      null=True, blank=True, related_name='earning')
    coins       = models.PositiveIntegerField(
                      help_text="The author's share, credited on release.")
    coins_spent = models.PositiveIntegerField(
                      help_text='What the reader paid, kept for audit.')
    status      = models.CharField(max_length=10, choices=STATUS_CHOICES,
                      default=STATUS_HELD, db_index=True)
    released_by = models.ForeignKey(User, on_delete=models.SET_NULL,
                      null=True, blank=True,
                      related_name='released_chapter_earnings')
    released_at = models.DateTimeField(null=True, blank=True)
    note        = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chapter_unlock_earnings'
        ordering = ['-created_at']
        indexes  = [models.Index(fields=['author', 'status'])]

    def __str__(self):
        return f'{self.author} · {self.coins} coins · {self.status}'

    def release(self, by=None, note=''):
        """Credit the held coins to the author. Idempotent.

        Returns True if this call did the crediting, False if the earning was
        already resolved — so a double-click in the admin can't pay twice.
        """
        from django.db import transaction
        from django.utils import timezone as _tz

        with transaction.atomic():
            fresh = (ChapterUnlockEarning.objects
                     .select_for_update().get(pk=self.pk))
            if fresh.status != self.STATUS_HELD:
                return False

            self.author.add_coins(
                self.coins,
                reason=f'Chapter unlock revenue — Ch.{self.chapter.chapter_number} '
                       f'of {self.chapter.story.title}',
            )
            fresh.status      = self.STATUS_RELEASED
            fresh.released_by = by
            fresh.released_at = _tz.now()
            if note:
                fresh.note = note
            fresh.save(update_fields=['status', 'released_by', 'released_at', 'note'])

        self.refresh_from_db()
        return True

    def reject(self, by=None, note=''):
        """Resolve the earning without paying it. Idempotent, like release()."""
        from django.db import transaction
        from django.utils import timezone as _tz

        with transaction.atomic():
            fresh = (ChapterUnlockEarning.objects
                     .select_for_update().get(pk=self.pk))
            if fresh.status != self.STATUS_HELD:
                return False
            fresh.status      = self.STATUS_REJECTED
            fresh.released_by = by
            fresh.released_at = _tz.now()
            if note:
                fresh.note = note
            fresh.save(update_fields=['status', 'released_by', 'released_at', 'note'])

        self.refresh_from_db()
        return True


class ChapterAdAccess(models.Model):
    """One rewarded-ad view of a locked chapter.

    Deliberately *not* a ChapterUnlock. Nothing reads these rows when deciding
    whether a chapter is unlocked, so the chapter re-locks the moment it is
    fetched again — an ad buys a single read, coins buy the chapter. Rows exist
    only to enforce the daily cap and to report on ad-funded reads, so repeats
    are expected and there is no unique constraint.
    """
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ad_chapter_accesses')
    chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='ad_accesses')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chapter_ad_accesses'
        # The daily cap counts a user's rows for today on every ad read.
        indexes  = [models.Index(fields=['user', 'created_at'])]

    def __str__(self):
        return f'{self.user} · Ch.{self.chapter.chapter_number} (ad)'


class ChapterEditRequest(models.Model):
    """
    Holds a pending edit for a published chapter.
    The live chapter is untouched until SE approves.
    """
    STATUS_PENDING  = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES  = [
        (STATUS_PENDING,  'Pending SE Review'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    chapter         = models.ForeignKey(Chapter, on_delete=models.CASCADE,
                          related_name='edit_requests')
    author          = models.ForeignKey(User, on_delete=models.CASCADE,
                          related_name='chapter_edit_requests')
    pending_title   = models.CharField(max_length=255, blank=True)
    pending_content = RichTextField()
    # Snapshot of the chapter as it was before the author's edit — used to
    # restore the live version when an SE rejects the edit.
    original_title   = models.CharField(max_length=255, blank=True, default='')
    original_content = models.TextField(blank=True, default='')
    status          = models.CharField(max_length=10, choices=STATUS_CHOICES,
                          default=STATUS_PENDING, db_index=True)
    se_note         = models.TextField(blank=True,
                          help_text='SE feedback to the author on this edit.')
    reviewed_by     = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                          related_name='chapter_edit_reviews',
                          limit_choices_to={'role__in': ['se', 'ce']})
    submitted_at    = models.DateTimeField(auto_now_add=True)
    reviewed_at     = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'chapter_edit_requests'
        ordering = ['-submitted_at']

    def __str__(self):
        return f'Edit request — {self.chapter} [{self.status}]'


class FreeChapterSchedule(models.Model):
    """One free chapter per story per day for a user."""
    user       = models.ForeignKey(User, on_delete=models.CASCADE)
    story      = models.ForeignKey('stories.Story', on_delete=models.CASCADE)
    date       = models.DateField(auto_now_add=True)
    chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE)

    class Meta:
        db_table      = 'free_chapter_schedules'
        unique_together = ('user', 'story', 'date')

# ══════════════════════════════════════════════════════════════════════════════
#  VIP reads → author pay (monthly pool, per VIP reader)
# ══════════════════════════════════════════════════════════════════════════════

class VipChapterRead(models.Model):
    """A VIP reader opened (or downloaded) a locked chapter they didn't buy.
    One row per reader, chapter and month — what the monthly VIP payout splits."""
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vip_reads')
    chapter    = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='vip_reads')
    author     = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vip_reads_received')
    coin_cost  = models.PositiveSmallIntegerField(help_text='Chapter price when read (what it would have cost).')
    month      = models.DateField(help_text='First day of the month.')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'vip_chapter_reads'
        unique_together = ('user', 'chapter', 'month')
        indexes = [models.Index(fields=['month', 'user'])]


class VipPayoutRun(models.Model):
    """The monthly VIP statement. When a reader's VIP payment covers more than
    the chapters they read, the excess is not paid out — it is recorded here
    (excess_ignored_usd) so it's visible."""
    month               = models.DateField(unique=True, help_text='First day of the month.')
    vip_readers         = models.PositiveIntegerField(default=0)
    vip_revenue_usd     = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    author_pool_usd     = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reads_value_usd     = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid_to_authors_usd = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    excess_ignored_usd  = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    readers_with_excess = models.PositiveIntegerField(default=0)
    readers_scaled_down = models.PositiveIntegerField(default=0,
        help_text='Readers who read more than their payment covered (authors split their pool).')
    created_at          = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'vip_payout_runs'
        ordering = ['-month']

    def __str__(self):
        return f'VIP payout {self.month:%B %Y}'


class VipEarning(models.Model):
    """An author's VIP-read pay for one month, held until their SE approves it
    (same queue as chapter-unlock earnings)."""
    STATUS_HELD, STATUS_RELEASED, STATUS_REJECTED = 'held', 'released', 'rejected'
    STATUS_CHOICES = [(STATUS_HELD, 'Held — awaiting editorial release'),
                      (STATUS_RELEASED, 'Released to author'),
                      (STATUS_REJECTED, 'Rejected — never paid')]

    run         = models.ForeignKey(VipPayoutRun, on_delete=models.CASCADE, related_name='earnings')
    author      = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vip_earnings')
    reads       = models.PositiveIntegerField(default=0)
    usd         = models.DecimalField(max_digits=10, decimal_places=4)
    coins       = models.PositiveIntegerField(help_text='Credited on release (100 coins = $1).')
    status      = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_HELD, db_index=True)
    released_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='released_vip_earnings')
    released_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'vip_earnings'
        unique_together = ('run', 'author')

    def _resolve(self, status, by):
        from django.db import transaction
        from django.utils import timezone as _tz
        with transaction.atomic():
            fresh = VipEarning.objects.select_for_update().get(pk=self.pk)
            if fresh.status != self.STATUS_HELD:
                return False
            if status == self.STATUS_RELEASED and fresh.coins:
                fresh.author.add_coins(fresh.coins, reason=f'VIP reads — {fresh.run.month:%B %Y}')
            fresh.status, fresh.released_by, fresh.released_at = status, by, _tz.now()
            fresh.save(update_fields=['status', 'released_by', 'released_at'])
        self.refresh_from_db()
        return True

    def release(self, by=None):
        return self._resolve(self.STATUS_RELEASED, by)

    def reject(self, by=None):
        return self._resolve(self.STATUS_REJECTED, by)


def record_vip_read(user, chapter):
    """Count a VIP reader opening a locked chapter they haven't bought.
    Authors reading their own work and already-unlocked chapters don't count."""
    if not chapter.is_locked or not getattr(user, 'is_authenticated', False):
        return
    story = chapter.story
    if story.author_id == user.pk:
        return
    if ChapterUnlock.objects.filter(user=user, chapter=chapter).exists():
        return
    from django.utils import timezone as _tz
    VipChapterRead.objects.get_or_create(
        user=user, chapter=chapter, month=_tz.localdate().replace(day=1),
        defaults={'author_id': story.author_id, 'coin_cost': chapter.coin_cost},
    )
