"""Django email backend that sends through the HuxNovel mail relay on Truehost
(deploy/truehost_mail_relay/passenger_wsgi.py).

Render's free plan can block outgoing SMTP; the relay accepts emails over
HTTPS and sends them from noreply@novelux.app. Switched on by setting
MAIL_RELAY_URL and MAIL_RELAY_SECRET (see docs/truehost_mail_relay.md).
"""
import base64
import logging
from email.utils import parseaddr

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class RelayEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        url = (getattr(settings, 'MAIL_RELAY_URL', '') or '').rstrip('/') + '/send'
        secret = getattr(settings, 'MAIL_RELAY_SECRET', '') or ''
        sent = 0
        for message in email_messages or []:
            recipients = message.recipients()        # to + cc + bcc
            if not recipients:
                continue
            name = parseaddr(message.from_email or settings.DEFAULT_FROM_EMAIL)[0] or 'HuxNovel'
            html = next((content for content, mimetype in getattr(message, 'alternatives', [])
                         if mimetype == 'text/html'), '')
            if message.content_subtype == 'html':
                html, text = message.body, ''
            else:
                text = message.body
            payload = {
                'to': recipients, 'subject': message.subject, 'text': text, 'html': html,
                'from_name': name, 'reply_to': list(message.reply_to or []),
                'attachments': [self._attachment(a) for a in message.attachments if self._attachment(a)],
            }
            try:
                r = requests.post(url, json=payload, timeout=30,
                                  # both: some hosts strip Authorization before the app sees it
                                  headers={'Authorization': f'Bearer {secret}', 'X-Relay-Secret': secret})
                if r.status_code != 200:
                    raise RuntimeError(f'relay said {r.status_code}: {r.text[:200]}')
                sent += 1
            except Exception as e:
                logger.error('Email "%s" to %d recipient(s) not sent: %s', message.subject, len(recipients), e)
                if not self.fail_silently:
                    raise
        return sent

    @staticmethod
    def _attachment(a):
        """Django keeps attachments as (filename, content, mimetype) tuples or MIME parts."""
        if isinstance(a, tuple) and len(a) == 3:
            filename, content, mimetype = a
            if isinstance(content, str):
                content = content.encode()
            return {'filename': filename or 'attachment', 'mimetype': mimetype or 'application/octet-stream',
                    'content': base64.b64encode(content).decode()}
        try:
            return {'filename': a.get_filename() or 'attachment', 'mimetype': a.get_content_type(),
                    'content': base64.b64encode(a.get_payload(decode=True) or b'').decode()}
        except Exception:
            return None
