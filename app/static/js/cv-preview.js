const $ = id => document.getElementById(id);
getCV().then(cv => {
  $('replace').onclick = () => cv ? $('confirm').showModal() : location.href = 'upload-cv.html';
  if (!cv) return;
  const {file, date, url} = cv;
  $('name').textContent = $('current').textContent = file.name;
  $('meta').textContent = `${describe(file)} • Uploaded ${date.toLocaleDateString()}`;
  $('replace').textContent = 'Replace';
  Object.assign($('download'), {href: url + "?download=1", download: file.name, hidden: false});
  $('preview').hidden = false;
  if (/\.pdf$/i.test(file.name)) {
    const frame = Object.assign(document.createElement('iframe'), {src: url, title: 'CV preview'});
    $('preview').append(frame);
  } else $('preview').textContent = 'DOCX files cannot be previewed in the browser. Download the file to read it.';
});
