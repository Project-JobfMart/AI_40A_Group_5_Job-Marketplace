// The server checks that this candidate applied to this employer's job.
const id = Number(new URLSearchParams(location.search).get("id"));
getCV(`/api/applications/${id}/cv`).then(cv => {
  if (!cv) return;
  const $ = id => document.getElementById(id);
  const {file, url} = cv;
  $('name').textContent = file.name;
  $('meta').textContent = `${describe(file)} • Attached with application`;
  Object.assign($('download'), {href: url + "?download=1", download: file.name, hidden: false});
  if (/\.pdf$/i.test(file.name)) Object.assign($('view'), {href: url, hidden: false});
});
