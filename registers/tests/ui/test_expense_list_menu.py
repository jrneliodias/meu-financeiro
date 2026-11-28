from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User

from registers.models import Category, Expense, PaymentMethod

from .base import UITestCase, expect


class ExpenseListMenuUITest(UITestCase):
    viewport = {'width': 360, 'height': 740}

    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(username='m', password='pw12345!')
        self.expense = Expense.objects.create(
            user=self.user, description='Uber', amount=Decimal('20'), date=date(2026, 11, 26),
            category=Category.objects.create(name='Uber', type='expense'),
            payment_method=PaymentMethod.objects.create(name='Pix', start_billing_day=1))
        self.login(self.user)
        self.list_path = '/despesas/lista/?date=2026-11-26'
        self.page.goto(self.url(self.list_path))
        self.menu = self.page.locator('[data-menu]:popover-open')

    def open_menu(self):
        self.page.get_by_label('Ações de Uber').click()

    def test_options_are_big_enough_to_touch_and_delete_asks_first(self):
        self.open_menu()
        for label in ('Usar como modelo', 'Editar', 'Excluir'):
            self.assertGreaterEqual(self.menu.get_by_text(label).bounding_box()['height'], 44)
        self.menu.get_by_text('Excluir').click()
        expect(self.page.locator('#confirm-delete')).to_be_visible()
        expect(self.menu).to_have_count(0)

    def test_use_as_template_fills_the_form_and_returns_to_the_list(self):
        self.open_menu()
        self.menu.get_by_text('Usar como modelo').click()
        expect(self.page.locator('#id_description')).to_have_value('Uber')
        expect(self.page.locator('#category-search-input')).to_have_value('Uber')
        expect(self.page.locator('#id_date')).to_have_value('2026-11-26')
        self.page.click('main form button[type=submit]')
        self.page.wait_for_url(self.url(self.list_path))
        expect(self.page.locator('#list-count')).to_have_text('2')

    def test_recent_expenses_menu_options_are_big_enough_to_touch(self):
        self.page.goto(self.url('/register/expense'))
        self.page.get_by_label('Ações', exact=True).scroll_into_view_if_needed()
        self.page.wait_for_timeout(200)  # the menu closes on scroll
        self.page.get_by_label('Ações', exact=True).click()
        options = self.menu.locator('a, button')
        expect(options).to_have_count(4)
        for option in options.all():
            self.assertGreaterEqual(option.bounding_box()['height'], 44)
