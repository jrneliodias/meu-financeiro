// "Recent" lists under the register forms (register/components/recent_items.html):
// "Use" copies an item into the form above, "Delete" removes it.
document.querySelectorAll('[data-recent-items]').forEach((list) => {
  list.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-action]');
    if (!button) return;
    const item = button.closest('[data-recent-item]');
    button.closest('[popover]')?.hidePopover();

    if (button.dataset.action === 'use') {
      const { description, amount, date, paymentMethodId, categoryId, categoryName } = item.dataset;
      const fields = { id_description: description, id_amount: amount, id_date: date,
                       id_payment_method: paymentMethodId, id_installments: '1' };
      for (const [id, value] of Object.entries(fields)) {
        const field = document.getElementById(id);
        if (field && value) field.value = value;
      }
      if (categoryId && categoryName) CategoryAutocomplete.selectCategory(categoryId, categoryName);
    }

    if (button.dataset.action === 'delete' && confirm(button.dataset.confirm)) {
      const waiting = (on) => {
        item.toggleAttribute('aria-busy', on);
        item.classList.toggle('animate-pulse', on);
        item.classList.toggle('pointer-events-none', on);
      };
      waiting(true);
      try {
        const response = await App.post(button.dataset.url);
        const data = await response.json().catch(() => ({}));
        if (data.success) item.remove();
        else alert(data.error || list.dataset.deleteError);
      } catch (error) {
        alert(App.networkError());
      } finally {
        waiting(false);
      }
    }
  });
});
