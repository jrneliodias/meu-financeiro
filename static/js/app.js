// Helpers shared by every page (loaded in core/base.html).
window.App = {
  brl: (value, decimals = 2) => new Intl.NumberFormat('pt-BR', {
    style: 'currency', currency: 'BRL', minimumFractionDigits: decimals, maximumFractionDigits: decimals,
  }).format(value),
  csrfToken: () => (document.cookie.match(/(?:^|; )csrftoken=([^;]*)/) || [])[1] || '',
  // POST with Django's CSRF token; `body` is sent as JSON when given.
  post(url, body) {
    const headers = { 'X-CSRFToken': App.csrfToken(), 'X-Requested-With': 'XMLHttpRequest' };
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    return fetch(url, { method: 'POST', headers, body: body === undefined ? undefined : JSON.stringify(body) });
  },
};

// <form data-confirm="…">: ask before submitting.
document.addEventListener('submit', (event) => {
  const form = event.target;
  if (form.dataset.confirm && !confirm(form.dataset.confirm)) event.preventDefault();
});

// <button data-post-url="…" [data-confirm="…"]>: confirm, POST, reload on success, show the error otherwise.
document.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-post-url]');
  if (!button || (button.dataset.confirm && !confirm(button.dataset.confirm))) return;
  App.busy(button, true);
  let response;
  try {
    response = await App.post(button.dataset.postUrl);
  } catch (error) {
    App.busy(button, false);
    alert(App.networkError());
    return;
  }
  const data = await response.json().catch(() => ({}));
  if (data.success) return App.loading.reload();
  App.busy(button, false);
  alert(data.error || `Erro ${response.status}`);
});

// Action menus ([popover][data-menu]) open under the button that toggles them, or above when there's no room.
// 'toggle' doesn't bubble, so listen in the capture phase.
document.addEventListener('toggle', (event) => {
  const menu = event.target;
  if (event.newState !== 'open' || !menu.matches('[data-menu]')) return;
  const rect = document.querySelector(`[popovertarget="${menu.id}"]`).getBoundingClientRect();
  const fitsBelow = rect.bottom + menu.offsetHeight + 8 < window.innerHeight;
  menu.style.top = `${fitsBelow ? rect.bottom + 4 : rect.top - menu.offsetHeight - 4}px`;
  menu.style.left = `${Math.max(8, rect.right - menu.offsetWidth)}px`;
}, true);

// A fixed menu would detach from its button on scroll, so close it instead.
document.addEventListener('scroll', () => {
  document.querySelector('[data-menu]:popover-open')?.hidePopover();
}, { capture: true, passive: true });
