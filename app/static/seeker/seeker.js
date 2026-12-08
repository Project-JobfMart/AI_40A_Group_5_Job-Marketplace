(() => {
  const root = document.getElementById('sp'), D = root.dataset;
  const S = JSON.parse(document.getElementById('profile-data').textContent);
  const LV = { Beginner: 35, Intermediate: 65, Advanced: 88, Expert: 95 };
  const LISTS = {
    province: ['Koshi Province', 'Madhesh Province', 'Bagmati Province', 'Gandaki Province', 'Lumbini Province', 'Karnali Province', 'Sudurpashchim Province'],
    'prefs.job_type': ['Full-time', 'Part-time', 'Contract', 'Internship', 'Freelance'],
    'prefs.availability': ['Immediately', '2 Weeks Notice', '1 Month Notice', '3 Months Notice']
  };
  const BLANK = {
    experience: () => ({ title: '', company: '', start: '', end: '', description: '' }),
    education: () => ({ degree: '', institution: '', start: '', end: '' }),
    skills: () => ({ name: '', level: 'Intermediate' })
  };
  const $ = s => root.querySelector(s), $$ = s => [...root.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const opts = (l, v) => '<option value="">Select</option>' + l.map(o => `<option${o === v ? ' selected' : ''}>${esc(o)}</option>`).join('');
  const get = p => p.split('.').reduce((o, k) => o?.[k], S);
  const set = (p, v) => { const k = p.split('.'), l = k.pop(); k.reduce((o, x) => o[x], S)[l] = v; };
  const fld = (p, label, v, type = 'text', req = 0) =>
    `<label class="field">${label}${req ? ' *' : ''}<input data-path="${p}" type="${type}" value="${esc(v)}"><span class="err" data-err="${p}"></span></label>`;
  const row = (kind, i, body) => `<div class="item">${body}<button type="button" class="link danger" data-remove="${kind}:${i}">Remove</button></div>`;

  let editing = !S.headline, snap = JSON.stringify(S), timer;

  function toast(msg, type) {
    const t = $('#toast') || document.getElementById('toast');
    t.textContent = msg; t.className = 'toast show ' + type;
    clearTimeout(timer); timer = setTimeout(() => t.classList.remove('show'), 3200);
  }
  const setErr = (k, m) => { const el = $(`[data-err="${k}"]`); if (el) el.textContent = m; };
  const clearErrs = () => $$('.err').forEach(e => e.textContent = '');

  function score() {
    const p = S.prefs, c = [S.headline, S.phone, S.province && S.city, S.experience.length, S.education.length, S.skills.length,
      p.locations, p.salary_min || p.salary_max, p.job_type, p.availability, S.cv];
    const pct = Math.round(c.filter(Boolean).length / c.length * 100);
    $('#pct').textContent = pct + '%'; $('#pctBar').style.width = pct + '%';
  }

  function render() {
    $('#avatar').textContent = (S.name || '?').split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase();
    $('#experience').innerHTML = S.experience.map((x, i) => row('experience', i,
      `<div class="grid2">${fld(`experience.${i}.title`, 'Job title', x.title, 'text', 1)}${fld(`experience.${i}.company`, 'Company', x.company, 'text', 1)}
       ${fld(`experience.${i}.start`, 'Start', x.start, 'month', 1)}${fld(`experience.${i}.end`, 'End (blank = present)', x.end, 'month')}</div>
       <label class="field">Description<textarea data-path="experience.${i}.description" rows="2">${esc(x.description)}</textarea></label>`)).join('') || '<p class="empty">No roles added yet.</p>';
    $('#education').innerHTML = S.education.map((x, i) => row('education', i,
      `<div class="grid2">${fld(`education.${i}.degree`, 'Degree', x.degree, 'text', 1)}${fld(`education.${i}.institution`, 'Institution', x.institution, 'text', 1)}
       ${fld(`education.${i}.start`, 'Start', x.start, 'month', 1)}${fld(`education.${i}.end`, 'End', x.end, 'month')}</div>`)).join('') || '<p class="empty">No education added yet.</p>';
    $('#skills').innerHTML = S.skills.map((x, i) => `<div class="skill"><div class="skill-top">
      <div><input data-path="skills.${i}.name" value="${esc(x.name)}" placeholder="Skill"><span class="err" data-err="skills.${i}.name"></span></div>
      <select data-path="skills.${i}.level">${opts(Object.keys(LV), x.level)}</select></div>
      <div class="bar"><i style="width:${LV[x.level] || 0}%"></i></div>
      <button type="button" class="link danger" data-remove="skills:${i}">Remove</button></div>`).join('') || '<p class="empty">No skills added yet.</p>';
    $$('select[data-path]').forEach(s => { if (LISTS[s.dataset.path]) s.innerHTML = opts(LISTS[s.dataset.path], get(s.dataset.path)); });
    $$('[data-path]').forEach(e => { e.value = get(e.dataset.path) ?? ''; e.disabled = !editing; });
    $$('[data-add],[data-remove]').forEach(e => e.hidden = !editing);
    $('#saveBtn').disabled = !editing;
    $('#editBtn').textContent = editing ? 'Cancel' : 'Edit Profile';
    $('#cvFile').innerHTML = S.cv ? `<div class="file"><b>${esc(S.cv.name)}</b><small>Uploaded ${esc(S.cv.uploaded)} • ${Math.round(S.cv.size / 1024)} KB</small><a class="btn soft" href="${D.download}">Download</a></div>` : '';
    score();
  }

  root.addEventListener('input', e => { const p = e.target.dataset.path; if (p) { set(p, e.target.value); score(); } });
  root.addEventListener('change', e => { if (/^skills\.\d+\.level$/.test(e.target.dataset.path || '')) render(); });
  root.addEventListener('click', e => {
    const a = e.target.closest('[data-add]'), r = e.target.closest('[data-remove]');
    if (a) { S[a.dataset.add].push(BLANK[a.dataset.add]()); render(); }
    if (r) { const [k, i] = r.dataset.remove.split(':'); S[k].splice(+i, 1); render(); }
  });

  $('#editBtn').onclick = () => {
    if (editing) { Object.keys(S).forEach(k => delete S[k]); Object.assign(S, JSON.parse(snap)); clearErrs(); }
    editing = !editing; render();
  };

  $('#saveBtn').onclick = async () => {
    clearErrs();
    try {
      const r = await fetch(D.api, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(S) });
      const j = await r.json();
      if (!r.ok) {
        Object.entries(j.errors || {}).forEach(([k, m]) => setErr(k, m));
        const first = $$('.err').find(e => e.textContent); if (first) first.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return toast('Fix the highlighted fields before saving.', 'bad');
      }
      Object.assign(S, j.profile); snap = JSON.stringify(S); editing = false; render();
      toast('Profile saved.', 'ok');
    } catch { toast('Could not reach the server. Try again.', 'bad'); }
  };

  $('#cvInput').addEventListener('change', async e => {
    const f = e.target.files[0]; e.target.value = ''; clearErrs();
    if (!f) return;
    if (!/\.(pdf|docx)$/i.test(f.name) || f.size > 5 * 1024 * 1024) return setErr('cv', 'Upload a PDF or DOCX up to 5 MB.');
    const fd = new FormData(); fd.append('cv', f);
    try {
      const r = await fetch(D.cv, { method: 'POST', body: fd }), j = await r.json();
      if (!r.ok) return setErr('cv', j.error || 'Upload failed.');
      S.cv = j.cv; snap = JSON.stringify({ ...JSON.parse(snap), cv: j.cv }); render(); toast('CV uploaded.', 'ok');
    } catch { setErr('cv', 'Upload failed. Try again.'); }
  });

  render();
})();