// Demo only: the server must check that this candidate applied to this employer's job.
getCV().then(cv => {
  if (!cv) return;
  const $ = id => document.getElementById(id);
  const {file} = cv, url = URL.createObjectURL(file);
  $('name').textContent = file.name;
  $('meta').textContent = `${describe(file)} • Attached with application`;
  Object.assign($('download'), {href: url, download: file.name, hidden: false});
  if (/\.pdf$/i.test(file.name)) Object.assign($('view'), {href: url, hidden: false});
});
