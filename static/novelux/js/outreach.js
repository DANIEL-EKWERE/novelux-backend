/* "Send email" window for staff dashboards (SE, CE, Promotion team).
 *   openOutreach()                                  → blank email
 *   openOutreach({emails: 'ada@x.com'})             → to one address
 *   openOutreach({users: [{id, name, email}]})      → to picked people
 *   openOutreach({audience: 'my_authors'})          → to a group
 * Talks to /api/notifications/outreach/… with the dashboard's own token.
 */
(function () {
  var meta = function (n) { var m = document.querySelector('meta[name="' + n + '"]'); return m ? m.content : ''; };
  var API = {
    token: meta('nux-token'), base: meta('nux-api') || '/api',
    req: async function (path, opts, retry) {
      opts = opts || {};
      var headers = { Authorization: 'Bearer ' + this.token };
      if (opts.body) headers['Content-Type'] = 'application/json';
      var r = await fetch(this.base + '/notifications/outreach' + path, { method: opts.method || 'GET', headers: headers,
                                                                          body: opts.body ? JSON.stringify(opts.body) : undefined });
      if (r.status === 401 && retry !== false) {
        var t = await fetch('/master/token/', { credentials: 'same-origin' });
        if (t.ok) { this.token = (await t.json()).access; return this.req(path, opts, false); }
      }
      var d = await r.json().catch(function () { return {}; });
      if (!r.ok) throw d;
      return d;
    },
  };
  function esc(v) { return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function el(id) { return document.getElementById(id); }

  var CSS = '#nxOut{position:fixed;inset:0;z-index:10000;background:rgba(0,0,0,.5);display:flex;align-items:flex-start;justify-content:center;padding:28px 12px;overflow-y:auto;font-family:inherit;}'
    + '#nxOut .box{background:var(--card,var(--bg,#fff));color:var(--fg,#1b1714);border:1px solid var(--border,#e6ddd3);border-radius:16px;width:min(680px,100%);box-shadow:0 20px 60px rgba(0,0,0,.3);}'
    + '#nxOut .hd{display:flex;align-items:center;gap:10px;padding:16px 18px;border-bottom:1px solid var(--border,#e6ddd3);}'
    + '#nxOut .hd b{font-size:16px;flex:1;}#nxOut .x{border:none;background:none;font-size:22px;cursor:pointer;color:var(--muted-fg,#8a7d72);}'
    + '#nxOut .tabs{display:flex;gap:4px;}#nxOut .tabs button{border:1px solid var(--border,#e6ddd3);background:none;color:inherit;border-radius:8px;padding:5px 12px;cursor:pointer;font-size:13px;}'
    + '#nxOut .tabs button.on{background:hsl(14 62% 40%);border-color:hsl(14 62% 40%);color:#fff;}'
    + '#nxOut .bd{padding:16px 18px;}#nxOut label{display:block;font-size:12px;font-weight:600;color:var(--muted-fg,#8a7d72);margin:12px 0 5px;}'
    + '#nxOut input,#nxOut select,#nxOut textarea{width:100%;padding:9px 11px;border:1px solid var(--border,#e6ddd3);border-radius:9px;background:var(--bg,#fff);color:inherit;font:inherit;font-size:14px;box-sizing:border-box;}'
    + '#nxOut textarea{min-height:150px;resize:vertical;line-height:1.5;}'
    + '#nxOut .hint{font-size:12px;color:var(--muted-fg,#8a7d72);margin-top:5px;}'
    + '#nxOut .reach{margin-top:12px;font-size:13px;padding:9px 12px;border-radius:9px;background:var(--muted,#f4efe9);}'
    + '#nxOut .row{display:flex;gap:8px;align-items:center;justify-content:flex-end;margin-top:16px;}'
    + '#nxOut .btn{border:1px solid var(--border,#e6ddd3);background:none;color:inherit;border-radius:9px;padding:8px 16px;cursor:pointer;font-size:14px;}'
    + '#nxOut .btn.p{background:hsl(14 62% 40%);border-color:hsl(14 62% 40%);color:#fff;font-weight:600;}#nxOut .btn:disabled{opacity:.6;cursor:default;}'
    + '#nxOut .chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;}#nxOut .chip{font-size:12px;padding:3px 6px 3px 10px;border-radius:14px;background:var(--muted,#f4efe9);display:flex;gap:4px;align-items:center;}'
    + '#nxOut .chip button{border:none;background:none;cursor:pointer;color:inherit;font-size:14px;}'
    + '#nxOut .res{border:1px solid var(--border,#e6ddd3);border-radius:9px;margin-top:4px;max-height:200px;overflow-y:auto;}'
    + '#nxOut .res div{padding:7px 10px;cursor:pointer;font-size:13px;}#nxOut .res div:hover{background:var(--muted,#f4efe9);}'
    + '#nxOut .err{color:hsl(0 65% 48%);font-size:13px;margin-top:10px;}'
    + '#nxOut table{width:100%;border-collapse:collapse;font-size:13px;}#nxOut td,#nxOut th{padding:7px 6px;border-bottom:1px solid var(--border,#e6ddd3);text-align:left;}'
    + '#nxOut th{font-size:12px;color:var(--muted-fg,#8a7d72);font-weight:500;}#nxOut tr.click{cursor:pointer;}#nxOut tr.click:hover{background:var(--muted,#f4efe9);}'
    + '#nxOut .st{font-size:11px;padding:2px 8px;border-radius:10px;background:var(--muted,#f4efe9);}'
    + '#nxOut .st.sent{color:hsl(142 55% 32%);}#nxOut .st.failed{color:hsl(0 65% 48%);}';

  var S = null;   // state of the open window
  function close() { var o = el('nxOut'); if (o) o.remove(); S = null; }

  window.openOutreach = function (opts) {
    opts = opts || {};
    close();
    if (!el('nxOutCss')) { var st = document.createElement('style'); st.id = 'nxOutCss'; st.textContent = CSS; document.head.appendChild(st); }
    S = { tab: 'compose', audience: opts.audience || (opts.users ? 'users' : 'emails'), users: (opts.users || []).slice(),
          emails: opts.emails || '', subject: opts.subject || '', body: opts.body || '', audiences: null, count: null, timer: null };
    var o = document.createElement('div'); o.id = 'nxOut';
    o.innerHTML = '<div class="box"><div class="hd"><b>Send email</b><div class="tabs"><button data-t="compose" class="on">Compose</button><button data-t="sent">Sent</button></div>'
      + '<button class="x" title="Close">×</button></div><div class="bd" id="nxOutBody"></div></div>';
    document.body.appendChild(o);
    o.addEventListener('click', function (e) { if (e.target === o) close(); });
    o.querySelector('.x').onclick = close;
    o.querySelectorAll('.tabs button').forEach(function (b) {
      b.onclick = function () { S.tab = b.dataset.t; o.querySelectorAll('.tabs button').forEach(function (x) { x.classList.toggle('on', x === b); }); draw(); };
    });
    API.req('/messages/').then(function (d) { if (!S) return; S.audiences = d.audiences; S.history = d.results; draw(); })
      .catch(function (e) { el('nxOutBody').innerHTML = '<div class="err">' + esc(e.detail || 'Could not open email.') + '</div>'; });
    el('nxOutBody').innerHTML = '<div class="hint">Loading…</div>';
  };

  function draw() {
    if (!S || !S.audiences) return;
    if (S.tab === 'sent') return drawSent();
    var b = el('nxOutBody');
    b.innerHTML = '<label for="nxAud">To</label><select id="nxAud">' + S.audiences.map(function (a) {
        return '<option value="' + a.key + '"' + (a.key === S.audience ? ' selected' : '') + '>' + esc(a.label) + '</option>'; }).join('') + '</select>'
      + '<div id="nxWho"></div>'
      + '<label for="nxSub">Subject</label><input id="nxSub" maxlength="200" value="' + esc(S.subject) + '">'
      + '<label for="nxMsg">Message</label><textarea id="nxMsg" placeholder="Hi {name},\n\n…">' + esc(S.body) + '</textarea>'
      + '<div class="hint"><b>{name}</b> becomes each person\'s name. Everyone gets their own copy, and replies come to your email.</div>'
      + '<div class="reach" id="nxReach">…</div><div class="err" id="nxErr" style="display:none"></div>'
      + '<div class="row"><button class="btn" id="nxCancel">Cancel</button><button class="btn p" id="nxSend">Send</button></div>';
    el('nxAud').onchange = function () { S.audience = this.value; drawWho(); reach(); };
    el('nxSub').oninput = function () { S.subject = this.value; };
    el('nxMsg').oninput = function () { S.body = this.value; };
    el('nxCancel').onclick = close;
    el('nxSend').onclick = send;
    drawWho(); reach();
  }

  function drawWho() {
    var w = el('nxWho');
    if (S.audience === 'emails') {
      w.innerHTML = '<textarea id="nxEmails" style="min-height:64px;margin-top:8px;" placeholder="ada@example.com, tunde@example.com">' + esc(S.emails) + '</textarea>'
        + '<div class="hint">One or more email addresses, separated by commas or new lines — anyone, even without a HuxNovel account.</div>';
      el('nxEmails').oninput = function () { S.emails = this.value; reachSoon(); };
    } else if (S.audience === 'users') {
      w.innerHTML = '<input id="nxFind" style="margin-top:8px;" placeholder="Search by name, pen name, username or email…"><div class="res" id="nxRes" style="display:none"></div><div class="chips" id="nxChips"></div>';
      var t;
      el('nxFind').oninput = function () {
        var q = this.value.trim(); clearTimeout(t);
        if (q.length < 2) { el('nxRes').style.display = 'none'; return; }
        t = setTimeout(async function () {
          var d = await API.req('/people/?q=' + encodeURIComponent(q)).catch(function () { return { results: [] }; });
          var res = el('nxRes'); if (!res) return;
          res.style.display = '';
          res.innerHTML = d.results.map(function (p, i) { return '<div data-i="' + i + '"><b>' + esc(p.name) + '</b> · ' + esc(p.email) + ' <span style="opacity:.6">(' + esc(p.role) + ')</span></div>'; }).join('')
            || '<div style="cursor:default;opacity:.7">Nobody found.</div>';
          res.querySelectorAll('[data-i]').forEach(function (r) {
            r.onclick = function () {
              var p = d.results[+r.dataset.i];
              if (!S.users.some(function (u) { return u.id === p.id; })) S.users.push(p);
              el('nxFind').value = ''; res.style.display = 'none'; chips(); reach();
            };
          });
        }, 250);
      };
      chips();
    } else {
      w.innerHTML = '';
    }
  }

  function chips() {
    var c = el('nxChips'); if (!c) return;
    c.innerHTML = S.users.map(function (u, i) { return '<span class="chip">' + esc(u.name || u.email) + '<button data-i="' + i + '" title="Remove">×</button></span>'; }).join('');
    c.querySelectorAll('button').forEach(function (b) { b.onclick = function () { S.users.splice(+b.dataset.i, 1); chips(); reach(); }; });
  }

  function payload() {
    return { audience: S.audience, emails: S.emails, user_ids: S.users.map(function (u) { return u.id; }), subject: S.subject, body: S.body };
  }
  function reachSoon() { clearTimeout(S.timer); S.timer = setTimeout(reach, 400); }
  async function reach() {
    var r = el('nxReach'); if (!r) return;
    r.textContent = 'Counting…';
    try {
      var d = await API.req('/preview/', { method: 'POST', body: payload() });
      if (!S) return;
      S.count = d.count;
      r.innerHTML = d.count ? 'Will reach <b>' + d.count.toLocaleString() + '</b> ' + (d.count === 1 ? 'person' : 'people')
        + (d.sample && d.sample.length ? ' — ' + d.sample.map(esc).join(', ') + (d.count > d.sample.length ? '…' : '') : '') : esc(d.detail || 'Nobody yet.');
    } catch (e) { r.textContent = e.detail || 'Could not count.'; }
  }

  async function send() {
    var err = el('nxErr'); err.style.display = 'none';
    if (!S.subject.trim() || !S.body.trim()) { err.textContent = 'Write a subject and a message.'; err.style.display = ''; return; }
    if (S.count > 1 && !confirm('Send this email to ' + S.count.toLocaleString() + ' people?')) return;
    var btn = el('nxSend'); btn.disabled = true; btn.textContent = 'Sending…';
    try {
      var d = await API.req('/messages/', { method: 'POST', body: payload() });
      S.subject = ''; S.body = ''; S.emails = ''; S.users = [];
      var h = await API.req('/messages/'); S.history = h.results;
      S.tab = 'sent'; S.flash = d.detail;
      document.querySelectorAll('#nxOut .tabs button').forEach(function (x) { x.classList.toggle('on', x.dataset.t === 'sent'); });
      draw();
    } catch (e) {
      err.textContent = e.detail || 'Could not send.'; err.style.display = '';
      btn.disabled = false; btn.textContent = 'Send';
    }
  }

  async function drawSent() {
    var b = el('nxOutBody');
    var list = S.history || [];
    b.innerHTML = (S.flash ? '<div class="reach" style="margin:0 0 12px;">✓ ' + esc(S.flash) + '</div>' : '')
      + (list.length ? '<table><thead><tr><th>Subject</th><th>To</th><th>Sent</th><th>When</th></tr></thead><tbody>'
        + list.map(function (m) {
          return '<tr class="click" data-id="' + m.id + '"><td><b>' + esc(m.subject) + '</b>' + (m.mine ? '' : '<div class="hint" style="margin:0">by ' + esc(m.sender) + '</div>') + '</td>'
            + '<td>' + esc(m.audience_label) + '</td><td>' + m.sent + ' / ' + m.total
            + (m.failed ? ' <span class="st failed">' + m.failed + ' failed</span>' : '') + (m.waiting ? ' <span class="st">' + m.waiting + ' waiting</span>' : '') + '</td>'
            + '<td>' + new Date(m.created_at).toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) + '</td></tr>';
        }).join('') + '</tbody></table>' : '<div class="hint">No emails sent yet.</div>')
      + '<div class="row"><button class="btn" id="nxRefresh">Refresh</button><button class="btn p" id="nxNew">New email</button></div>';
    S.flash = null;
    el('nxRefresh').onclick = async function () { var h = await API.req('/messages/').catch(function () { return null; }); if (h && S) { S.history = h.results; drawSent(); } };
    el('nxNew').onclick = function () { S.tab = 'compose'; document.querySelectorAll('#nxOut .tabs button').forEach(function (x) { x.classList.toggle('on', x.dataset.t === 'compose'); }); draw(); };
    b.querySelectorAll('tr[data-id]').forEach(function (tr) {
      tr.onclick = async function () {
        var d = await API.req('/messages/' + tr.dataset.id + '/').catch(function (e) { alert(e.detail || 'Could not open.'); return null; });
        if (!d || !S) return;
        b.innerHTML = '<button class="btn" id="nxBack">← Back</button><h3 style="margin:14px 0 4px;font-size:15px;">' + esc(d.subject) + '</h3>'
          + '<div class="hint" style="margin:0 0 10px;">To ' + esc(d.audience_label) + ' · ' + d.sent + ' sent, ' + d.failed + ' failed, ' + d.waiting + ' waiting</div>'
          + '<div class="reach" style="white-space:pre-wrap;margin:0 0 12px;">' + esc(d.body) + '</div>'
          + '<table><thead><tr><th>Recipient</th><th>Status</th></tr></thead><tbody>' + d.recipients.map(function (r) {
            return '<tr><td>' + esc(r.name ? r.name + ' · ' : '') + esc(r.email) + (r.error ? '<div class="hint" style="margin:0">' + esc(r.error) + '</div>' : '') + '</td>'
              + '<td><span class="st ' + r.status + '">' + ({ pending: 'waiting', sending: 'sending', sent: 'sent', failed: 'failed' }[r.status] || r.status) + '</span></td></tr>';
          }).join('') + '</tbody></table>' + (d.total > d.recipients.length ? '<div class="hint">Showing the first ' + d.recipients.length + '.</div>' : '');
        el('nxBack').onclick = drawSent;
      };
    });
  }
})();
