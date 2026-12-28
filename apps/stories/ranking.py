"""How the app chooses and orders books in its lists.

Two parts:

1. update_scores() — run hourly by the scheduled-jobs runner. Gives every live
   book a rank_score from:
     quality      ratings (weighted towards average until a book has enough),
                  likes, library adds and gifts per reader
     momentum     reads and unlocks in the last 7 days (also stored on its own
                  as rank_momentum, which drives Trending)
     popularity   all-time reads (softened, so old hits don't own every list)
     depth        a gentle boost for completed books and 50,000+ words; books
                  with only a few chapters are held back from the top
     freshness    a lift when a NEW CHAPTER came out recently (not just new books)

2. rotate() — picks and orders one list for one reader. It draws from the
   top-scored books with a weighted shuffle that changes every ROTATE_HOURS
   and differs per reader, so the app feels different each visit without
   hiding the best books. It also:
     - lets books the reader keeps seeing but never opens fade for them,
     - skips books already in their library or reading history (when there
       are enough others),
     - avoids the same author twice in a row,
     - makes sure a completed book appears near the start when there is one,
     - keeps one "discovery" slot for a good book that's rarely shown.

Pinned / promoted books are added in front of rotate()'s result by the views,
exactly as before. Rankings (daily, weekly…) and New Arrivals don't rotate.
"""
import hashlib
import math
import time
from collections import Counter
from datetime import timedelta

from django.core.cache import cache
from django.db.models import Count, Max, Q, Sum
from django.utils import timezone

ROTATE_HOURS = 4          # how often a reader's mix changes
POOL_FACTOR = 4           # draw from the top N × this many books
MIN_POOL = 24
SEEN_DAYS = 3             # how long "shown but not opened" is remembered
SEEN_FREE = 3             # shown this many times before it starts to fade
SEEN_FADE = 0.6           # weight × this for each extra showing


# ── 1. Scores ─────────────────────────────────────────────────────────────────

def _bayes_rating(avg, n, prior=3.6, weight=8):
    return (float(avg or 0) * n + prior * weight) / (n + weight)


def score_book(s, views7=0, unlocks7=0, bookmarks=0, last_chapter_at=None, now=None):
    """The score for one book (a Story with its counts). Higher shows more."""
    now = now or timezone.now()
    momentum = math.log1p(views7) + 1.5 * math.log1p(unlocks7)
    readers = max(s.total_views, 1)
    quality = ((_bayes_rating(s.average_rating, s.total_ratings) - 3.0) * 1.2
               + 2.0 * min((s.total_likes + 2 * bookmarks + s.total_tips) / readers, 0.5))
    popularity = 0.45 * math.log1p(s.total_views)
    depth = 0.0
    if s.status == 'completed' or s.is_completed:
        depth += 1.0                                  # gentle completed-book boost
    if s.word_count >= 50000:
        depth += 0.5
    if s.total_chapters <= 3:
        depth -= 1.5                                  # not enough to read yet
    elif s.total_chapters < 10:
        depth -= 0.4
    freshness = 0.0
    if last_chapter_at:
        age = (now - last_chapter_at).days
        freshness = 0.8 if age <= 3 else 0.4 if age <= 7 else 0.15 if age <= 21 else 0.0
    return round(momentum + quality + popularity + depth + freshness, 4), round(momentum, 4)


def update_scores():
    """Scheduled job: recompute rank_score / rank_momentum for every live book."""
    from apps.chapters.models import Chapter
    from .models import Story, StoryDailyStats
    now = timezone.now()
    since = (now - timedelta(days=7)).date()
    week = {r['story_id']: r for r in StoryDailyStats.objects.filter(date__gte=since).values('story_id')
            .annotate(v=Sum('views'), u=Sum('unlocks'))}
    last_ch = dict(Chapter.objects.filter(is_published=True).values('story_id')
                   .annotate(m=Max('created_at')).values_list('story_id', 'm'))
    # Only the fields the score needs — keeps the hourly job light on memory and time
    books = (Story.objects.exclude(status__in=['draft', 'rejected'])
             .only('id', 'status', 'is_completed', 'word_count', 'total_chapters', 'total_views', 'average_rating',
                   'total_ratings', 'total_likes', 'total_tips', 'rank_score', 'rank_momentum')
             .annotate(bm=Count('bookmarked_by')))
    changed = []
    for s in books.iterator(chunk_size=500):
        w = week.get(s.pk, {})
        score, momentum = score_book(s, w.get('v') or 0, w.get('u') or 0, s.bm, last_ch.get(s.pk), now)
        if score != s.rank_score or momentum != s.rank_momentum:
            s.rank_score, s.rank_momentum = score, momentum
            changed.append(s)
    Story.objects.bulk_update(changed, ['rank_score', 'rank_momentum'], batch_size=500)
    return f'{len(changed)} book score(s) updated'


# ── 2. Rotation ───────────────────────────────────────────────────────────────

def viewer_key(request):
    """Who is looking: the account, or (for guests) the device / connection."""
    user = getattr(request, 'user', None)
    if user is not None and getattr(user, 'is_authenticated', False):
        return f'u{user.pk}'
    meta = getattr(request, 'META', {}) or {}
    device = meta.get('HTTP_X_DEVICE_ID') or meta.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() \
        or meta.get('REMOTE_ADDR', '')
    return 'g' + hashlib.sha1(device.encode()).hexdigest()[:16]


def _rand(seed, pk):
    """A stable random number in (0, 1) for this seed and book."""
    h = hashlib.sha1(f'{seed}:{pk}'.encode()).digest()
    return (int.from_bytes(h[:8], 'big') + 1) / (2 ** 64 + 2)


def _seen_counts(viewer):
    return cache.get(f'rank-seen:{viewer}') or {}


def _note_seen(viewer, pks):
    seen = _seen_counts(viewer)
    for pk in pks:
        seen[pk] = seen.get(pk, 0) + 1
    if len(seen) > 2000:                                  # keep it small
        seen = dict(Counter(seen).most_common(1000))
    cache.set(f'rank-seen:{viewer}', seen, SEEN_DAYS * 86400)


def _already_read(user):
    if user is None or not getattr(user, 'is_authenticated', False):
        return set()
    from apps.coins.models import ReadingHistory
    from .models import Bookmark
    return (set(ReadingHistory.objects.filter(user=user).values_list('story_id', flat=True))
            | set(Bookmark.objects.filter(user=user).values_list('story_id', flat=True)))


def rotate(qs, request, key, limit=20, momentum=False, skip_read=True, tail=200):
    """Books from `qs` for this reader, best-first but varied (see module doc).
    Returns a list: the rotated first `limit`, then the rest by score (for
    paging). `key` names the list so different lists mix differently."""
    order = ('-rank_momentum', '-rank_score') if momentum else ('-rank_score', '-total_views')
    pool_size = max(limit * POOL_FACTOR, MIN_POOL)
    pool = list(qs.order_by(*order)[:pool_size + tail])
    if not pool:
        return []
    head, rest = pool[:pool_size], pool[pool_size:]
    viewer = viewer_key(request)
    user = getattr(request, 'user', None)
    seed = f'{viewer}:{key}:{int(time.time() // (ROTATE_HOURS * 3600))}'

    read = _already_read(user) if skip_read else set()
    fresh = [s for s in head if s.pk not in read]
    if len(fresh) >= limit:                               # enough unread books: hide read ones
        head = fresh + [s for s in head if s.pk in read]
        read_tail = {s.pk for s in head if s.pk in read}
    else:
        read_tail = set()

    seen = _seen_counts(viewer)
    top = max((getattr(s, 'rank_momentum' if momentum else 'rank_score') for s in head), default=0)

    def weight(s):
        v = getattr(s, 'rank_momentum' if momentum else 'rank_score')
        w = math.exp(0.8 * (v - top))                     # best books most likely, others still possible
        extra = seen.get(s.pk, 0) - SEEN_FREE
        if extra > 0:
            w *= SEEN_FADE ** extra                       # shown a lot, never opened: fade
        if s.pk in read_tail:
            w *= 0.001
        return max(w, 1e-9)

    # Weighted shuffle (Efraimidis–Spirakis): key = u ** (1 / w)
    ordered = sorted(head, key=lambda s: _rand(seed, s.pk) ** (1.0 / weight(s)), reverse=True)

    # One discovery slot: a decently scored book that's rarely read
    if len(ordered) > limit and limit >= 6:
        quiet = [s for s in ordered[limit:] if s.total_views < 500 and s.pk not in read]
        if quiet:
            pick = max(quiet, key=lambda s: _rand(seed + ':d', s.pk))
            ordered.remove(pick)
            ordered.insert(min(5, limit - 1), pick)

    # A completed book near the start, when there is one
    first = ordered[:limit]
    if not any(s.status == 'completed' or s.is_completed for s in first[:4]):
        done = next((s for s in ordered if s.status == 'completed' or s.is_completed), None)
        if done is not None:
            ordered.remove(done)
            ordered.insert(min(2, len(ordered)), done)

    # Not the same author twice in a row
    result = []
    waiting = list(ordered)
    while waiting:
        prev = result[-1].author_id if result else None
        i = next((j for j, s in enumerate(waiting) if s.author_id != prev), 0)
        result.append(waiting.pop(i))

    _note_seen(viewer, [s.pk for s in result[:limit]])
    return result + rest
