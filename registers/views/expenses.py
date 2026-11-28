import re
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _, ngettext
from django.views.decorators.http import require_http_methods

from registers.forms import ExpenseCreateForm
from registers.models import Expense, Installment, QuickFillPreset, RecurringExpense
from utils.http import delete_owned, safe_return_url

from . import RECENT_LIMIT


def _create(user, form):
    """Save the expense: as an installment plan, or a single expense (linked to a new recurring one if asked)."""
    data = form.cleaned_data
    if data['installments'] > 1:
        Installment.create_plan(
            user, description=data['description'], total_amount=data['amount'],
            total_installments=data['installments'], start_date=data['date'],
            category=data['category'], payment_method=data['payment_method'],
        )
        return ngettext("%(count)s installment has been registered.",
                        "%(count)s installments have been registered.",
                        data['installments']) % {'count': data['installments']}
    expense = form.save(commit=False)
    expense.user = user
    if data['is_recurring']:
        expense.reccurring_expense = RecurringExpense.start_from(expense)
    expense.save()
    return _("Expense %(expense)s has been registered.") % {'expense': str(expense)}


def _prefill(user, params):
    """Form initial values from `?copy=<expense id>` (as a single expense) and `?date=YYYY-MM-DD`."""
    initial = {}
    key = params.get('copy', '')
    if key.isdigit():
        source = get_object_or_404(Expense, pk=key, user=user)
        description = source.description
        if source.installment_plan_id:
            description = re.sub(r' - \d+/\d+$', '', description)
        initial = {'description': description, 'amount': source.amount,
                   'category': source.category_id, 'payment_method': source.payment_method_id}
    try:
        initial['date'] = date.fromisoformat(params.get('date', ''))
    except ValueError:
        pass  # the form defaults to today
    return initial


@login_required
def register_expense(request):
    presets = QuickFillPreset.objects.filter(user=request.user, is_active=True)
    next_url = safe_return_url(request, 'next')
    if request.method == 'POST':
        form = ExpenseCreateForm(request.POST)
        if form.is_valid():
            messages.success(request, _create(request.user, form))
            return redirect(next_url or 'register_expense')
    else:
        key = request.GET.get('quick_fill', '')
        form = ExpenseCreateForm(preset=presets.filter(pk=key).first() if key.isdigit() else None,
                                 initial=_prefill(request.user, request.GET))
    return render(request, 'register/expense_form.html', {
        'form': form,
        'next_url': next_url,
        'quick_fill_presets': presets,
        'recent_expenses': (Expense.objects.filter(user=request.user)
                            .select_related('category').order_by('-updated_at')[:RECENT_LIMIT]),
    })


@login_required
@require_http_methods(["POST"])
def delete_expense(request, pk):
    return delete_owned(request, Expense.objects, pk,
                        _("Expense '%(description)s' deleted successfully."), _('Expense not found'))
