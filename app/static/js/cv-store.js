async function api(path, options) {
  const res = await fetch(path, options);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || (res.status === 401 ? 'Log in first.' : 'Request failed.'));
  return body;
}
function saveCV(file) {
  const form = new FormData();
  form.append('cv', file);
  return api('/api/cv', {method: 'POST', body: form});
}
const getCV = (path = '/api/cv') => api(path).then(
  d => ({file: {name: d.name, size: d.size}, date: new Date(d.date + (/Z|\+/.test(d.date) ? '' : 'Z')), url: d.url}),
  () => null);
const describe = f => `${f.name.split('.').pop().toUpperCase()} • ${Math.ceil(f.size / 1024)} KB`;
