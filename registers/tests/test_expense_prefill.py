from datetime import date
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from registers.models import Category, Expense, Installment, PaymentMethod
from utils.tests.clock import today_is


class ExpensePrefillTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='u', password='p')
        self.client.login(username='u', password='p')
        self.category = Category.objects.create(name='Uber', type='expense')
        self.pix = PaymentMethod.objects.create(name='Pix', start_billing_day=1)
        self.url = reverse('register_expense')
        self.expense = Expense.objects.create(
            user=self.user, description='Uber', amount=Decimal('20.43'), date=date(2026, 11, 26),
            category=self.category, payment_method=self.pix)

    def initial(self, **params):
        form = self.client.get(self.url, params).context['form']
        return {name: form[name].value() for name in form.fields}

    def test_date_param_prefills_date_and_invalid_one_is_ignored(self):
        self.assertEqual(self.initial(date='2026-11-26')['date'], date(2026, 11, 26))
        with today_is(date(2026, 11, 28)):
            self.assertEqual(self.initial(date='2026-02-30')['date'], date(2026, 11, 28))

    def test_copy_prefills_a_single_expense(self):
        with today_is(date(2026, 11, 28)):
            values = self.initial(copy=self.expense.pk)
        self.assertEqual(
            (values['description'], values['amount'], values['category'], values['payment_method']),
            ('Uber', Decimal('20.43'), self.category.pk, self.pix.pk))
        self.assertEqual((values['date'], values['installments'], bool(values['is_recurring'])),
                         (date(2026, 11, 28), 1, False))

    def test_copy_of_installment_drops_the_number(self):
        plan = Installment.create_plan(
            self.user, description='TV', total_amount=Decimal('300'), total_installments=3,
            start_date=date(2026, 11, 26), category=self.category, payment_method=self.pix)
        self.assertEqual(self.initial(copy=plan.expenses.first().pk)['description'], 'TV')

    def test_copy_of_another_users_expense_is_404(self):
        User.objects.create_user(username='o', password='p')
        self.client.login(username='o', password='p')
        self.assertEqual(self.client.get(self.url, {'copy': self.expense.pk}).status_code, 404)

    def test_saving_returns_to_next_only_inside_the_site(self):
        data = {'description': 'Uber', 'amount': '5', 'date': '2026-11-26', 'installments': 1,
                'category': self.category.pk, 'payment_method': self.pix.pk}
        back = '/despesas/lista/?date=2026-11-26'
        self.assertContains(self.client.get(self.url, {'next': back}), f'name="next" value="{back}"')
        self.assertRedirects(self.client.post(self.url, {**data, 'next': back}), back,
                             fetch_redirect_response=False)
        self.assertRedirects(self.client.post(self.url, {**data, 'next': 'https://evil.example/'}), self.url,
                             fetch_redirect_response=False)

    def test_list_links(self):
        list_url = reverse('expense_list_page')
        by_day = f'{list_url}?date=2026-11-26'
        next_day = urlencode({'next': by_day})
        page = self.client.get(by_day)
        self.assertContains(page, f'{self.url}?date=2026-11-26&amp;{next_day}')
        self.assertContains(page, f'{self.url}?copy={self.expense.pk}&amp;date=2026-11-26&amp;next=')

        page = self.client.get(list_url, {'category_id': self.category.pk})
        self.assertContains(page, f'{self.url}?copy={self.expense.pk}&amp;next=')
        self.assertNotContains(page, 'id="list-new"')
