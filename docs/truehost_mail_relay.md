# Sending email through Truehost (mail relay)

Render can block outgoing SMTP, so the backend sends each email over HTTPS to a
small Python app on your Truehost account. That app sends it from
`noreply@novelux.app` through `mail.novelux.app`.

```
Render backend ──HTTPS──▶ https://relay.novelux.app/send ──SMTP──▶ mail.novelux.app ──▶ inbox
```

- **Relay app:** `deploy/truehost_mail_relay/passenger_wsgi.py` (one file, Python standard library only)
- **Django side:** `novelux_web/mail_relay.py`, switched on by two Render settings

Until you finish step 6, nothing changes: emails keep going through Brevo.

---

## 1. Make a secret key

On your computer, run:

```
python3 -c "import secrets; print(secrets.token_urlsafe(40))"
```

Copy the result. This is `RELAY_SECRET`, and you'll paste it into Truehost (step 3) and Render (step 6). Keep it private.

## 2. Create the address `relay.novelux.app` (cPanel)

1. Go to **cPanel → Domains** (or **Subdomains**) → **Create a new domain**.
2. Enter `relay.novelux.app`. Leave the document root as suggested.
3. Save. Your DNS is on Truehost's nameservers, so the DNS record is added for you. Your website records (`novelux.app`, `www`) are not changed.
4. Go to **cPanel → SSL/TLS Status**, tick `relay.novelux.app`, and click **Run AutoSSL**. Wait until it shows a valid certificate. This can take a few minutes.

## 3. Create the Python app (cPanel → Setup Python App)

1. Click **Create application** and fill in:
   - **Python version:** the newest offered (3.9 or later)
   - **Application root:** `mail_relay`
   - **Application URL:** `relay.novelux.app` (leave the path empty)
   - **Application startup file:** `passenger_wsgi.py`
   - **Application entry point:** `application`
2. Under **Environment variables**, add:

   | Name | Value |
   |---|---|
   | `RELAY_SECRET` | the key from step 1 |
   | `SMTP_PASSWORD` | the password of `noreply@novelux.app` |
   | `SMTP_USER` | `noreply@novelux.app` *(optional, this is the default)* |
   | `RELAY_MAX_PER_HOUR` | `300` *(optional: the most emails per hour)* |

3. Click **Create**.

**If the relay says `relay secret not configured`** even though you added the variables, put them in a private file instead. In **File Manager → `mail_relay`**, create a file named `relay.env` containing:

```
RELAY_SECRET=your-secret-from-step-1
SMTP_PASSWORD=the-noreply-mailbox-password
```

Then restart the app. This folder is outside `public_html`, so the file can't be opened from the web.

## 4. Upload the relay

1. Open **cPanel → File Manager → `mail_relay`**.
2. Replace the `passenger_wsgi.py` that cPanel created with the one from this repo (`deploy/truehost_mail_relay/passenger_wsgi.py`).
3. Back in **Setup Python App**, click **Restart** on the app.

## 5. Check it works

1. **The app is up.** Open `https://relay.novelux.app/health` in your browser. You should see:
   ```json
   {"ok": true, "service": "huxnovel-mail-relay"}
   ```
2. **It can send.** In a terminal, replace `YOUR_SECRET` and `you@gmail.com`, then run:
   ```
   curl -X POST https://relay.novelux.app/send \
     -H "X-Relay-Secret: YOUR_SECRET" -H "Content-Type: application/json" \
     -d '{"to":["you@gmail.com"],"subject":"Relay test","text":"It works!"}'
   ```
   `{"ok": true, …}` means the email was sent. Check the inbox and the spam folder.

## 6. Switch the backend over (Render → Environment)

Add or change these settings, then deploy:

| Name | Value |
|---|---|
| `MAIL_RELAY_URL` | `https://relay.novelux.app` |
| `MAIL_RELAY_SECRET` | the same key as `RELAY_SECRET` |
| `DEFAULT_FROM_EMAIL` | `HuxNovel <noreply@novelux.app>` *(if this is already set to the Gmail address, change it)* |

Then try **Forgot password** on the website with your own email. The reset email should arrive from `noreply@novelux.app`.

**To go back to Brevo at any time:** delete `MAIL_RELAY_URL` on Render and deploy again.

---

## If something goes wrong

The relay writes its log to `mail_relay/stderr.log` (cPanel → File Manager). Render logs show "Email … not sent: …" with the reason.

| You see | Meaning | Fix |
|---|---|---|
| `/health` doesn't load | The app or address isn't set up | Check steps 2–4, then restart the app |
| `401` with `"reason": "relay secret not configured"` | `RELAY_SECRET` isn't set on the app (or is under 24 characters) | Add it in Setup Python App, then **Restart** |
| `401` with `"reason": "no secret received"` | The header didn't reach the app | Use the `X-Relay-Secret` header (some hosts strip `Authorization`) |
| `401` with `"reason": "secret does not match"` | The values differ | Make `RELAY_SECRET` (Truehost) and `MAIL_RELAY_SECRET` (Render) exactly the same, with no spaces, then restart |
| `502 mailbox login failed` | Wrong mailbox password | Update `SMTP_PASSWORD` in Setup Python App, then restart |
| `429 hourly limit reached` | More than `RELAY_MAX_PER_HOUR` emails in an hour | Raise the limit, if Truehost's sending limit allows it |
| Emails land in spam | — | Check SPF/DKIM in **cPanel → Email Deliverability** (Truehost says they're valid) |

## Security notes

- The relay only sends when the request carries the secret. It always sends **from** `noreply@novelux.app`; only the display name can change.
- Each email can have at most 50 recipients and 5 MB in total, and the relay sends at most `RELAY_MAX_PER_HOUR` emails per hour.
- The mailbox password lives only in Truehost's environment variables. It is never in the code or on Render.
