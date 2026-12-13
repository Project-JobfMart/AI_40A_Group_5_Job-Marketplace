const $ = id => document.getElementById(id);
let selected = null;
function pick(file) {
  selected = null;
  let error = '';
  if (!file) {
    $('status').textContent = '';
    $('upload').disabled = true;
    return;
  }
  if (!/\.(pdf|docx)$/i.test(file.name)) error = 'Unsupported format. Choose a PDF or DOCX file.';
  else if (file.size > 2 * 1024 * 1024) error = 'File is too large. The maximum size is 2 MB.';
  else selected = file;
  const size = `${Math.max(1, Math.ceil(file.size / 1024))} KB`;
  $('status').textContent = error || `${file.name} (${size})`;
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
    const form = new FormData();
    form.append('cv', selected);
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || '';
    const response = await fetch('/api/cv', {
      method: 'POST',
      headers: { 'X-CSRF-Token': csrfToken },
      body: form,
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || 'Upload failed. Please try again.');
    $('status').textContent = 'CV uploaded successfully.';
    $('status').className = 'success';
    $('file').value = '';
    selected = null;
  } catch (e) {
    $('status').textContent = e.message;
    $('upload').disabled = false;
  }
  $('progress').hidden = true;
};
