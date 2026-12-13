/* User Story #14: Apply widget (API integration + state) and My Applications niceties.
   State machine:  idle --submit--> submitting --201--> applied
                                           |--409 already_applied--> applied
                                           |--409 job_closed-------> closed
                                           |--400/network----------> idle (+ inline error)  */
(function () {
  'use strict';
  var LABELS = { submitted: 'Submitted', in_review: 'In review', shortlisted: 'Shortlisted', interview: 'Interview', rejected: 'Rejected', hired: 'Hired' };
  var ICONS = { submitted: '\u25cf', in_review: '\u25d4', shortlisted: '\u2605', interview: '\u260e', rejected: '\u2715', hired: '\u2714' };

  function toast(message, kind) {
    var box = document.querySelector('.aw-toasts');
    if (!box) { box = document.createElement('div'); box.className = 'aw-toasts'; document.body.appendChild(box); }
    var t = document.createElement('div'); t.className = 'aw-toast ' + (kind || 'info'); t.textContent = message;
    box.appendChild(t); setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, 6000);
  }
  function fmtDate(iso) {
    var d = new Date(String(iso).replace(' ', 'T'));
    return isNaN(d) ? '' : d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
  }

  // ---- My Applications page: scroll to the new row, then clean ?new= from the URL
  var hl = document.querySelector('.app-card.highlight');
  if (hl) {
    hl.scrollIntoView({ block: 'center', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    if (window.history && history.replaceState) { var u = new URL(location.href); u.searchParams.delete('new'); history.replaceState(null, '', u); }
  }

  // ---- Apply widget
  var root = document.querySelector('[data-apply-widget]');
  if (!root || !window.fetch) return;           // without fetch the normal form POST still works
  var q = function (s) { return root.querySelector(s); };
  var dlg = q('#aw-dialog'), form = q('[data-aw-form]'), note = q('#aw-note'), count = q('[data-aw-count]'),
      err = q('[data-aw-error]'), submit = q('[data-aw-submit]'), live = q('[data-aw-live]');
  var state = { phase: root.dataset.phase, application: null };

  function pillHtml(status) {
    var s = LABELS[status] ? status : 'submitted';
    return '<span class="app-pill st-' + s + '"><span aria-hidden="true">' + ICONS[s] + '</span> ' + LABELS[s] + '</span>';
  }
  function render() {                           // single place that maps state -> DOM
    q('[data-aw-open]').hidden = state.phase !== 'idle';
    q('[data-aw-applied]').hidden = state.phase !== 'applied';
    q('[data-aw-closed]').hidden = state.phase !== 'closed';
    submit.disabled = state.phase === 'submitting';
    submit.classList.toggle('is-loading', state.phase === 'submitting');
    if (state.phase === 'applied' && state.application) {
      q('[data-aw-title]').textContent = 'Applied on ' + fmtDate(state.application.applied_at);
      q('[data-aw-pill]').innerHTML = pillHtml(state.application.status);
    }
  }
  function showError(msg) { err.textContent = msg; err.hidden = !msg; }
  function announce(msg) { live.textContent = ''; setTimeout(function () { live.textContent = msg; }, 30); }

  q('[data-aw-open]').addEventListener('click', function () { showError(''); dlg.showModal(); note.focus(); });
  q('[data-aw-cancel]').addEventListener('click', function () { dlg.close(); });
  note.addEventListener('input', function () {
    count.textContent = note.value.length; count.parentNode.classList.toggle('over', note.value.length > 1000);
  });

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (state.phase === 'submitting') return;   // double-click guard
    if (note.value.length > 1000) { showError('Cover note must be 1000 characters or fewer.'); return; }
    showError(''); state.phase = 'submitting'; render();
    fetch(root.dataset.api, {
      method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json', 'X-CSRF-Token': root.dataset.csrf },
      body: JSON.stringify({ cover_note: note.value })
    }).then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { return { status: r.status, data: d }; }); })
      .then(function (res) {
        var d = res.data;
        if (res.status === 401) { location.href = root.dataset.loginUrl + '?next=' + encodeURIComponent(location.pathname); return; }
        if (res.status === 201 || d.code === 'already_applied') {
          state.application = d.application || null; state.phase = 'applied'; dlg.close(); render();
          toast(d.message || 'Application submitted.', res.status === 201 ? 'success' : 'info'); announce(d.message || '');
        } else if (d.code === 'job_closed') {
          state.phase = 'closed'; dlg.close(); render(); toast(d.message, 'error'); announce(d.message);
        } else {
          state.phase = 'idle'; render(); showError(d.message || 'Something went wrong. Please try again.');
        }
      })
      .catch(function () { state.phase = 'idle'; render(); showError('Network problem. Please check your connection and try again.'); });
  });
  render();
})();
