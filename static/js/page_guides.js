(() => {
  const dialog = document.getElementById('page-guide');
  const opener = document.getElementById('page-guide-open');
  if (!dialog || !opener || typeof dialog.showModal !== 'function') return;
  const form = document.getElementById('page-guide-dismiss');
  const status = document.getElementById('page-guide-status');
  let saving = false;
  function open() {
    if (!dialog.open) dialog.showModal();
    document.getElementById('page-guide-title').focus();
  }
  function close() { dialog.close(); opener.focus(); }
  opener.hidden = false;
  opener.addEventListener('click', open);
  document.getElementById('page-guide-later').addEventListener('click', close);
  dialog.addEventListener('cancel', event => {
    event.preventDefault();
    form.requestSubmit(document.getElementById('page-guide-later'));
  });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (saving) return;
    saving = true;
    const button = form.querySelector('[type="submit"]');
    button.disabled = true;
    status.textContent = 'Saving your preference…';
    try {
      const response = await fetch(form.action, {method: 'POST', body: new FormData(form), headers: {Accept: 'application/json'}});
      if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw new Error('Not saved');
      const result = await response.json();
      if (!result.saved) throw new Error('Not saved');
      dialog.dataset.firstVisit = 'false';
      status.textContent = '';
      close();
    } catch (_) {
      status.textContent = 'Your preference could not be saved. Try again, or close for now; this guide may appear next time.';
    } finally {
      saving = false;
      button.disabled = false;
    }
  });
  if (dialog.dataset.firstVisit === 'true') open();
})();
