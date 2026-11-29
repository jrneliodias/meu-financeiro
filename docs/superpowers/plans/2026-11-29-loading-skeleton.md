# Loading Skeleton Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (inline). Steps use checkbox (`- [ ]`) syntax.

**Goal:** Every navigation, form submit and in-page fetch shows loading, error and "taking too long" feedback.

**Architecture:** One shared `static/js/loading.js` driven by native `click`/`submit`/`pageshow` events and markup in `templates/core/loading.html`; in-page fetches reuse `App.skeletonRows` / `App.busy`.

**Tech Stack:** Django templates, vanilla JS, Tailwind CDN, Playwright.

**Spec:** `docs/superpowers/specs/2026-11-29-loading-skeleton-design.md`

## Global Constraints
- No new dependency. No change to views or models.
- Visible strings come from templates (`{% trans %}` + `data-*`), with pt_BR in `locale/`.
- Slow-load threshold: 10 s. Animations off under `prefers-reduced-motion`.
- Tests: `DATABASE_URL= venv/bin/python manage.py test`. No commits unless the user asks.

## Review Focus
- CSV download links must not leave the skeleton stuck.
- Named submit buttons (`name="action"` in the estimate copy form) must still reach the server.
- Ctrl/⌘-click opens a new tab with no skeleton.
- Browser back must not restore a covered page.
- A POST is never re-sent automatically.

### Task 1: Transition skeleton and submit guard
**Files:** Create `templates/core/loading.html`, `static/js/loading.js`, `registers/tests/ui/test_loading.py`. Modify `templates/core/base.html`, `templates/auth/login.html`, `static/js/app.js`, `onchange` submits, recurring dialog `send()`, download links, JS `location.reload()`/`location.href` callers.
**Produces:** `App.loading.show({ method, url })`, `App.loading.hide()`, `App.loading.go(url)`, `App.loading.reload()`; `#page-skeleton`, `#page-notice`.
- [x] Failing UI tests: held link navigation shows `#page-skeleton`; held submit shows it, marks the button `aria-busy` and a second `requestSubmit()` sends no second POST; language/filter selects trigger it; download, Ctrl-click, refused `confirm` and `pageshow` leave it hidden; named submitter still posted.
- [x] Run, expect FAIL (`#page-skeleton` not found).
- [x] Implement. Run, expect PASS.

### Task 2: Offline and slow
**Files:** Modify `static/js/loading.js`, test file.
- [x] Failing tests: offline click keeps the URL and shows `#page-notice`; past `data-slow-after` (10 s, shortened in the test) a GET offers retry and cancel, a POST offers only close.
- [x] Run (FAIL), implement, run (PASS).

### Task 3: In-page loads
**Files:** `static/js/app.js` (`App.skeletonRows(n)`, `App.busy(el, on)`, `App.networkError()`), `payment_notifications.js`, `category_autocomplete.js`, `recent_items.js`, `expense_list_page.js`, `daily_spending_chart.js`, `bar_chart.js`, new `reports/components/chart_skeleton.html`.
- [x] Failing tests: skeleton while held (bell, category search, daily chart); error text on abort (category search, `data-post-url`, recent delete); daily chart retry; "chart unavailable" when the CDN is blocked.
- [x] Run (FAIL), implement, run (PASS).

### Task 4: Translations, docs, verification
- [x] pt_BR/en strings, compile messages, one `CLAUDE.md` bullet, full suite, screenshots.
