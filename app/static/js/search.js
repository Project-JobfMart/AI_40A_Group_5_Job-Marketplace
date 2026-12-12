let JOBS = [];
const $ = id => document.getElementById(id);
const PER_PAGE = 3;
let page = 1;
const checked = name => [...document.querySelectorAll(`[name=${name}]:checked`)].map(i => i.value);

const esc = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
async function load() {
  const res = await fetch('/api/jobs?q=' + encodeURIComponent($('q').value.trim()));
  if (!res.ok) { $('count').textContent = 'Jobs could not be loaded. Refresh to try again.'; return; }
  JOBS = await res.json();
  render();
}
function render() {
  const city = $('location').value;
  const types = checked('type'), level = checked('level')[0];
  const list = JOBS.filter(j =>
    (!city || j.city === city) &&
    (!types.length || types.includes(j.type) || (j.remote && types.includes('Remote'))) &&
    (!level || (level === 'entry' ? j.min <= 1 : level === 'mid' ? j.min >= 2 && j.min <= 4 : j.min >= 5))
  ).sort((a, b) => $('sort').value === 'days' ? a.days - b.days : b.match - a.match);
  const total = Math.max(1, Math.ceil(list.length / PER_PAGE));
  $('count').textContent = `Showing ${list.length} matching opportunities ranked by ${$('sort').value === 'days' ? 'date' : 'AI compatibility'}.`;
  $('jobs').innerHTML = list.slice((page - 1) * PER_PAGE, page * PER_PAGE).map(j => `
    <article class="card">
      <div class="row"><div><h3>${esc(j.title)}</h3><p class="muted">${esc(j.company)} • ${esc(j.city)} • ${esc(j.type)}</p></div>
        <div class="match">${j.match}% Match<progress max="100" value="${j.match}"></progress><button class="link save" aria-pressed="false">Save</button></div></div>
      ${j.skills.map(s => `<span class="chip">${esc(s)}</span>`).join('')}
      <div class="row foot"><span class="muted">Experience: ${esc(j.exp)} &nbsp; ${esc(j.pay)} &nbsp; Posted ${j.days} days ago</span>
        <span class="actions"><button class="btn">View Details</button><button class="btn primary apply" data-id="${j.id}">Apply Now</button></span></div>
    </article>`).join('') || '<div class="card"><h3>No results</h3><p class="muted">No jobs match your search. Try another keyword or clear the filters.</p></div>';
  $('pages').innerHTML = total > 1 ? Array.from({length: total}, (_, i) => `<button class="btn ${i + 1 === page ? 'primary' : ''}" data-page="${i + 1}">${i + 1}</button>`).join('') : '';
  document.querySelectorAll('#cities .chip').forEach(c => c.classList.toggle('on', c.textContent === city));
}
const search = () => { page = 1; load(); };
$('cities').innerHTML = [...$('location').options].slice(1).map(o => `<button class="chip">${o.text}</button>`).join('');
$('cities').onclick = e => { if (e.target.matches('.chip')) { $('location').value = e.target.textContent; search(); } };
$('searchForm').onsubmit = e => { e.preventDefault(); $('navQ').value = $('q').value; search(); };
$('navForm').onsubmit = e => { e.preventDefault(); $('q').value = $('navQ').value; search(); };
$('filters').onchange = $('sort').onchange = $('location').onchange = search;
$('clear').onclick = () => {
  document.querySelectorAll('#filters input').forEach(i => i.checked = i.value === '');
  $('q').value = $('navQ').value = $('location').value = '';
  search();
};
$('pages').onclick = e => { if (e.target.dataset.page) { page = +e.target.dataset.page; render(); } };
$('jobs').onclick = async e => {
  if (e.target.matches('.apply')) {
    const res = await fetch(`/api/jobs/${e.target.dataset.id}/apply`, {method: 'POST'});
    e.target.textContent = res.ok ? 'Applied' : 'Log in to apply';
    return;
  }
  if (!e.target.matches('.save')) return;
  const on = e.target.textContent === 'Save';
  e.target.textContent = on ? 'Saved' : 'Save';
  e.target.setAttribute('aria-pressed', on);
};
$('q').value = $('navQ').value = new URLSearchParams(location.search).get('q') || '';
load();
