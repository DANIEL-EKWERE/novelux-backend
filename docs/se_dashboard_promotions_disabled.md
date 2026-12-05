# SE dashboard: promotion features (disabled)

> **Update — 5 December 2026:** blocks **A, C, D, E and F are restored**. Senior editors can request promotions again, and each request now goes to **both the Promotion team and the CE**, with in-app, push and email notifications. Whoever reviews it first approves or rejects it, and the other side can't review it again. The Promotions page also shows **suggested books** (random books from the SE's authors with 50,000+ words; change it with the `PROMO_SUGGEST_MIN_WORDS` setting).
> Only **block B** (the sidebar link to `/promotions/`, for in-app pop-ups and pushes) is still commented out. Restore it the same way if you want it back. The test is now `SePromotionRequestsTests` in `apps/promotion/tests.py`.


**Disabled on:** 1 December 2026
**Why:** promotions are now handled by the Promotion team (`/promotion/` and `/promotions/`), so senior editors no longer request or manage them from their dashboard.
**File:** `templates/novelux/se_dashboard.html`

Nothing was deleted. Each part is wrapped in a Django template comment, so the code stays in the file but is never sent to the browser:

```
{% comment "PROMO-DISABLED (X): … See docs/se_dashboard_promotions_disabled.md to restore." %}
   …original code, unchanged…
{% endcomment %}
```

To find every block, search the file for `PROMO-DISABLED`.

## What is disabled

| Block | What it is | Where (approx. line) |
|---|---|---|
| **A** | "Promotions" button in the sidebar (under *Tools*) | ~313 |
| **B** | Sidebar link to `/promotions/` (in-app pop-ups, full-screen promotions, push notifications) | ~322 |
| **C** | The "Promotion Requests" page: list of the SE's requests, search box, "New Request" button, "Forward to author" | ~1559 |
| **D** | The "Request Book Promotion" modal (book, tab, section, reason) | ~1832 |
| **E** | One line in the page switcher that loads the requests when the Promotions page opens | ~3918 |
| **F** | All the Promotion Requests JavaScript: `loadMyPromotions`, `searchPromos`, `forwardPromo`, `openPromoModal`, `closePromoModal`, `updatePromoSections`, `submitPromoRequest` and the tab/section list | ~4305 |

## How to bring it back

1. Open `templates/novelux/se_dashboard.html` and search for `PROMO-DISABLED`.
2. For each block you want back, delete **only** its two wrapper lines:
   - the `{% comment "PROMO-DISABLED (…)" %}` line above the code, and
   - the matching `{% endcomment %}` line below it.

   Leave the code between them as it is.
3. Update the test `SeDashboardWithoutPromotionsTests` in `apps/promotion/tests.py`. It checks that these parts are gone, so delete it (or flip its checks) once you restore them.
4. Deploy.

### Restore the blocks together

The blocks depend on each other, so restore them as a set:

- **The full "Promotion Requests" feature** needs **A, C, D, E and F**. The button (A) opens the page (C), the page uses the modal (D) and the JavaScript (F), and E loads the list when the page opens.
- **The `/promotions/` link (B)** stands alone. Restore it on its own if you only want SEs to reach the in-app promotions dashboard again.

Restoring only some of A, C, D, E and F breaks the page. For example, the button would open an empty page, or the page would call functions that don't exist.

## What still works (not changed)

Only the SE dashboard's screens were commented out. The backend is unchanged:

- **Existing requests:** `SEPromotionRequest` records and the API `GET/POST /api/editorial/promotion-requests/` still work. The Promotion team still sees and reviews requests on its dashboard (*Requests* page).
- **Notifications:** sending a request still notifies the author to (optionally) add a promotion banner.
- **Direct access:** senior editors can still open `/promotions/` by typing the address, because `apps/promos/views.py → can_manage()` allows the `se` role. To remove that access completely, take `'se'` out of the role list in `can_manage()`, and update `apps/promos/tests.py` (`test_only_editors_and_admins_manage` and `test_senior_editors_edit_only_their_own` use an SE).
