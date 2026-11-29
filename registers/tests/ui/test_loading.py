"""Loading feedback, observed while the server has not answered yet."""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User

from registers.models import Category, CategoryBudgetEstimate, Expense, PaymentMethod, QuickFillPreset

from .base import UITestCase, expect


class LoadingUITestCase(UITestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(username='load', password='pw12345!')
        self.category = Category.objects.create(name='Mercado', type='expense')
        self.income_category = Category.objects.create(name='Salario', type='income')
        self.method = PaymentMethod.objects.create(name='Cash', start_billing_day=1)
        Expense.objects.create(
            user=self.user, description='Pao', amount=Decimal('10'), date=date.today(),
            category=self.category, payment_method=self.method)
        self.login(self.user)
        self.skeleton = self.page.locator('#page-skeleton')
        self.notice = self.page.locator('#page-notice')

    def open(self, path):
        self.page.goto(self.url(path))

    def stay_here(self):
        """Cancel link and form navigations after loading.js has reacted to them, so the page stays in the
        loading state. (Holding the request instead leaves Playwright unable to query the page.)
        `window.sent` counts the submits that would have reached the server."""
        self.page.evaluate("""() => {
            window.sent = 0;
            addEventListener('click', (e) => { if (e.target.closest('a[href]')) e.preventDefault(); });
            addEventListener('submit', (e) => { if (!e.defaultPrevented) { window.sent++; e.preventDefault(); } });
        }""")

    def sent(self):
        return self.page.evaluate('window.sent')

    def shorten_slow_threshold(self):
        self.assertEqual(self.page.get_attribute('#page-loading', 'data-slow-after'), '10000')
        self.page.evaluate('document.getElementById("page-loading").dataset.slowAfter = "800"')

    def fill_income(self):
        self.page.fill('#id_description', 'Salario')
        self.page.fill('#id_amount', '100')
        self.page.fill('#id_date', date.today().isoformat())
        self.page.evaluate(
            '(id) => { document.getElementById("id_category").value = id; }', str(self.income_category.pk))


class TransitionTests(LoadingUITestCase):
    def test_link_navigation_shows_the_skeleton(self):
        self.open('/')
        self.stay_here()
        expect(self.skeleton).to_be_hidden()
        self.page.locator('main a[href^="/gastos/"]').first.click()
        expect(self.skeleton).to_be_visible()
        expect(self.skeleton).to_have_attribute('role', 'status')

    def test_submit_marks_the_button_and_blocks_a_second_send(self):
        self.open('/register/income')
        self.fill_income()
        self.stay_here()
        button = self.page.locator('main form button[type=submit]')
        button.click()
        expect(self.skeleton).to_be_visible()
        expect(button).to_have_attribute('aria-busy', 'true')
        self.page.evaluate('document.querySelector("main form").requestSubmit()')
        self.assertEqual(self.sent(), 1)

    def test_filter_select_shows_the_skeleton(self):
        self.open('/register/estimativas/')
        self.stay_here()
        select = self.page.locator('main form[method=get] select').first
        select.select_option(index=0 if date.today().month != 1 else 1)
        expect(self.skeleton).to_be_visible()

    def test_login_shows_the_skeleton(self):
        self.context.clear_cookies()
        self.open('/login/')
        self.stay_here()
        self.page.fill('input[name=username]', 'load')
        self.page.fill('input[name=password]', 'pw12345!')
        self.page.click('button[type=submit]')
        expect(self.skeleton).to_be_visible()

    def test_csv_download_leaves_the_page_usable(self):
        self.open(f'/export/expense?month={date.today().month}&year={date.today().year}&decimal_sep=.')
        with self.page.expect_download():
            self.page.locator('main a[href*="download=1"]').click()
        expect(self.skeleton).to_be_hidden()

    def test_ctrl_click_does_not_cover_the_page(self):
        self.open('/')
        with self.context.expect_page() as new_tab:
            self.page.locator('#sidebar a[href="/register/expense"]').click(modifiers=['Control'])
        new_tab.value.wait_for_load_state()
        expect(self.skeleton).to_be_hidden()

    def test_refused_confirmation_does_not_cover_the_page(self):
        CategoryBudgetEstimate.objects.create(
            user=self.user, category=self.category, amount=Decimal('50'),
            month=date.today().month, year=date.today().year)
        self.open('/register/estimativas/')
        self.page.on('dialog', lambda dialog: dialog.dismiss())
        self.page.locator('main form[data-confirm] button[type=submit]').first.click()
        expect(self.skeleton).to_be_hidden()

    def test_phone_menu_closes_so_the_skeleton_is_seen(self):
        self.page.set_viewport_size({'width': 390, 'height': 800})
        self.open('/')
        self.stay_here()
        self.page.click('#nav-toggle')
        self.page.locator('#sidebar a[href="/register/expense"]').click()
        expect(self.skeleton).to_be_visible()
        expect(self.page.locator('#nav-overlay')).to_be_hidden()

    def test_link_inside_a_dialog_spins_because_the_skeleton_is_behind_it(self):
        self.open('/')
        self.stay_here()
        self.page.locator('#payment-notifications-toggle').click()
        link = self.page.locator('#payment-notifications footer a')
        link.click()
        expect(link).to_have_attribute('aria-busy', 'true')

    def test_returning_from_the_page_cache_uncovers_it(self):
        self.open('/')
        self.page.evaluate('App.loading.show()')
        expect(self.skeleton).to_be_visible()
        self.page.evaluate('dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true }))')
        expect(self.skeleton).to_be_hidden()

    def test_named_submit_button_still_reaches_the_server(self):
        today = date.today()
        month, year = (12, today.year - 1) if today.month == 1 else (today.month - 1, today.year)
        CategoryBudgetEstimate.objects.create(
            user=self.user, category=self.category, amount=Decimal('50'), month=month, year=year)
        self.open('/register/estimativas/')
        with self.page.expect_request(lambda r: r.method == 'POST' and 'copiar' in r.url) as request:
            self.page.locator('button[name=action][value=all]').click()
        self.assertIn('action=all', request.value.post_data)
        self.page.wait_for_load_state()


class OfflineAndSlowTests(LoadingUITestCase):
    def test_offline_click_keeps_the_page_and_says_so(self):
        self.open('/')
        self.context.set_offline(True)
        self.page.locator('#sidebar a[href="/register/expense"]').click()
        expect(self.notice).to_be_visible()
        expect(self.notice).to_contain_text('conex')
        expect(self.skeleton).to_be_hidden()
        self.assertEqual(self.page.url, self.url('/'))

    def wait_on_a_slow_page(self):
        self.open('/')
        self.shorten_slow_threshold()
        self.stay_here()
        self.page.locator('#sidebar a[href="/register/expense"]').click()
        expect(self.notice).to_be_hidden()
        expect(self.notice).to_be_visible()

    def test_slow_page_retry_opens_it_again(self):
        self.wait_on_a_slow_page()
        self.notice.locator('[data-retry]').click()
        self.page.wait_for_url(self.url('/register/expense'))

    def test_slow_page_can_be_cancelled(self):
        self.wait_on_a_slow_page()
        self.notice.locator('[data-close]').click()
        expect(self.notice).to_be_hidden()
        expect(self.skeleton).to_be_hidden()

    def test_slow_save_never_offers_to_resend(self):
        self.open('/register/income')
        self.fill_income()
        self.shorten_slow_threshold()
        self.stay_here()
        button = self.page.locator('main form button[type=submit]')
        button.click()
        expect(self.notice).to_be_visible()
        expect(self.notice.locator('[data-retry]')).to_be_hidden()
        self.notice.locator('[data-close]').click()
        expect(self.skeleton).to_be_hidden()
        expect(button).not_to_have_attribute('aria-busy', 'true')
        self.assertEqual(self.sent(), 1)


class InPageLoadingTests(LoadingUITestCase):
    def tearDown(self):
        # Playwright never closes a context that still has an unanswered request.
        for route in getattr(self, 'held', []):
            route.abort()
        getattr(self, 'held', []).clear()
        super().tearDown()

    def hold(self, pattern):
        """Fetches matching `pattern` stay unanswered; returns the list of held routes."""
        self.held = []
        self.page.route(pattern, lambda route: self.held.append(route))
        return self.held

    def fail_requests(self, pattern):
        self.page.route(pattern, lambda route: route.abort())

    def collect_alerts(self):
        alerts = []

        def handle(dialog):
            if dialog.type == 'alert':
                alerts.append(dialog.message)
            dialog.accept()

        self.page.on('dialog', handle)
        return alerts

    def test_bell_shows_a_skeleton_while_loading(self):
        self.hold('**/payment-notifications/')
        self.open('/')
        self.page.locator('#payment-notifications-toggle').click()
        expect(self.page.locator('#payment-notifications-content [data-skeleton]').first).to_be_visible()

    def test_category_search_shows_a_skeleton_while_loading(self):
        self.open('/register/expense')
        self.hold('**/register/categories/search/**')
        self.page.locator('#category-search-input').click()
        expect(self.page.locator('#category-dropdown [data-skeleton]').first).to_be_visible()

    def test_category_search_failure_is_said(self):
        self.open('/register/expense')
        self.fail_requests('**/register/categories/search/**')
        self.page.locator('#category-search-input').click()
        expect(self.page.locator('#category-dropdown')).to_contain_text('Não foi possível buscar')

    def test_post_button_failure_alerts_and_frees_the_button(self):
        QuickFillPreset.objects.create(user=self.user, name='Padaria')
        self.open('/register/quick-fill-presets/')
        alerts = self.collect_alerts()
        self.fail_requests('**/delete/')
        button = self.page.locator('main [data-post-url]:visible').first
        button.click()
        expect(button).to_be_enabled()
        self.page.wait_for_timeout(300)
        self.assertEqual(len(alerts), 1)
        self.assertIn('conex', alerts[0])

    def test_recent_item_delete_failure_alerts(self):
        # tall enough not to scroll: scrolling closes the actions menu
        self.page.set_viewport_size({'width': 1280, 'height': 1800})
        self.open('/register/expense')
        alerts = self.collect_alerts()
        self.fail_requests('**/delete/')
        self.page.locator('[data-recent-item] [popovertarget]').first.click()
        self.page.locator('[data-action=delete]:visible').click()
        self.page.wait_for_timeout(300)
        self.assertEqual(len(alerts), 1)
        expect(self.page.locator('[data-recent-item]').first).not_to_have_attribute('aria-busy', 'true')

    def test_daily_chart_shows_a_skeleton_then_offers_retry(self):
        self.open('/gastos/')
        loading = self.page.locator('#daily-spending-chart [data-loading]')
        expect(loading).to_be_hidden()
        held = self.hold('**/daily-spending-data/**')
        self.page.select_option('#dailyChartPeriod', index=2)
        expect(loading.locator('[data-skeleton]').first).to_be_visible()
        self.page.wait_for_timeout(100)
        held.pop().abort()
        retry = self.page.locator('#daily-spending-chart [data-retry]')
        expect(retry).to_be_visible()
        self.page.unroute_all()
        retry.click()
        expect(retry).to_be_hidden()
        expect(loading).to_be_hidden()

    def test_charts_say_when_the_library_did_not_load(self):
        self.fail_requests('**/chart.umd.min.js')
        self.open('/')
        expect(self.page.locator('main [data-chart-error]').first).to_be_visible()
        self.open('/gastos/')
        expect(self.page.locator('#daily-spending-chart [data-chart-error]')).to_be_visible()
