"""/api/promos/… — promotions shown when the app opens (a book, or a web page)."""
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response

from .models import InAppPromo, PromoPush, PromoView

MAX_IMAGE_MB = 8


def can_manage(user):
    return bool(user and user.is_authenticated and
                (user.is_superuser or getattr(user, 'role', '') in ('admin', 'ce', 'se', 'promo')))


def can_edit(user, promo):
    """Admins and chief editors edit any promotion; senior editors their own."""
    if not can_manage(user):
        return False
    return user.is_superuser or user.role in ('admin', 'ce', 'promo') or promo.created_by_id == user.pk


class CanManage(BasePermission):
    message = 'Promotions are managed by admins and editors.'

    def has_permission(self, request, view):
        return can_manage(request.user)


def _abs(request, f):
    try:
        return request.build_absolute_uri(f.url) if f else None
    except Exception:
        return None


def _story(request, s):
    return {'id': s.pk, 'slug': s.slug, 'title': s.title, 'author': s.author.username if s.author_id else '',
            'cover': _abs(request, s.cover_image)}


def _public(request, p):
    # Older app versions need a `story` and skip promotions without one, so
    # web-link promotions only reach app versions that understand them.
    return {'id': p.id, 'kind': p.kind, 'image': _abs(request, p.image), 'tagline': p.tagline,
            'button_text': p.button_text or 'View more', 'show_button': p.show_button,
            'skip_seconds': p.skip_seconds, 'link_type': p.link_type,
            'link_url': p.link_url if p.link_type == InAppPromo.LINK_WEB else '',
            'story': _story(request, p.story) if p.story_id else None}


def _manage(request, p):
    return {**_public(request, p), 'name': p.name, 'starts_at': p.starts_at.isoformat(),
            'ends_at': p.ends_at.isoformat() if p.ends_at else None, 'is_active': p.is_active,
            'live': p.is_live(), 'priority': p.priority, 'impressions': p.impressions, 'clicks': p.clicks,
            'created_by': p.created_by.username if p.created_by_id else None,
            'can_edit': can_edit(request.user, p), 'created_at': p.created_at.isoformat()}


# ── App ───────────────────────────────────────────────────────────────────────

@api_view(['GET'])
@permission_classes([AllowAny])
def next_promo(request):
    """GET /api/promos/next/?seen=3,5 — the one promotion to show on this app
    launch (or {"promo": null}). Live promotions take turns: each launch shows
    the one after the last this reader saw (book 1, book 2, book 1, …).
    `seen` is the device's list of ids shown so far, in order — used for
    readers who aren't signed in."""
    from apps.stories.models import explicit_blocked, Story
    now = timezone.now()
    qs = (InAppPromo.objects.filter(is_active=True, starts_at__lte=now)
          .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
          .exclude(story__status__in=['draft', 'rejected']).exclude(story__author__is_banned=True)
          .select_related('story__author').order_by('-priority', 'starts_at', 'id'))
    live = [p for p in qs[:30]
            if not (p.kind == InAppPromo.KIND_SPLASH and not p.image)       # full screen needs its poster
            and not (p.story_id and explicit_blocked(p.story, request.user, request))]
    if not live:
        return Response({'promo': None})
    ids = [p.id for p in live]
    last = None
    if request.user.is_authenticated:
        last = (PromoView.objects.filter(user=request.user, promo_id__in=ids)
                .order_by('-seen_at').values_list('promo_id', flat=True).first())
    if last is None:
        seen = [int(x) for x in (request.query_params.get('seen') or '').split(',') if x.strip().isdigit()]
        last = next((s for s in reversed(seen) if s in ids), None)
    nxt = live[(ids.index(last) + 1) % len(live)] if last in ids else live[0]
    return Response({'promo': _public(request, nxt)})


@api_view(['POST'])
@permission_classes([AllowAny])
def promo_event(request, pk, event):
    """POST /api/promos/<id>/seen/ | /click/"""
    p = get_object_or_404(InAppPromo, pk=pk)
    user = request.user if request.user.is_authenticated else None
    if event == 'seen':
        InAppPromo.objects.filter(pk=pk).update(impressions=F('impressions') + 1)
        if user:
            v, created = PromoView.objects.get_or_create(promo=p, user=user)
            if not created:     # remember the latest showing (promotions take turns)
                PromoView.objects.filter(pk=v.pk).update(seen_at=timezone.now())
    elif event == 'click':
        InAppPromo.objects.filter(pk=pk).update(clicks=F('clicks') + 1)
        if user:
            v, _ = PromoView.objects.get_or_create(promo=p, user=user)
            if not v.clicked_at:
                PromoView.objects.filter(pk=v.pk).update(clicked_at=timezone.now())
    else:
        return Response({'detail': 'Unknown event.'}, status=404)
    return Response({'ok': True})


# ── Dashboard (/promotions/) ──────────────────────────────────────────────────

def _apply(p, data, files):
    """Copy form fields onto a promotion. Returns an error message or None."""
    from apps.stories.models import Story
    if 'link_type' in data:
        if data['link_type'] not in (InAppPromo.LINK_BOOK, InAppPromo.LINK_WEB):
            return 'Choose what a tap opens: a book or a web page.'
        p.link_type = data['link_type']
    if data.get('story_id'):
        story = Story.objects.filter(pk=data.get('story_id')).first()
        if not story:
            return 'Choose a book to promote.'
        p.story = story
    if 'link_url' in data:
        p.link_url = str(data.get('link_url') or '').strip()[:500]
    if 'show_button' in data:
        p.show_button = str(data['show_button']).lower() in ('1', 'true', 'on', 'yes')
    if 'kind' in data:
        if data['kind'] not in (InAppPromo.KIND_SPLASH, InAppPromo.KIND_POPUP):
            return 'Unknown promotion style.'
        p.kind = data['kind']
    for f, n in (('name', 120), ('tagline', 140), ('button_text', 30)):
        if f in data:
            setattr(p, f, str(data.get(f) or '').strip()[:n])
    if 'skip_seconds' in data:
        try:
            p.skip_seconds = max(1, min(int(data['skip_seconds']), 15))
        except (TypeError, ValueError):
            return 'Countdown must be a number of seconds.'
    if 'priority' in data:
        try:
            p.priority = int(data['priority'] or 0)
        except (TypeError, ValueError):
            pass
    for f in ('starts_at', 'ends_at'):
        if f in data:
            v = data.get(f)
            dt = parse_datetime(v) if v else None
            if v and not dt:
                return 'Use a valid date and time.'
            if dt and timezone.is_naive(dt):
                dt = timezone.make_aware(dt)
            if f == 'starts_at':
                p.starts_at = dt or timezone.now()
            else:
                p.ends_at = dt
    if 'is_active' in data:
        p.is_active = str(data['is_active']).lower() in ('1', 'true', 'on', 'yes')
    if files.get('image'):
        img = files['image']
        if img.size > MAX_IMAGE_MB * 1024 * 1024:
            return f'The image is over {MAX_IMAGE_MB} MB.'
        if not (img.content_type or '').startswith('image/'):
            return 'Upload a picture (JPG, PNG or WebP).'
        p.image = img
    elif str(data.get('remove_image', '')).lower() in ('1', 'true'):
        p.image = None
    if p.ends_at and p.ends_at <= p.starts_at:
        return 'The end must be after the start.'
    if p.kind == InAppPromo.KIND_SPLASH and not p.image:
        return 'A full-screen promotion needs a poster image.'
    if p.link_type == InAppPromo.LINK_WEB:
        if not p.link_url.lower().startswith(('https://', 'http://')):
            return 'Enter the web page address, starting with https://'
        if not p.image:
            return 'A web-page promotion needs a picture (there is no book cover to show).'
        p.story = None
    elif not p.story_id:
        return 'Choose a book to promote.'
    return None


@api_view(['GET', 'POST'])
@permission_classes([CanManage])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def manage(request):
    if request.method == 'GET':
        qs = InAppPromo.objects.select_related('story__author', 'created_by')
        status = request.query_params.get('status')
        now = timezone.now()
        if status == 'live':
            qs = qs.filter(is_active=True, starts_at__lte=now).filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
        elif status == 'scheduled':
            qs = qs.filter(is_active=True, starts_at__gt=now)
        elif status == 'ended':
            qs = qs.filter(Q(is_active=False) | Q(ends_at__lte=now))
        return Response({'results': [_manage(request, p) for p in qs[:200]],
                         'me': {'can_edit_all': request.user.is_superuser or request.user.role in ('admin', 'ce')}})
    p = InAppPromo(created_by=request.user)
    err = _apply(p, request.data, request.FILES)
    if err:
        return Response({'detail': err}, status=400)
    p.save()
    return Response(_manage(request, p), status=201)


@api_view(['PATCH', 'DELETE'])
@permission_classes([CanManage])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def manage_detail(request, pk):
    p = get_object_or_404(InAppPromo.objects.select_related('story__author'), pk=pk)
    if not can_edit(request.user, p):
        return Response({'detail': 'Only admins, chief editors or its creator can change this.'}, status=403)
    if request.method == 'DELETE':
        p.delete()
        return Response(status=204)
    err = _apply(p, request.data, request.FILES)
    if err:
        return Response({'detail': err}, status=400)
    p.save()
    return Response(_manage(request, p))


@api_view(['GET'])
@permission_classes([CanManage])
def books(request):
    """Books to promote (live ones only)."""
    from apps.stories.models import Story
    q = (request.query_params.get('q') or '').strip()
    qs = Story.objects.exclude(status='draft').select_related('author').order_by('-total_views')
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(author__username__icontains=q))
    return Response([{**_story(request, s), 'synopsis': (s.description or '')[:200]} for s in qs[:12]])


# ── Push notifications (/promotions/ — "Push notifications") ─────────────────

def _push(request, p):
    return {'id': p.id, 'title': p.title, 'body': p.body, 'image': _abs(request, p.image),
            'link_type': p.link_type, 'link_url': p.link_url,
            'story': _story(request, p.story) if p.story_id else None,
            'audience': p.audience, 'audience_label': p.get_audience_display(),
            'send_at': p.send_at.isoformat(), 'status': p.status, 'recipients': p.recipients,
            'delivered': p.delivered, 'failed': p.failed,
            'sent_at': p.sent_at.isoformat() if p.sent_at else None,
            'created_by': p.created_by.username if p.created_by_id else None,
            'can_cancel': p.status == PromoPush.ST_SCHEDULED and can_edit(request.user, p)}


@api_view(['GET', 'POST'])
@permission_classes([CanManage])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def pushes(request):
    """GET: sent and scheduled pushes. POST: send one now, or at `send_at`."""
    from apps.stories.models import Story
    from .pushes import send_in_background
    if request.method == 'GET':
        qs = PromoPush.objects.select_related('story__author', 'created_by')[:100]
        return Response({'results': [_push(request, p) for p in qs]})
    d = request.data
    p = PromoPush(created_by=request.user, title=str(d.get('title') or '').strip()[:100],
                  body=str(d.get('body') or '').strip()[:240], link_type=d.get('link_type') or 'book',
                  audience=d.get('audience') or PromoPush.AUD_ALL)
    if not p.title or not p.body:
        return Response({'detail': 'Write a title and a message.'}, status=400)
    if p.link_type not in (InAppPromo.LINK_BOOK, InAppPromo.LINK_WEB):
        return Response({'detail': 'Choose what a tap opens: a book or a web page.'}, status=400)
    if p.audience not in dict(PromoPush.AUDIENCES):
        return Response({'detail': 'Choose who gets it.'}, status=400)
    if d.get('story_id'):
        p.story = Story.objects.filter(pk=d.get('story_id')).first()
    if p.link_type == InAppPromo.LINK_WEB:
        p.link_url = str(d.get('link_url') or '').strip()[:500]
        if not p.link_url.lower().startswith(('https://', 'http://')):
            return Response({'detail': 'Enter the web page address, starting with https://'}, status=400)
        if p.audience == PromoPush.AUD_SAVED:
            return Response({'detail': '"Readers who saved the book" needs a book link.'}, status=400)
        p.story = None
    elif not p.story:
        return Response({'detail': 'Choose a book.'}, status=400)
    img = request.FILES.get('image')
    if img:
        if img.size > MAX_IMAGE_MB * 1024 * 1024:
            return Response({'detail': f'The image is over {MAX_IMAGE_MB} MB.'}, status=400)
        if not (img.content_type or '').startswith('image/'):
            return Response({'detail': 'Upload a picture (JPG, PNG or WebP).'}, status=400)
        p.image = img
    when = d.get('send_at')
    if when:
        dt = parse_datetime(when)
        if not dt:
            return Response({'detail': 'Use a valid date and time.'}, status=400)
        p.send_at = timezone.make_aware(dt) if timezone.is_naive(dt) else dt
    p.save()
    if p.send_at <= timezone.now():
        send_in_background(p.pk)
        p.refresh_from_db()
    return Response(_push(request, p), status=201)


@api_view(['DELETE'])
@permission_classes([CanManage])
def push_detail(request, pk):
    """Cancel a scheduled push."""
    p = get_object_or_404(PromoPush, pk=pk)
    if not can_edit(request.user, p):
        return Response({'detail': 'Only admins, chief editors or its creator can cancel this.'}, status=403)
    if p.status != PromoPush.ST_SCHEDULED:
        return Response({'detail': 'This push has already gone out.'}, status=400)
    p.delete()
    return Response(status=204)


@api_view(['GET'])
@permission_classes([CanManage])
def push_reach(request):
    """How many devices a push would go to: ?audience=all&story_id=5"""
    from .pushes import tokens_for
    p = PromoPush(audience=request.query_params.get('audience') or PromoPush.AUD_ALL,
                  story_id=request.query_params.get('story_id') or None)
    return Response({'devices': len(tokens_for(p))})
