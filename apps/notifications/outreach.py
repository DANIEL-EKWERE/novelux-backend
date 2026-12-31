"""Staff outreach email — /api/notifications/outreach/…

SEs, CEs, the Promotion team and admins email one person or many from their
dashboards (static/novelux/js/outreach.js). Recipients can be typed email
addresses (anyone, even without an account), picked users, or a group
(my authors, all authors, contracted authors, all users).

Every recipient gets their own copy ({name} is filled in), replies go to the
sender's own address, and nobody sees the other recipients. The first batch is
sent at once in the background; the rest go out in batches from the
scheduled-jobs runner (send_pending), so big sends stay under mail limits.
"""
import html
import logging
import re
import threading

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.models import Count, Q
from django.utils import timezone
from email.utils import formataddr, parseaddr
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from .models import OutreachMessage, OutreachRecipient

User = get_user_model()
logger = logging.getLogger(__name__)

STAFF_ROLES = ('se', 'ce', 'promo', 'admin')
BATCH = 40                 # emails sent straight away, and per scheduled run
MAX_TYPED = 200            # addresses typed into the "To" box
MAX_RECIPIENTS = 20000

AUDIENCES = {
    'emails':             'Email addresses',
    'users':              'Selected people',
    'my_authors':         'My authors',
    'all_authors':        'All authors',
    'contracted_authors': 'Contracted authors',
    'all_users':          'All users (readers and authors)',
}


class IsOutreachStaff(BasePermission):
    message = 'Only editors, the Promotion team and admins can send emails.'

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.is_superuser or getattr(u, 'role', '') in STAFF_ROLES))


def _display(u):
    profile = getattr(u, 'author_profile', None)
    pen = (getattr(profile, 'pen_name', '') or '').strip() if profile else ''
    return pen or u.get_full_name() or u.username


ROLE_TITLES = {'se': 'Senior Editor', 'ce': 'Chief Editor', 'promo': 'Promotion team', 'admin': 'HuxNovel team'}


def _audience_users(user, audience, user_ids=None):
    active = User.objects.filter(is_active=True, is_banned=False).exclude(email='')
    if audience == 'users':
        return active.filter(pk__in=[i for i in user_ids or [] if str(i).isdigit()])
    if audience == 'my_authors':
        from apps.editorial.models import AuthorEditorLink
        return active.filter(pk__in=AuthorEditorLink.objects.filter(assigned_se=user).values('author_id'))
    if audience == 'all_authors':
        return active.filter(role='author')
    if audience == 'contracted_authors':
        from apps.stories.models import Story
        return active.filter(pk__in=Story.objects.filter(contract_status='signed').values('author_id'))
    if audience == 'all_users':
        return active.filter(role__in=['reader', 'author'])
    return User.objects.none()


def _parse_emails(raw):
    found, bad = [], []
    for part in re.split(r'[\s,;]+', raw or ''):
        part = part.strip().strip('<>')
        if not part:
            continue
        try:
            validate_email(part)
            found.append(part.lower())
        except ValidationError:
            bad.append(part)
    return list(dict.fromkeys(found)), bad


def resolve_recipients(user, data):
    """[(email, name, user_or_None)], error message or None."""
    audience = data.get('audience') or 'emails'
    if audience not in AUDIENCES:
        return [], 'Choose who to send to.'
    out = {}
    if audience == 'emails':
        emails, bad = _parse_emails(data.get('emails'))
        if bad:
            return [], f'These don\'t look like email addresses: {", ".join(bad[:5])}'
        if len(emails) > MAX_TYPED:
            return [], f'Up to {MAX_TYPED} typed addresses at a time — use a group for more.'
        known = {u.email.lower(): u for u in User.objects.filter(email__in=emails)}
        for e in emails:
            u = known.get(e)
            out[e] = (e, _display(u) if u else '', u)
    else:
        for u in _audience_users(user, audience, data.get('user_ids')).select_related('author_profile')[:MAX_RECIPIENTS + 1]:
            out.setdefault(u.email.lower(), (u.email, _display(u), u))
    if not out:
        return [], 'Nobody to send to — add at least one recipient.'
    if len(out) > MAX_RECIPIENTS:
        return [], f'That is more than {MAX_RECIPIENTS:,} people.'
    return list(out.values()), None


def fill(text, name='', extra=None):
    """Replace {name}, {book}, {chapters}, {days}, {last_update} (unknown ones stay as typed)."""
    values = {'name': name or 'there', **{k: str(v) for k, v in (extra or {}).items()}}
    for key, value in values.items():
        text = text.replace('{' + key + '}', value)
    return text


def _render(message, name, extra=None):
    """(plain text, HTML) for one recipient."""
    sender = message.sender
    who = f'{_display(sender)}, {ROLE_TITLES.get(sender.role, "HuxNovel team")}' if sender else 'The HuxNovel team'
    text = fill(message.body, name, extra)
    footer = f'— {who} at HuxNovel\nReply to this email to answer {(_display(sender) if sender else "us")} directly.'
    plain = f'{text}\n\n{footer}'
    body_html = html.escape(text).replace('\n', '<br>')
    page = f'''<div style="background:#f6f3ef;padding:24px 12px;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;">
  <div style="max-width:560px;margin:0 auto;background:#fff;border-radius:14px;overflow:hidden;border:1px solid #eee3d9;">
    <div style="background:#c15f3c;color:#fff;padding:14px 22px;font-weight:700;font-size:16px;">HuxNovel</div>
    <div style="padding:22px;color:#221c17;font-size:15px;line-height:1.6;">{body_html}</div>
    <div style="padding:14px 22px;border-top:1px solid #f0e8e0;color:#8a7d72;font-size:12px;line-height:1.5;">
      {html.escape(who)} at HuxNovel · Reply to this email to answer directly.<br>
      You're receiving this because of your connection with HuxNovel (novelux.app).</div>
  </div></div>'''
    return plain, page


def _send_one(message, r):
    plain, page = _render(message, r.name, r.extra)
    sender = message.sender
    from_addr = parseaddr(settings.DEFAULT_FROM_EMAIL)[1] or 'noreply@novelux.app'
    from_name = f'{_display(sender)} via HuxNovel' if sender else 'HuxNovel'
    mail = EmailMultiAlternatives(fill(message.subject, r.name, r.extra), plain, formataddr((from_name, from_addr)), [r.email],
                                  reply_to=[sender.email] if sender and sender.email else None)
    mail.attach_alternative(page, 'text/html')
    mail.send(fail_silently=False)


def send_batch(message_id=None, limit=None):
    """Send up to `limit` (default BATCH) waiting emails (one message, or any). Returns how many were tried."""
    limit = limit or BATCH
    qs = OutreachRecipient.objects.filter(status=OutreachRecipient.STATUS_PENDING).select_related('message__sender')
    if message_id:
        qs = qs.filter(message_id=message_id)
    tried = 0
    for r in qs.order_by('message_id', 'id')[:limit]:
        # Claim it first so two runs can't send the same email twice
        if not OutreachRecipient.objects.filter(pk=r.pk, status=OutreachRecipient.STATUS_PENDING).update(status='sending'):
            continue
        tried += 1
        try:
            _send_one(r.message, r)
            OutreachRecipient.objects.filter(pk=r.pk).update(status=OutreachRecipient.STATUS_SENT, sent_at=timezone.now())
        except Exception as e:
            if ' 429' in str(e) or 'hourly limit' in str(e).lower():
                # The mail relay's hourly limit: put it back and stop; the next run carries on
                OutreachRecipient.objects.filter(pk=r.pk).update(status=OutreachRecipient.STATUS_PENDING)
                logger.warning('Outreach paused: hourly email limit reached')
                break
            logger.error('Outreach email %s to %s failed: %s', r.message_id, r.email, e)
            OutreachRecipient.objects.filter(pk=r.pk).update(status=OutreachRecipient.STATUS_FAILED, error=str(e)[:300])
    # Messages with nothing left to send are done
    for m in OutreachMessage.objects.filter(status=OutreachMessage.STATUS_SENDING):
        if not m.recipients.filter(status__in=[OutreachRecipient.STATUS_PENDING, 'sending']).exists():
            OutreachMessage.objects.filter(pk=m.pk).update(status=OutreachMessage.STATUS_DONE, finished_at=timezone.now())
    return tried


def send_pending():
    """Scheduled job: the next batch of waiting outreach emails."""
    n = send_batch(limit=getattr(settings, 'OUTREACH_BATCH', 100))
    return f'{n} outreach email(s) sent'


def _in_background(message_id):
    if settings.EMAIL_BACKEND.endswith('locmem.EmailBackend'):     # tests: inline
        send_batch(message_id)
        return

    def run():
        try:
            send_batch(message_id)
        finally:
            connection.close()
    threading.Thread(target=run, daemon=True).start()


def _summary(m, request):
    counts = dict(m.recipients.values_list('status').annotate(n=Count('id')))
    return {'id': m.id, 'subject': m.subject, 'audience': m.audience, 'audience_label': m.audience_label,
            'status': m.status, 'created_at': m.created_at.isoformat(),
            'sender': _display(m.sender) if m.sender else '—', 'mine': m.sender_id == request.user.pk,
            'total': sum(counts.values()), 'sent': counts.get('sent', 0), 'failed': counts.get('failed', 0),
            'waiting': counts.get('pending', 0) + counts.get('sending', 0)}


# ── API ───────────────────────────────────────────────────────────────────────

@api_view(['GET'])
@permission_classes([IsOutreachStaff])
def people(request):
    """GET …/outreach/people/?q=ada&role=author — find people to email."""
    q = (request.query_params.get('q') or '').strip()
    if len(q) < 2:
        return Response({'results': []})
    qs = (User.objects.filter(is_active=True).exclude(email='')
          .filter(Q(username__icontains=q) | Q(email__icontains=q) | Q(first_name__icontains=q)
                  | Q(last_name__icontains=q) | Q(author_profile__pen_name__icontains=q))
          .select_related('author_profile'))
    role = request.query_params.get('role')
    if role:
        qs = qs.filter(role=role)
    return Response({'results': [{'id': u.pk, 'name': _display(u), 'username': u.username, 'email': u.email,
                                  'role': u.get_role_display()} for u in qs.distinct()[:15]]})


@api_view(['POST'])
@permission_classes([IsOutreachStaff])
def preview(request):
    """POST …/outreach/preview/ — how many people a send would reach."""
    rows, err = resolve_recipients(request.user, request.data)
    if err:
        return Response({'count': 0, 'detail': err})
    return Response({'count': len(rows), 'sample': [n or e for e, n, _ in rows[:5]]})


@api_view(['GET', 'POST'])
@permission_classes([IsOutreachStaff])
def messages(request):
    """GET: sent emails (your own; CEs and admins see everyone's).
    POST {audience, emails?, user_ids?, subject, body}: send."""
    u = request.user
    if request.method == 'GET':
        qs = OutreachMessage.objects.select_related('sender')
        if not (u.is_superuser or u.role in ('ce', 'admin')):
            qs = qs.filter(sender=u)
        return Response({'results': [_summary(m, request) for m in qs[:50]],
                         'audiences': [{'key': k, 'label': v} for k, v in AUDIENCES.items()
                                       if k != 'my_authors' or u.role == 'se']})
    subject = str(request.data.get('subject') or '').strip()[:200]
    body = str(request.data.get('body') or '').strip()
    if not subject or not body:
        return Response({'detail': 'Write a subject and a message.'}, status=400)
    if len(body) > 20000:
        return Response({'detail': 'The message is too long.'}, status=400)
    rows, err = resolve_recipients(u, request.data)
    if err:
        return Response({'detail': err}, status=400)
    audience = request.data.get('audience') or 'emails'
    label = AUDIENCES[audience] if audience not in ('emails', 'users') or len(rows) > 1 else (rows[0][1] or rows[0][0])
    m = OutreachMessage.objects.create(sender=u, subject=subject, body=body, audience=audience, audience_label=label)
    OutreachRecipient.objects.bulk_create([OutreachRecipient(message=m, email=e, name=n[:150], user=usr)
                                           for e, n, usr in rows], batch_size=1000)
    _in_background(m.pk)
    later = max(0, len(rows) - BATCH)
    return Response({'detail': f'Sending to {len(rows):,} {"person" if len(rows) == 1 else "people"}'
                               + (f' — {later:,} will go out in batches over the next while.' if later else '.'),
                     'id': m.pk, 'count': len(rows)}, status=201)


@api_view(['GET'])
@permission_classes([IsOutreachStaff])
def message_detail(request, pk):
    """GET …/outreach/messages/<id>/ — the message and who it reached."""
    u = request.user
    m = OutreachMessage.objects.select_related('sender').filter(pk=pk).first()
    if not m or not (m.sender_id == u.pk or u.is_superuser or u.role in ('ce', 'admin')):
        return Response({'detail': 'Not found.'}, status=404)
    return Response({**_summary(m, request), 'body': m.body,
                     'recipients': [{'email': r.email, 'name': r.name, 'status': r.status, 'error': r.error}
                                    for r in m.recipients.order_by('status', 'id')[:500]]})
