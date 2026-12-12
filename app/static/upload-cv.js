const $ = id => document.getElementById(id);
let selected = null;
function pick(file) {
  selected = null;
  let error = '';
  if (!file) return;
  if (!/\.(pdf|docx)$/i.test(file.name)) error = 'Unsupported format. Choose a PDF or DOCX file.';
  else if (file.size > 5 * 1024 * 1024) error = 'File is too large. The maximum size is 5 MB.';
  else selected = file;
  $('status').textContent = error || `${file.name} (${describe(file)})`;
  $('status').className = error ? 'danger' : '';
  $('upload').disabled = !selected;
}
$('file').onchange = e => pick(e.target.files[0]);
$('drop').ondragover = e => { e.preventDefault(); $('drop').classList.add('over'); };
$('drop').ondragleave = () => $('drop').classList.remove('over');
$('drop').ondrop = e => { e.preventDefault(); $('drop').classList.remove('over'); pick(e.dataTransfer.files[0]); };
$('upload').onclick = async () => {
  $('upload').disabled = true;
  $('progress').hidden = false;
  $('status').textContent = 'Uploading...';
  try {
    await saveCV(selected);
    $('status').textContent = 'CV uploaded.';
    setTimeout(() => { location.href = '/cv'; }, 800);
  } catch {
    $('status').textContent = 'Upload failed. Try again.';
    $('upload').disabled = false;
  }
  $('progress').hidden = true;
};
