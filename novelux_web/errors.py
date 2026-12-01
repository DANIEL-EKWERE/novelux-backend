"""Custom error pages (used when DEBUG is off).

Website visitors get a branded page; requests to /api/ get JSON, so the app
always receives a response it can read. Pages are rendered without the
request's context processors, so even the 500 page can't fail because of the
database or the signed-in user.
"""
import logging

from django.http import JsonResponse
from django.template import loader
from django.http import HttpResponse

logger = logging.getLogger(__name__)

PAGES = {
    400: ('Bad request', "Something about that request didn't look right. Please go back and try again."),
    403: ('Access denied', "You don't have permission to view this page. If you think that's a mistake, sign in "
                           "with the right account or contact support."),
    404: ('Page not found', "We couldn't find that page. It may have been moved or removed, or the link may be "
                            "mistyped."),
    405: ('Not allowed', "That action isn't allowed here."),
    429: ('Too many requests', "You're going a bit fast. Please wait a moment and try again."),
    500: ('Something went wrong', "We hit a problem on our side and couldn't load this page. It's been logged — "
                                  "please try again in a moment."),
    503: ('Back shortly', "HuxNovel is busy or being updated. Please try again in a moment."),
}
CSRF_MESSAGE = ("Your session expired or the form was open too long. Please go back, refresh the page and try "
                "again.")


def error_response(request, status, message=None):
    title, text = PAGES.get(status, PAGES[500])
    text = message or text
    if request is not None and request.path.startswith('/api/'):
        return JsonResponse({'detail': text, 'status': status}, status=status)
    try:
        html = loader.get_template('errors/error.html').render({'status': status, 'title': title, 'message': text})
    except Exception:       # never fail while reporting a failure
        logger.exception('Rendering the %s page failed', status)
        html = f'<!doctype html><title>{title}</title><h1>{title}</h1><p>{text}</p><p><a href="/">HuxNovel home</a></p>'
    return HttpResponse(html, status=status)


def bad_request(request, exception=None):
    return error_response(request, 400)


def permission_denied(request, exception=None):
    return error_response(request, 403)


def page_not_found(request, exception=None):
    return error_response(request, 404)


def server_error(request):
    return error_response(request, 500)


def csrf_failure(request, reason=''):
    return error_response(request, 403, CSRF_MESSAGE)
