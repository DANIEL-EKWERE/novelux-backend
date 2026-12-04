"""Send one test email through the Truehost mailbox, to check the login works.

Run it yourself (the password is typed at a hidden prompt, never stored):
    venv/bin/python scripts/test_smtp.py you@example.com
"""
import getpass
import smtplib
import ssl
import sys
from email.message import EmailMessage

HOST, PORT = 'mail.novelux.app', 465
USER = 'noreply@novelux.app'

to = sys.argv[1] if len(sys.argv) > 1 else input('Send the test email to: ').strip()
password = getpass.getpass(f'Password for {USER} (hidden): ')

msg = EmailMessage()
msg['From'] = f'HuxNovel <{USER}>'
msg['To'] = to
msg['Subject'] = 'HuxNovel SMTP test'
msg.set_content('If you can read this, sending through mail.novelux.app works.')

try:
    with smtplib.SMTP_SSL(HOST, PORT, timeout=30, context=ssl.create_default_context()) as s:
        s.login(USER, password)
        s.send_message(msg)
    print(f'✓ Sent. Check {to} (and its spam folder).')
except smtplib.SMTPAuthenticationError:
    print('✗ Login failed — check the mailbox password in Truehost.')
except Exception as e:
    print(f'✗ Could not send: {type(e).__name__}: {e}')
