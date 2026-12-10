import logging
import os
import queue
import threading

logger = logging.getLogger(__name__)

_SKIP_PREFIXES = (
    '/admin/',
    '/master',          # the owner's dashboard — don't track yourself
    '/api/master/',
    '/api/cron/',       # scheduler pings
    '/api/schema/',
    '/api/docs/',
    '/static/',
    '/media/',
    '/favicon',
    '/robots.txt',
    '/sitemap',
)

_SKIP_EXTENSIONS = (
    '.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.svg',
    '.ico', '.woff', '.woff2', '.ttf', '.map', '.webp',
)

_geoip_reader = None
_geoip_lock   = threading.Lock()


def _get_geoip_reader():
    global _geoip_reader
    if _geoip_reader is not None:
        return _geoip_reader
    with _geoip_lock:
        if _geoip_reader is not None:
            return _geoip_reader
        try:
            from django.conf import settings
            import geoip2.database
            db_path = getattr(settings, 'GEOIP_PATH', None)
            if db_path:
                import os
                mmdb = os.path.join(db_path, 'GeoLite2-City.mmdb')
                if os.path.exists(mmdb):
                    _geoip_reader = geoip2.database.Reader(mmdb)
                    logger.info('GeoIP2 reader loaded from %s', mmdb)
                else:
                    logger.warning('GeoIP2 DB not found at %s — geo lookup disabled', mmdb)
        except Exception as e:
            logger.warning('GeoIP2 init failed: %s', e)
    return _geoip_reader


def _get_client_ip(request):
    try:
        from ipware import get_client_ip
        ip, _ = get_client_ip(request)
        return ip
    except Exception:
        for header in ('HTTP_X_FORWARDED_FOR', 'HTTP_X_REAL_IP', 'REMOTE_ADDR'):
            ip = request.META.get(header, '').split(',')[0].strip()
            if ip:
                return ip
    return None


def _parse_device(ua_string):
    try:
        import user_agents
        ua = user_agents.parse(ua_string or '')
        if ua.is_bot:
            return 'bot', ua.browser.family, ua.os.family
        if ua.is_mobile:
            return 'mobile', ua.browser.family, ua.os.family
        if ua.is_tablet:
            return 'tablet', ua.browser.family, ua.os.family
        return 'desktop', ua.browser.family, ua.os.family
    except Exception:
        return '', '', ''


def _geo_lookup(ip):
    reader = _get_geoip_reader()
    if not reader or not ip:
        return '', '', ''
    try:
        r = reader.city(ip)
        return (
            r.country.name or '',
            r.country.iso_code or '',
            r.city.name or '',
        )
    except Exception:
        return '', '', ''


# ── Saving visits ─────────────────────────────────────────────────────────────
# One background worker per server process saves visits in small batches,
# using ONE database connection that it closes after each batch. (It used to
# start a thread per request, each leaving its own connection open — enough
# to fill the database's connection slots under load.)
_QUEUE_MAX = 10_000          # visits waiting; beyond this new ones are dropped
_BATCH = 200
_queue = queue.Queue(maxsize=_QUEUE_MAX)
_worker = {'thread': None, 'pid': None}
_worker_lock = threading.Lock()


def _save_batch(rows, close=True):
    from django.db import connections
    from apps.analytics.models import PageVisit
    try:
        PageVisit.objects.bulk_create([PageVisit(**r) for r in rows], batch_size=_BATCH)
        # Keep users' "last seen" up to date (one UPDATE per batch)
        uids = {r['user_id'] for r in rows if r.get('user_id')}
        if uids:
            from django.contrib.auth import get_user_model
            from django.utils import timezone
            get_user_model().objects.filter(pk__in=uids).update(last_seen=timezone.now())
    except Exception as e:
        logger.warning('Analytics: %d visit(s) not saved: %s', len(rows), e)
    finally:
        if close:
            connections.close_all()      # the worker never holds a connection while idle


def _drain():
    while True:
        rows = [_queue.get()]            # wait for the next visit
        while len(rows) < _BATCH:
            try:
                rows.append(_queue.get_nowait())
            except queue.Empty:
                break
        _save_batch(rows)


def _ensure_worker():
    """Start the worker in this process (gunicorn forks workers, so each one
    needs its own)."""
    t = _worker['thread']
    if t is not None and t.is_alive() and _worker['pid'] == os.getpid():
        return
    with _worker_lock:
        t = _worker['thread']
        if t is not None and t.is_alive() and _worker['pid'] == os.getpid():
            return
        t = threading.Thread(target=_drain, daemon=True, name='analytics-visits')
        t.start()
        _worker.update(thread=t, pid=os.getpid())


def _record(ip, path, referrer, device_type, browser, os_name,
            country, country_code, city, user_id):
    row = dict(ip_address=ip, path=path[:500], referrer=(referrer or '')[:500], device_type=device_type,
               browser=(browser or '')[:80], os=(os_name or '')[:80], country=country,
               country_code=country_code, city=city, user_id=user_id)
    from django.conf import settings
    if getattr(settings, 'ANALYTICS_RECORD_INLINE', False):    # tests: save straight away
        _save_batch([row], close=False)
        return
    _ensure_worker()
    try:
        _queue.put_nowait(row)
    except queue.Full:
        logger.warning('Analytics: visit queue full, dropping a visit')


class AnalyticsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        try:
            path = request.path
            if any(path.startswith(p) for p in _SKIP_PREFIXES):
                return response
            if any(path.endswith(ext) for ext in _SKIP_EXTENSIONS):
                return response
            if response.status_code in (301, 302, 304):
                return response

            ip          = _get_client_ip(request)
            ua_string   = request.META.get('HTTP_USER_AGENT', '')
            referrer    = request.META.get('HTTP_REFERER', '')
            user_id     = request.user.id if hasattr(request, 'user') and request.user.is_authenticated else None

            device_type, browser, os_name = _parse_device(ua_string)
            if device_type == 'bot':
                return response

            country, country_code, city = _geo_lookup(ip)

            _record(ip, path, referrer, device_type, browser, os_name,
                    country, country_code, city, user_id)

        except Exception as e:
            logger.debug('AnalyticsMiddleware error: %s', e)

        return response
