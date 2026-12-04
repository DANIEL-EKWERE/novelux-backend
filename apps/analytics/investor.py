"""Investor dashboard API — /api/investor/…

Totals and trends only: no names, emails or other personal data ever leave
these endpoints. Open to the "investor" role, admins and superusers.

Built from the same data as the master dashboard (PageVisit for activity,
Purchase / Tip for money, …) so the two never disagree. Definitions:
  * Active user      — a signed-in user who made any request in the window.
  * Gross revenue    — completed coin packs + VIP subscriptions + real-money gifts.
  * Net revenue      — gross minus app-store fees (STORE_FEE_RATE) minus what
                       authors earned (unlock shares, VIP pool, gift shares).
  * CAC              — marketing spend (entered in admin) ÷ new sign-ups.
  * Realised LTV     — revenue per user so far, for cohorts at least 3 months old.
"""
import csv
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import Count, Exists, OuterRef, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from .master import CHAPTER_OPEN, _chapter_opens_by_slug, _platform
from .models import InvestorUpdate, MarketingSpend, PageVisit

User = get_user_model()
CACHE_SECONDS = 600


class IsInvestor(BasePermission):
    message = 'The investor dashboard is for investors and admins.'

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_superuser or u.role in ('admin', 'investor')))


# ── helpers ───────────────────────────────────────────────────────────────────

def _f(v):
    return round(float(v or 0), 2)


def _pct(part, whole):
    return round(part / whole, 4) if whole else 0


def _change(now, before):
    """Change vs the previous period, as a fraction (None when there's no base)."""
    return round((now - before) / before, 4) if before else None


def _month_starts(n):
    """The first moment of each of the last n months, oldest first (local time)."""
    today = timezone.localtime()
    m = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    out = [m]
    for _ in range(n - 1):
        m = (m - timedelta(days=1)).replace(day=1)
        out.append(m)
    return list(reversed(out))


def _next_month(m):
    return (m + timedelta(days=32)).replace(day=1)


def _by_month(rows, key='m', val='n'):
    return {r[key].date().replace(day=1) if hasattr(r[key], 'date') else r[key]: r[val] for r in rows}


def _series(months, data):
    return [float(data.get(m.date(), 0) or 0) for m in months]


def _active(since, until=None):
    q = PageVisit.objects.filter(created_at__gte=since, user__isnull=False)
    if until:
        q = q.filter(created_at__lt=until)
    return q.values('user').distinct().count()


def _gross(since, until):
    from apps.coins.models import Purchase
    from apps.tips.models import Tip
    p = Purchase.objects.filter(status=Purchase.STATUS_COMPLETED, completed_at__gte=since, completed_at__lt=until)
    g = Tip.objects.filter(status=Tip.STATUS_COMPLETED, amount_usd__isnull=False,
                           created_at__gte=since, created_at__lt=until)
    return float(p.aggregate(s=Sum('amount_paid_usd'))['s'] or 0) + float(g.aggregate(s=Sum('amount_usd'))['s'] or 0)


def _payers(since, until):
    from apps.coins.models import Purchase
    from apps.tips.models import Tip
    a = set(Purchase.objects.filter(status=Purchase.STATUS_COMPLETED, completed_at__gte=since, completed_at__lt=until)
            .values_list('user_id', flat=True))
    b = set(Tip.objects.filter(status=Tip.STATUS_COMPLETED, amount_usd__isnull=False,
                               created_at__gte=since, created_at__lt=until).values_list('sender_id', flat=True))
    return len(a | b)


# Where website visitors come from (the app sends no referrer)
_SOURCES = [
    ('Search', ('google.', 'bing.', 'duckduckgo.', 'search.brave', 'yahoo.', 'yandex.', 'ecosia.', 'baidu.')),
    ('Social', ('facebook.', 'fb.', 'instagram.', 'tiktok.', 't.co', 'twitter.', 'x.com', 'threads.',
                'youtube.', 'pinterest.', 'reddit.', 'linkedin.', 'snapchat.')),
    ('Messaging', ('whatsapp', 'wa.me', 'telegram', 't.me', 'messenger.')),
]


def _source(referrer):
    r = (referrer or '').lower()
    if not r:
        return 'Direct'
    if 'novelux.app' in r or 'novelux.onrender' in r or 'huxnovel' in r:
        return None                         # moving between our own pages
    for name, hosts in _SOURCES:
        if any(h in r for h in hosts):
            return name
    return 'Other websites'


# ── money per month (shared by the dashboard and investor returns) ────────────

def money_by_month(start):
    """{first-of-month date: {coins, vip, gifts, gross, store_fees, author_earnings, net,
    marketing, expenses, expenses_by_category, profit}} for every month from `start`.
    Net = gross − app-store fees − author earnings; profit also takes off marketing
    spend and company expenses (both entered in admin)."""
    from apps.chapters.models import ChapterUnlockEarning, VipEarning
    from apps.coins.models import Purchase
    from apps.tips.models import Tip
    from .models import CompanyExpense
    store_fee = float(getattr(settings, 'STORE_FEE_RATE', 0.15))
    gift_share = float(getattr(settings, 'GIFT_AUTHOR_SHARE', 0.15))
    start_day = start.date() if hasattr(start, 'date') else start
    paid = Purchase.objects.filter(status=Purchase.STATUS_COMPLETED, completed_at__gte=start)
    coins = _by_month(paid.filter(purchase_type=Purchase.TYPE_COIN_PACK).annotate(m=TruncMonth('completed_at'))
                      .values('m').annotate(n=Sum('amount_paid_usd')))
    vip = _by_month(paid.filter(purchase_type=Purchase.TYPE_SUBSCRIPTION).annotate(m=TruncMonth('completed_at'))
                    .values('m').annotate(n=Sum('amount_paid_usd')))
    gifts = _by_month(Tip.objects.filter(status=Tip.STATUS_COMPLETED, amount_usd__isnull=False, created_at__gte=start)
                      .annotate(m=TruncMonth('created_at')).values('m').annotate(n=Sum('amount_usd')))
    unlock_coins = _by_month(ChapterUnlockEarning.objects.filter(created_at__gte=start)
                             .annotate(m=TruncMonth('created_at')).values('m').annotate(n=Sum('coins')))
    vip_pool = {r['run__month'].replace(day=1): r['n'] for r in
                VipEarning.objects.filter(run__month__gte=start_day).values('run__month').annotate(n=Sum('usd'))}
    marketing = _by_month(MarketingSpend.objects.filter(month__gte=start_day).values('month')
                          .annotate(n=Sum('amount_usd')), key='month')
    expenses = defaultdict(dict)
    for r in (CompanyExpense.objects.filter(month__gte=start_day).values('month', 'category')
              .annotate(n=Sum('amount_usd'))):
        expenses[r['month']][r['category']] = float(r['n'] or 0)
    labels = dict(CompanyExpense.CATEGORIES)

    out = {}
    m = start_day.replace(day=1)
    last = timezone.localdate().replace(day=1)
    while m <= last:
        c, v, g = float(coins.get(m) or 0), float(vip.get(m) or 0), float(gifts.get(m) or 0)
        gross = c + v + g
        fees = gross * store_fee
        authors = float(unlock_coins.get(m) or 0) / 100 + float(vip_pool.get(m) or 0) + g * gift_share
        mk = float(marketing.get(m) or 0)
        ex = expenses.get(m, {})
        ex_total = sum(ex.values())
        net = gross - fees - authors
        out[m] = {'coins': _f(c), 'vip': _f(v), 'gifts': _f(g), 'gross': _f(gross), 'store_fees': _f(fees),
                  'author_earnings': _f(authors), 'net': _f(net), 'marketing': _f(mk), 'expenses': _f(ex_total),
                  'expenses_by_category': [{'name': labels.get(k, k), 'value': _f(v2)} for k, v2 in sorted(ex.items())],
                  'profit': _f(net - mk - ex_total)}
        m = _next_month(datetime.combine(m, datetime.min.time())).date()
    return out


# ── the dashboard ─────────────────────────────────────────────────────────────

def build_summary(months_n=12):
    """Everything on the dashboard, as one payload (cached by the view)."""
    from apps.chapters.models import Chapter, ChapterUnlock
    from apps.coins.models import Purchase, ReadingHistory, ReadingSession
    from apps.editorial.models import AuthorEditorLink
    from apps.stories.models import Bookmark, Story
    from apps.tips.models import Tip

    now = timezone.now()
    d30, d60 = now - timedelta(days=30), now - timedelta(days=60)
    months = _month_starts(months_n)
    start, labels = months[0], [m.strftime('%b %Y') for m in months]
    store_fee = float(getattr(settings, 'STORE_FEE_RATE', 0.15))

    # ── Monthly series ──
    signups = _by_month(User.objects.filter(date_joined__gte=start).annotate(m=TruncMonth('date_joined'))
                        .values('m').annotate(n=Count('id')))
    mau_m = _by_month(PageVisit.objects.filter(created_at__gte=start, user__isnull=False)
                      .annotate(m=TruncMonth('created_at')).values('m').annotate(n=Count('user', distinct=True)))
    visitors_m = _by_month(PageVisit.objects.filter(created_at__gte=start).annotate(m=TruncMonth('created_at'))
                           .values('m').annotate(n=Count('ip_address', distinct=True)))
    paid = Purchase.objects.filter(status=Purchase.STATUS_COMPLETED, completed_at__gte=start)
    money = money_by_month(start)
    gifts = Tip.objects.filter(status=Tip.STATUS_COMPLETED, amount_usd__isnull=False, created_at__gte=start)
    payers_m = defaultdict(set)
    for m, uid in paid.annotate(m=TruncMonth('completed_at')).values_list('m', 'user_id'):
        payers_m[m.date()].add(uid)
    for m, uid in gifts.annotate(m=TruncMonth('created_at')).values_list('m', 'sender_id'):
        payers_m[m.date()].add(uid)
    reads_m = _by_month(PageVisit.objects.filter(created_at__gte=start, path__regex=CHAPTER_OPEN)
                        .annotate(m=TruncMonth('created_at')).values('m').annotate(n=Count('id')))
    books_m = _by_month(Story.objects.filter(created_at__gte=start).annotate(m=TruncMonth('created_at'))
                        .values('m').annotate(n=Count('id')))
    published = Chapter.objects.filter(is_published=True, created_at__gte=start)
    chapters_m = _by_month(published.annotate(m=TruncMonth('created_at')).values('m').annotate(n=Count('id')))
    authors_m = _by_month(published.annotate(m=TruncMonth('created_at')).values('m')
                          .annotate(n=Count('story__author', distinct=True)))

    rows = []
    for m in months:
        k = m.date()
        mo = money[k]
        new = signups.get(k, 0)
        spend = mo['marketing']
        mau = mau_m.get(k, 0)
        rows.append({
            'month': m.strftime('%Y-%m'), 'label': m.strftime('%b %Y'),
            'signups': new, 'active_users': mau, 'visitors': visitors_m.get(k, 0),
            'revenue_coins': mo['coins'], 'revenue_vip': mo['vip'], 'revenue_gifts': mo['gifts'],
            'revenue_gross': mo['gross'], 'store_fees': mo['store_fees'], 'author_earnings': mo['author_earnings'],
            'revenue_net': mo['net'], 'company_expenses': mo['expenses'], 'profit': mo['profit'],
            'paying_users': len(payers_m.get(k, ())), 'chapter_reads': reads_m.get(k, 0),
            'reads_per_active_user': round(reads_m.get(k, 0) / mau, 1) if mau else 0,
            'new_books': books_m.get(k, 0), 'chapters_published': chapters_m.get(k, 0),
            'active_authors': authors_m.get(k, 0), 'marketing_spend': _f(spend),
            'cac': _f(spend / new) if spend and new else None,
        })

    # ── Headline numbers: last 30 days vs the 30 before ──
    mau, mau_prev = _active(d30), _active(d60, d30)
    dau = _active(now - timedelta(days=1))
    rev, rev_prev = _gross(d30, now), _gross(d60, d30)
    payers, payers_prev = _payers(d30, now), _payers(d60, d30)
    new_users, new_prev = (User.objects.filter(date_joined__gte=d30).count(),
                           User.objects.filter(date_joined__gte=d60, date_joined__lt=d30).count())
    active_authors = (Chapter.objects.filter(is_published=True, created_at__gte=d30)
                      .values('story__author').distinct().count())
    live_books = Story.objects.filter(status__in=['published', 'ongoing', 'completed'])
    headline = {
        'mau': mau, 'mau_change': _change(mau, mau_prev),
        'dau': dau, 'stickiness': _pct(dau, mau),
        'revenue_30d': _f(rev), 'revenue_change': _change(rev, rev_prev),
        'paying_users': payers, 'paying_change': _change(payers, payers_prev),
        'conversion': _pct(payers, mau),
        'arppu': _f(rev / payers) if payers else 0, 'arpu': _f(rev / mau) if mau else 0,
        'new_users': new_users, 'new_users_change': _change(new_users, new_prev),
        'users_total': User.objects.filter(role__in=['reader', 'author']).count(),
        'books': live_books.count(), 'active_authors': active_authors,
    }

    # ── Growth: where visitors come from, platforms, countries (last 30 days) ──
    recent = PageVisit.objects.filter(created_at__gte=d30)
    sources = Counter()
    for ref, n in (recent.exclude(path__startswith='/api/').values_list('referrer')
                   .annotate(n=Count('ip_address', distinct=True))):
        s = _source(ref)
        if s:
            sources[s] += n
    platforms = Counter()
    for r in recent.values('os', 'device_type').annotate(n=Count('ip_address', distinct=True)):
        platforms[_platform(r['os'], r['device_type'])] += r['n']
    countries = list(recent.exclude(country='').values('country')
                     .annotate(visitors=Count('ip_address', distinct=True), users=Count('user', distinct=True))
                     .order_by('-visitors')[:10])
    growth = {
        'sources': [{'name': k, 'value': v} for k, v in sources.most_common()],
        'platforms': [{'name': k, 'value': v} for k, v in platforms.most_common() if k != 'Unknown'],
        'countries': countries,
        'authors_recruited_by_editors_30d': AuthorEditorLink.objects.filter(assigned_at__gte=d30).count(),
    }

    # ── Retention ──
    cohorts = []
    for i, c in enumerate(months[-6:]):
        c_end = _next_month(c)
        ids = list(User.objects.filter(date_joined__gte=c, date_joined__lt=c_end).values_list('id', flat=True))
        row = {'cohort': c.strftime('%b %Y'), 'size': len(ids), 'months': []}
        m = c
        while m <= months[-1] and len(row['months']) < 6:
            n = (PageVisit.objects.filter(user_id__in=ids, created_at__gte=m, created_at__lt=_next_month(m))
                 .values('user').distinct().count()) if ids else 0
            row['months'].append(_pct(n, len(ids)))
            m = _next_month(m)
        cohorts.append(row)

    window = User.objects.filter(date_joined__gte=now - timedelta(days=120), date_joined__lt=now - timedelta(days=31))

    def came_back(after, until):
        return Exists(PageVisit.objects.filter(user=OuterRef('pk'),
                                               created_at__gte=OuterRef('date_joined') + after,
                                               created_at__lt=OuterRef('date_joined') + until))
    # Of people who joined 1–4 months ago: came back the day after, a week after, a month after
    ret = {'n': window.count()}
    for key, day in (('d1', 1), ('d7', 7), ('d30', 30)):
        ret[key] = window.filter(came_back(timedelta(days=day), timedelta(days=day + 1))).count() if ret['n'] else 0
    returning = (PageVisit.objects.filter(created_at__gte=d30, user__isnull=False,
                                          user_id__in=PageVisit.objects.filter(created_at__gte=d60, created_at__lt=d30,
                                                                               user__isnull=False).values('user_id'))
                 .values('user').distinct().count())
    retention = {
        'cohorts': cohorts,
        'day1': _pct(ret['d1'], ret['n']), 'day7': _pct(ret['d7'], ret['n']), 'day30': _pct(ret['d30'], ret['n']),
        'day_n_sample': ret['n'],
        'month_over_month': _pct(returning, mau_prev),
    }

    # ── Engagement (last 30 days) ──
    reads_30 = recent.filter(path__regex=CHAPTER_OPEN)
    hooked = (reads_30.filter(user__isnull=False).values('user').annotate(n=Count('id')).filter(n__gte=3).count())
    minutes = ReadingSession.objects.filter(date__gte=d30.date()).aggregate(m=Sum('minutes'),
                                                                             u=Count('user', distinct=True))
    engagement = {
        'chapter_reads_30d': reads_30.count(),
        'reads_per_active_user': round(reads_30.filter(user__isnull=False).count() / mau, 1) if mau else 0,
        'hooked_readers': hooked, 'hooked_share': _pct(hooked, mau),
        'minutes_per_reader': round((minutes['m'] or 0) / minutes['u'], 1) if minutes['u'] else 0,
        'library_adds_30d': Bookmark.objects.filter(created_at__gte=d30).count(),
        'unlocks_30d': ChapterUnlock.objects.filter(created_at__gte=d30).count(),
    }

    # ── Money ──
    readers = User.objects.filter(role__in=['reader', 'author'])
    purchasers = Purchase.objects.filter(status=Purchase.STATUS_COMPLETED)
    buyers = purchasers.values('user').distinct().count()
    repeat = purchasers.values('user').annotate(n=Count('id')).filter(n__gte=2).count()
    funnel = [
        {'step': 'Signed up', 'value': readers.count()},
        {'step': 'Read a chapter', 'value': ReadingHistory.objects.values('user').distinct().count()},
        {'step': 'Unlocked a chapter', 'value': ChapterUnlock.objects.values('user').distinct().count()},
        {'step': 'First purchase', 'value': buyers},
        {'step': 'Bought again', 'value': repeat},
    ]
    ltv = []
    for c in months[-12:]:
        c_end = _next_month(c)
        ids = User.objects.filter(date_joined__gte=c, date_joined__lt=c_end).values('id')
        size = User.objects.filter(date_joined__gte=c, date_joined__lt=c_end).count()
        spent = (float(purchasers.filter(user_id__in=ids).aggregate(s=Sum('amount_paid_usd'))['s'] or 0)
                 + float(Tip.objects.filter(status=Tip.STATUS_COMPLETED, sender_id__in=ids, amount_usd__isnull=False)
                         .aggregate(s=Sum('amount_usd'))['s'] or 0))
        ltv.append({'cohort': c.strftime('%b %Y'), 'size': size, 'revenue': _f(spent),
                    'ltv': _f(spent / size) if size else 0, 'age_months': len(months) - months.index(c) - 1})
    mature = [x for x in ltv if x['age_months'] >= 3 and x['size']]
    realised_ltv = _f(sum(x['revenue'] for x in mature) / sum(x['size'] for x in mature)) if mature else None
    period = rows
    tot = lambda k: _f(sum(r[k] for r in period))
    vip_active = User.objects.filter(is_vip=True).filter(Q(vip_expires__isnull=True) | Q(vip_expires__gt=now)).count()
    money = {
        'funnel': funnel,
        'repeat_purchase_rate': _pct(repeat, buyers),
        'ltv_cohorts': ltv, 'realised_ltv': realised_ltv,
        'vip_active': vip_active,
        'vip_revenue_30d': _f(purchasers.filter(purchase_type=Purchase.TYPE_SUBSCRIPTION, completed_at__gte=d30)
                              .aggregate(s=Sum('amount_paid_usd'))['s']),
        'period_totals': {k: tot(k) for k in ('revenue_coins', 'revenue_vip', 'revenue_gifts', 'revenue_gross',
                                              'store_fees', 'author_earnings', 'revenue_net',
                                              'company_expenses', 'marketing_spend', 'profit')},
        'store_fee_rate': store_fee,
    }

    # ── Content ──
    opens = _chapter_opens_by_slug(recent)
    total_opens = sum(opens.values())
    top10 = sum(n for _, n in opens.most_common(10))
    genre_of = dict(Story.objects.filter(slug__in=list(opens)).values_list('slug', 'genre__name'))
    genre_reads = Counter()
    for slug, n in opens.items():
        genre_reads[genre_of.get(slug) or 'Other'] += n
    content = {
        'books_live': live_books.count(),
        'books_completed': Story.objects.filter(status='completed').count(),
        'chapters_live': Chapter.objects.filter(is_published=True).count(),
        'authors_with_books': live_books.values('author').distinct().count(),
        'contracted_authors': Story.objects.filter(contract_status='signed').values('author').distinct().count(),
        'top10_share': _pct(top10, total_opens),
        'genre_reads': [{'name': k, 'value': v} for k, v in genre_reads.most_common(10)],
        'genre_books': [{'name': r['genre__name'] or 'Other', 'value': r['n']} for r in
                        live_books.values('genre__name').annotate(n=Count('id')).order_by('-n')[:10]],
    }

    # ── Efficiency ──
    spend_total = tot('marketing_spend')
    new_total = sum(r['signups'] for r in period)
    cac = _f(spend_total / new_total) if spend_total and new_total else None
    monthly_arpu = headline['arpu']
    by_channel = [{'name': dict(MarketingSpend.CHANNELS).get(r['channel'], r['channel']), 'value': _f(r['n'])}
                  for r in MarketingSpend.objects.filter(month__gte=start.date()).values('channel')
                  .annotate(n=Sum('amount_usd')).order_by('-n')]
    efficiency = {
        'has_spend': bool(spend_total), 'spend_total': spend_total, 'spend_by_channel': by_channel,
        'blended_cac': cac,
        'ltv_to_cac': round(realised_ltv / cac, 2) if cac and realised_ltv else None,
        'payback_months': round(cac / monthly_arpu, 1) if cac and monthly_arpu else None,
    }

    updates = [{'date': u.date.isoformat(), 'kind': u.get_kind_display(), 'kind_key': u.kind, 'title': u.title,
                'body': u.body} for u in InvestorUpdate.objects.filter(is_published=True)[:30]]

    return {
        'generated_at': now.isoformat(), 'months': months_n, 'labels': labels,
        'headline': headline, 'monthly': rows, 'growth': growth, 'retention': retention,
        'engagement': engagement, 'money': money, 'content': content, 'efficiency': efficiency,
        'updates': updates,
    }


def _months(request):
    try:
        n = int(request.query_params.get('months', 12))
    except (TypeError, ValueError):
        n = 12
    return n if n in (3, 6, 12, 24) else 12


@api_view(['GET'])
@permission_classes([IsInvestor])
def summary(request):
    """GET /api/investor/summary/?months=12 — the whole dashboard (cached 10 min)."""
    n = _months(request)
    key = f'investor-summary:{n}'
    data = None if request.query_params.get('refresh') else cache.get(key)
    if data is None:
        data = build_summary(n)
        cache.set(key, data, CACHE_SECONDS)
    return Response(data)


@api_view(['GET'])
@permission_classes([IsInvestor])
def export_csv(request):
    """GET /api/investor/export.csv?months=12 — the monthly numbers as a spreadsheet."""
    n = _months(request)
    data = cache.get(f'investor-summary:{n}') or build_summary(n)
    cols = ['month', 'signups', 'active_users', 'visitors', 'paying_users', 'revenue_coins', 'revenue_vip',
            'revenue_gifts', 'revenue_gross', 'store_fees', 'author_earnings', 'revenue_net', 'company_expenses',
            'profit', 'chapter_reads',
            'reads_per_active_user', 'new_books', 'chapters_published', 'active_authors', 'marketing_spend', 'cac']
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = f'attachment; filename="huxnovel-investor-{timezone.localdate()}.csv"'
    w = csv.writer(resp)
    w.writerow([c.replace('_', ' ').title() for c in cols])
    for r in data['monthly']:
        w.writerow(['' if r.get(c) is None else r.get(c) for c in cols])
    return resp


# ── Investor returns (/api/investor/returns/, /stakes/…) ──────────────────────

class IsAdminUser(BasePermission):
    message = 'Only admins manage investor stakes.'

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_superuser or u.role == 'admin'))


def _is_admin(u):
    return bool(u.is_superuser or u.role == 'admin')


def stake_returns(stake, money=None):
    """An investor's gain, month by month, from their stake's start to its end
    (or this month). Gain = profit × percentage; a loss month counts as a
    negative gain, or as zero, depending on the stake's setting."""
    first = stake.start_date.replace(day=1)
    last = timezone.localdate().replace(day=1)
    if stake.end_date and stake.end_date.replace(day=1) < last:
        last = stake.end_date.replace(day=1)
    money = money if money is not None else money_by_month(first)
    pct = float(stake.percentage) / 100
    rows, total = [], 0.0
    for month in sorted(k for k in money if first <= k <= last):
        mo = money[month]
        gain = mo['profit'] * pct
        if gain < 0 and stake.loss_handling == stake.LOSS_ZERO:
            gain = 0.0
        total += gain
        row = {'month': month.strftime('%Y-%m'), 'label': month.strftime('%b %Y'), 'profit': mo['profit'],
               'gain': _f(gain), 'in_progress': month == timezone.localdate().replace(day=1)}
        if stake.show_breakdown:
            row.update({k: mo[k] for k in ('gross', 'store_fees', 'author_earnings', 'net', 'marketing', 'expenses',
                                           'expenses_by_category')})
        rows.append(row)
    paid = float(stake.payouts.aggregate(s=Sum('amount_usd'))['s'] or 0)
    payouts = [{'date': p.date.isoformat(), 'amount': _f(p.amount_usd), 'reference': p.reference}
               for p in stake.payouts.all()[:50]]
    return {
        'stake_id': stake.pk, 'percentage': float(stake.percentage),
        'start_date': stake.start_date.isoformat(), 'end_date': stake.end_date.isoformat() if stake.end_date else None,
        'loss_handling': stake.loss_handling, 'show_breakdown': stake.show_breakdown,
        'months': rows, 'total_gain': _f(total), 'paid': _f(paid), 'owed': _f(total - paid),
        'this_month': rows[-1]['gain'] if rows and rows[-1]['in_progress'] else 0,
        'payouts': payouts,
    }


def _stake_admin_row(stake, ret):
    u = stake.investor
    return {'id': stake.pk, 'investor': {'id': u.pk, 'username': u.username, 'email': u.email,
                                         'name': u.get_full_name()},
            'percentage': float(stake.percentage), 'start_date': stake.start_date.isoformat(),
            'end_date': stake.end_date.isoformat() if stake.end_date else None,
            'loss_handling': stake.loss_handling, 'show_breakdown': stake.show_breakdown, 'notes': stake.notes,
            'active': not stake.end_date or stake.end_date >= timezone.localdate(),
            'total_gain': ret['total_gain'], 'paid': ret['paid'], 'owed': ret['owed']}


@api_view(['GET'])
@permission_classes([IsInvestor])
def returns(request):
    """GET /api/investor/returns/ — an investor's own returns.
    Admins get every stake (for the management panel), or ?stake=<id> to see
    exactly what that investor sees."""
    from .models import InvestorStake
    u = request.user
    if _is_admin(u):
        stakes = list(InvestorStake.objects.select_related('investor').prefetch_related('payouts'))
        if request.query_params.get('stake'):
            s = next((x for x in stakes if str(x.pk) == request.query_params['stake']), None)
            if not s:
                return Response({'detail': 'Stake not found.'}, status=404)
            return Response({'mode': 'preview', 'stakes': [stake_returns(s)]})
        first = min((s.start_date.replace(day=1) for s in stakes), default=timezone.localdate().replace(day=1))
        money = money_by_month(first)
        rows = [_stake_admin_row(s, stake_returns(s, money)) for s in stakes]
        active_pct = sum(r['percentage'] for r in rows if r['active'])
        return Response({'mode': 'admin', 'stakes': rows, 'active_percentage': round(active_pct, 2),
                         'over_allocated': active_pct > 100,
                         'investors': [{'id': i.pk, 'username': i.username, 'email': i.email}
                                       for i in User.objects.filter(role='investor').order_by('username')]})
    stakes = InvestorStake.objects.filter(investor=u).prefetch_related('payouts')
    return Response({'mode': 'investor', 'stakes': [stake_returns(s) for s in stakes]})


def _apply_stake(stake, data):
    from django.utils.dateparse import parse_date
    from .models import InvestorStake
    if 'investor_id' in data:
        inv = User.objects.filter(pk=data.get('investor_id'), role='investor').first()
        if not inv:
            return 'Choose an investor account (a user with the Investor role).'
        stake.investor = inv
    if 'percentage' in data:
        try:
            pct = float(data['percentage'])
        except (TypeError, ValueError):
            return 'Enter the percentage as a number, e.g. 5.'
        if not 0 < pct <= 100:
            return 'The percentage must be between 0 and 100.'
        stake.percentage = round(pct, 2)
    for f in ('start_date', 'end_date'):
        if f in data:
            v = data.get(f)
            d = parse_date(v) if v else None
            if v and not d:
                return 'Use a valid date.'
            if f == 'start_date' and not d:
                return 'Choose the start date.'
            setattr(stake, f, d)
    if 'loss_handling' in data:
        if data['loss_handling'] not in (InvestorStake.LOSS_NEGATIVE, InvestorStake.LOSS_ZERO):
            return 'Unknown loss setting.'
        stake.loss_handling = data['loss_handling']
    if 'show_breakdown' in data:
        stake.show_breakdown = str(data['show_breakdown']).lower() in ('1', 'true', 'yes', 'on')
    if 'notes' in data:
        stake.notes = str(data.get('notes') or '')[:200]
    if stake.end_date and stake.start_date and stake.end_date < stake.start_date:
        return 'The end date must be after the start date.'
    return None


@api_view(['POST'])
@permission_classes([IsAdminUser])
def stakes(request):
    """POST /api/investor/stakes/ {investor_id, percentage, start_date, end_date?, loss_handling?, show_breakdown?}"""
    from .models import InvestorStake
    s = InvestorStake()
    for need in ('investor_id', 'percentage', 'start_date'):
        if not request.data.get(need):
            return Response({'detail': 'Choose the investor, percentage and start date.'}, status=400)
    err = _apply_stake(s, request.data)
    if err:
        return Response({'detail': err}, status=400)
    s.save()
    return Response({'detail': 'Stake added.', 'id': s.pk}, status=201)


@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAdminUser])
def stake_detail(request, pk):
    """PATCH/DELETE /api/investor/stakes/<id>/"""
    from django.shortcuts import get_object_or_404
    from .models import InvestorStake
    s = get_object_or_404(InvestorStake, pk=pk)
    if request.method == 'DELETE':
        s.delete()
        return Response({'detail': 'Stake removed.'})
    err = _apply_stake(s, request.data)
    if err:
        return Response({'detail': err}, status=400)
    s.save()
    return Response({'detail': 'Saved.'})


@api_view(['POST'])
@permission_classes([IsAdminUser])
def stake_payout(request, pk):
    """POST /api/investor/stakes/<id>/payouts/ {date, amount_usd, reference?}"""
    from django.shortcuts import get_object_or_404
    from django.utils.dateparse import parse_date
    from .models import InvestorPayout, InvestorStake
    s = get_object_or_404(InvestorStake, pk=pk)
    d = parse_date(str(request.data.get('date') or ''))
    try:
        amount = round(float(request.data.get('amount_usd')), 2)
    except (TypeError, ValueError):
        amount = 0
    if not d or amount <= 0:
        return Response({'detail': 'Enter the date and an amount above 0.'}, status=400)
    InvestorPayout.objects.create(stake=s, date=d, amount_usd=amount,
                                  reference=str(request.data.get('reference') or '')[:120])
    return Response({'detail': 'Payout recorded.'}, status=201)
