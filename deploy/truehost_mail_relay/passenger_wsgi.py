"""HuxNovel mail relay — runs on Truehost (cPanel → Setup Python App).

Render can't always send email over SMTP, so the Django backend POSTs each
email here over HTTPS and this app sends it through the noreply@novelux.app
mailbox. Python standard library only — nothing to pip install.

Settings — as environment variables in Setup Python App, or in a private
relay.env file next to this one (KEY=value per line). Never in this file:
  RELAY_SECRET      a long random string; the backend must send it
  SMTP_PASSWORD     the mailbox password
  SMTP_USER         default noreply@novelux.app
  SMTP_HOST         default mail.novelux.app
  SMTP_PORT         default 465 (SSL)
  RELAY_MAX_PER_HOUR  default 300

Endpoints:
  GET  …/health   → {"ok": true}   (no secret needed; shows the app is up)
  POST …/send     → send one email
      Authorization: Bearer <RELAY_SECRET>   (or X-Relay-Secret: <RELAY_SECRET>)
      {"to": ["a@x.com"], "subject": "…", "text": "…", "html": "…",
       "from_name": "HuxNovel", "reply_to": ["…"],
       "attachments": [{"filename": "a.pdf", "mimetype": "application/pdf", "content": "<base64>"}]}
"""
import base64
import hmac
import json
import os
import re
import smtplib
import ssl
import sys
import time
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_env_file():
    """Settings can also live in relay.env next to this file (KEY=value per
    line) — for hosts where Setup Python App's variables don't reach the app.
    Real environment variables win over the file."""
    path = os.path.join(HERE, 'relay.env')
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    except OSError:
        pass


_load_env_file()

SMTP_HOST = os.environ.get('SMTP_HOST', 'mail.novelux.app')
SMTP_PORT = int(os.environ.get('SMTP_PORT', '465'))
SMTP_USER = os.environ.get('SMTP_USER', 'noreply@novelux.app')
MAX_PER_HOUR = int(os.environ.get('RELAY_MAX_PER_HOUR', '300'))
MAX_BODY = 5 * 1024 * 1024          # 5 MB per request, attachments included
MAX_RECIPIENTS = 50
EMAIL_RE = re.compile(r'^[^@\s<>,;"]+@[^@\s<>,;"]+\.[^@\s<>,;"]+$')
COUNTER = os.path.join(HERE, '.relay_sent_times')


def log(*parts):
    print('[mail-relay]', *parts, file=sys.stderr, flush=True)     # → cPanel's stderr.log


def respond(start_response, status, data):
    body = json.dumps(data).encode()
    start_response(status, [('Content-Type', 'application/json'), ('Content-Length', str(len(body))),
                            ('Cache-Control', 'no-store')])
    return [body]


def under_hourly_limit():
    """Counts sends over the last hour in a small file (shared hosting can run
    several copies of this app, so memory alone wouldn't be reliable)."""
    now = time.time()
    try:
        with open(COUNTER) as f:
            times = [float(t) for t in f.read().split() if now - float(t) < 3600]
    except (OSError, ValueError):
        times = []
    if len(times) >= MAX_PER_HOUR:
        return False
    times.append(now)
    try:
        with open(COUNTER, 'w') as f:
            f.write(' '.join(f'{t:.0f}' for t in times))
    except OSError:
        pass
    return True


def build_message(data):
    to = [a.strip() for a in data.get('to') or [] if isinstance(a, str) and a.strip()]
    if not to or len(to) > MAX_RECIPIENTS or not all(EMAIL_RE.match(a) for a in to):
        raise ValueError(f'"to" must be 1–{MAX_RECIPIENTS} valid addresses')
    subject = str(data.get('subject') or '').replace('\r', ' ').replace('\n', ' ')[:300]
    text, html = str(data.get('text') or ''), str(data.get('html') or '')
    if not subject or not (text or html):
        raise ValueError('a subject and a text or html body are required')

    msg = EmailMessage()
    # Always sent from the mailbox itself (only the display name can change)
    name = str(data.get('from_name') or 'HuxNovel').replace('\r', ' ').replace('\n', ' ')[:80]
    msg['From'] = formataddr((name, SMTP_USER))
    msg['To'] = ', '.join(to)
    msg['Subject'] = subject
    msg['Message-ID'] = make_msgid(domain=SMTP_USER.split('@')[1])
    reply_to = [a for a in data.get('reply_to') or [] if isinstance(a, str) and EMAIL_RE.match(a.strip())]
    if reply_to:
        msg['Reply-To'] = ', '.join(reply_to[:5])
    msg.set_content(text or 'This email needs an HTML-capable mail app.')
    if html:
        msg.add_alternative(html, subtype='html')
    for a in (data.get('attachments') or [])[:10]:
        maintype, _, subtype = str(a.get('mimetype') or 'application/octet-stream').partition('/')
        msg.add_attachment(base64.b64decode(a.get('content') or ''), maintype=maintype or 'application',
                           subtype=subtype or 'octet-stream', filename=str(a.get('filename') or 'attachment')[:120])
    return msg, to


def send(msg, to):
    password = os.environ.get('SMTP_PASSWORD', '')
    if not password:
        raise RuntimeError('SMTP_PASSWORD is not set')
    ctx = ssl.create_default_context()
    if SMTP_PORT == 465:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30, context=ctx) as s:
            s.login(SMTP_USER, password)
            s.send_message(msg, to_addrs=to)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as s:
            s.starttls(context=ctx)
            s.login(SMTP_USER, password)
            s.send_message(msg, to_addrs=to)


def application(environ, start_response):
    path = environ.get('PATH_INFO', '').rstrip('/')
    method = environ.get('REQUEST_METHOD', 'GET')

    if path.endswith('/health') or path == '':
        return respond(start_response, '200 OK', {'ok': True, 'service': 'huxnovel-mail-relay'})
    if not path.endswith('/send'):
        return respond(start_response, '404 Not Found', {'ok': False, 'error': 'not found'})
    if method != 'POST':
        return respond(start_response, '405 Method Not Allowed', {'ok': False, 'error': 'use POST'})

    secret = os.environ.get('RELAY_SECRET', '').strip()
    # X-Relay-Secret too: some cPanel/Apache setups strip the Authorization header
    given = (environ.get('HTTP_X_RELAY_SECRET') or
             environ.get('HTTP_AUTHORIZATION', '').removeprefix('Bearer ')).strip()
    if len(secret) < 24:
        log('rejected: RELAY_SECRET is not set on this app (or shorter than 24 characters)')
        return respond(start_response, '401 Unauthorized', {'ok': False, 'error': 'unauthorized',
                                                             'reason': 'relay secret not configured'})
    if not given:
        log('rejected: no secret received (header missing or stripped) from', environ.get('REMOTE_ADDR'))
        return respond(start_response, '401 Unauthorized', {'ok': False, 'error': 'unauthorized',
                                                             'reason': 'no secret received'})
    if not hmac.compare_digest(given.encode(), secret.encode()):
        log('rejected: wrong secret from', environ.get('REMOTE_ADDR'))
        return respond(start_response, '401 Unauthorized', {'ok': False, 'error': 'unauthorized',
                                                             'reason': 'secret does not match'})

    try:
        length = int(environ.get('CONTENT_LENGTH') or 0)
    except ValueError:
        length = 0
    if length <= 0 or length > MAX_BODY:
        return respond(start_response, '413 Payload Too Large', {'ok': False, 'error': 'empty or too large'})
    try:
        data = json.loads(environ['wsgi.input'].read(length))
        msg, to = build_message(data)
    except (ValueError, TypeError, AttributeError, KeyError) as e:
        return respond(start_response, '400 Bad Request', {'ok': False, 'error': str(e) or 'invalid request'})

    if not under_hourly_limit():
        log('rate limit reached')
        return respond(start_response, '429 Too Many Requests', {'ok': False, 'error': 'hourly limit reached'})
    try:
        send(msg, to)
    except smtplib.SMTPAuthenticationError:
        log('SMTP login failed — check SMTP_PASSWORD')
        return respond(start_response, '502 Bad Gateway', {'ok': False, 'error': 'mailbox login failed'})
    except Exception as e:      # noqa: BLE001 — report any delivery failure to the caller
        log('send failed:', type(e).__name__, e)
        return respond(start_response, '502 Bad Gateway', {'ok': False, 'error': f'send failed: {type(e).__name__}'})
    log('sent', msg['Message-ID'], 'to', len(to), 'recipient(s)')
    return respond(start_response, '200 OK', {'ok': True, 'message_id': msg['Message-ID']})
