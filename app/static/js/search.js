const $ = id => document.getElementById(id);
const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[char]));
let page = 1;

async function search(nextPage = 1) {
  const keyword = $('q').value.trim();
  if (keyword.length < 2 || keyword.length > 100) {
    $('count').textContent = 'Enter a keyword between 2 and 100 characters.';
    $('jobs').replaceChildren();
    $('pages').replaceChildren();
    return;
  }

  page = nextPage;
  $('count').textContent = 'Searching…';
  try {
    const query = new URLSearchParams({ q: keyword, page: String(page) });
    const response = await fetch(`/api/jobs/search?${query}`);
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || 'Search failed. Please try again.');

    const results = body.results || [];
    $('count').textContent = results.length ? `Results for “${keyword}”` : 'No matching jobs found.';
    $('jobs').innerHTML = results.map(job => `
      <article class="card">
        <h2>${escapeHTML(job.title)}</h2>
        <p class="muted">${escapeHTML(job.location)}</p>
      </article>`).join('');
    const pageButtons = [];
    if (page > 1) {
      pageButtons.push(`<button class="btn" type="button" data-page="${page - 1}">Previous</button>`);
    }
    if (body.has_more) {
      pageButtons.push(`<button class="btn" type="button" data-page="${page + 1}">Next</button>`);
    }
    $('pages').innerHTML = pageButtons.join('');
  } catch (error) {
    $('count').textContent = error.message;
    $('jobs').replaceChildren();
    $('pages').replaceChildren();
  }
}

$('searchForm').addEventListener('submit', event => {
  event.preventDefault();
  search(1);
});
$('pages').addEventListener('click', event => {
  if (event.target.dataset.page) search(Number(event.target.dataset.page));
});
const initialKeyword = new URLSearchParams(location.search).get('q');
if (initialKeyword) {
  $('q').value = initialKeyword;
  search();
}
