// Feedback while a page, a save or a list is on its way (markup and strings: templates/core/loading.html).
(() => {
  const byId = (id) => document.getElementById(id);
  const text = () => byId('page-loading').dataset;
  const SPINNER = '<i data-spinner class="fas fa-spinner fa-spin mr-2" aria-hidden="true"></i>';
  let slowTimer = null;

  // A button waiting for the server: spinner, and no second click once `disable` is on.
  App.busy = (button, on, disable = true) => {
    button.querySelector('[data-spinner]')?.remove();
    button.removeAttribute('aria-busy');
    if (disable) button.disabled = on;
    if (on) {
      button.setAttribute('aria-busy', 'true');
      button.insertAdjacentHTML('afterbegin', SPINNER);
    }
  };
  App.skeletonRows = (count, tag = 'div') => `<${tag} data-skeleton aria-hidden="true" class="px-3 py-2">
    <div class="h-4 rounded bg-zinc-600 animate-pulse motion-reduce:animate-none"></div></${tag}>`.repeat(count);
  App.networkError = () => text().networkError;

  function notice(message, closeLabel, onClose, onRetry) {
    const box = byId('page-notice');
    const retry = box.querySelector('[data-retry]');
    const close = box.querySelector('[data-close]');
    box.querySelector('[data-message]').textContent = message;
    retry.hidden = !onRetry;
    retry.onclick = onRetry || null;
    close.textContent = closeLabel;
    close.onclick = () => { box.hidden = true; onClose?.(); };
    box.hidden = false;
  }
  const offline = () => notice(text().offline, text().closeLabel);

  function hide() {
    clearTimeout(slowTimer);
    byId('page-skeleton').hidden = true;
    byId('page-skeleton').removeAttribute('role');
    byId('page-notice').hidden = true;
    document.querySelectorAll('form[data-submitting]').forEach((form) => delete form.dataset.submitting);
    document.querySelectorAll('[data-spinner]').forEach((spinner) => App.busy(spinner.parentElement, false, false));
  }

  // A save is never re-sent: the first one may still reach the server.
  function slow(method, url) {
    if (method === 'get') {
      notice(text().slow, text().cancelLabel, () => { window.stop(); hide(); },
        () => { window.stop(); App.loading.go(url); });
    } else {
      notice(`${text().slow} ${text().slowSave}`, text().closeLabel, hide);
    }
  }

  function show({ method = 'get', url = location.href } = {}) {
    const skeleton = byId('page-skeleton');
    const area = (document.querySelector('[data-loading-area]') || document.querySelector('main')).getBoundingClientRect();
    Object.assign(skeleton.style, { top: `${Math.max(0, area.top)}px`, left: `${area.left}px`, width: `${area.width}px` });
    skeleton.hidden = false;
    // Only while shown: a page with nothing to announce has no "status" of its own.
    skeleton.setAttribute('role', 'status');
    byId('page-notice').hidden = true;
    // On phones the open menu would sit on top of the skeleton.
    if (byId('nav-overlay') && !byId('nav-overlay').classList.contains('hidden')) byId('nav-overlay').click();
    clearTimeout(slowTimer);
    slowTimer = setTimeout(() => slow(method.toLowerCase(), url), Number(text().slowAfter));
  }

  App.loading = {
    show,
    hide,
    go(url) {
      if (!navigator.onLine) return offline();
      show({ url });
      location.assign(url);
    },
    reload() {
      if (!navigator.onLine) return offline();
      show();
      location.reload();
    },
  };

  // The link this click would follow in this tab, if it leaves the page (not an anchor or a download).
  function followedLink(event) {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return null;
    const link = event.target.closest('a[href]');
    if (!link || (link.target && link.target !== '_self') || link.hasAttribute('download')) return null;
    if ('noLoading' in link.dataset || link.getAttribute('href').startsWith('#')) return null;
    if (link.origin !== location.origin) return null;
    if (link.hash && link.pathname === location.pathname && link.search === location.search) return null;
    return link;
  }

  const stop = (event) => {
    event.preventDefault();
    event.stopImmediatePropagation();
  };

  // Capture phase: refuse before any page handler reacts to a click or submit that can't go through.
  window.addEventListener('click', (event) => {
    if (!navigator.onLine && followedLink(event)) { stop(event); offline(); }
  }, true);
  window.addEventListener('submit', (event) => {
    if (event.target.method === 'dialog') return;
    if (event.target.dataset.submitting) stop(event);
    else if (!navigator.onLine) { stop(event); offline(); }
  }, true);

  // Bubble phase on window runs last, so a handler that cancelled the action is respected.
  window.addEventListener('click', (event) => {
    const link = !event.defaultPrevented && followedLink(event);
    if (!link) return;
    // A modal <dialog> is painted above the skeleton, so the link itself has to show it was clicked.
    if (link.closest('dialog')) App.busy(link, true, false);
    show({ url: link.href });
  });
  window.addEventListener('submit', (event) => {
    const form = event.target;
    if (event.defaultPrevented || form.method === 'dialog' || (form.target && form.target !== '_self')) return;
    form.dataset.submitting = 'true';
    // Not disabled: a disabled submitter would drop its name/value from what is sent.
    if (event.submitter && !event.submitter.disabled) App.busy(event.submitter, true, false);
    // getAttribute: a button named "action" shadows form.action.
    const url = new URL(form.getAttribute('action') || location.href, location.href);
    if (form.method === 'get') url.search = new URLSearchParams(new FormData(form)).toString();
    show({ method: form.method, url: url.href });
  });

  // Back/forward may restore this page from cache exactly as it was left: covered.
  window.addEventListener('pageshow', (event) => { if (event.persisted) hide(); });
})();
