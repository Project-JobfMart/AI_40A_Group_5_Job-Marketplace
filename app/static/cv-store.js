// Demo storage in the browser (IndexedDB). Replace these two functions with API calls.
const db = () => new Promise((ok, no) => {
  const r = indexedDB.open('jobmart', 1);
  r.onupgradeneeded = () => r.result.createObjectStore('cv');
  r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error);
});
async function saveCV(file) {
  const t = (await db()).transaction('cv', 'readwrite');
  t.objectStore('cv').put({file, date: new Date()}, 'mine');
  return new Promise((ok, no) => { t.oncomplete = ok; t.onerror = t.onabort = () => no(t.error); });
}
async function getCV() {
  const r = (await db()).transaction('cv').objectStore('cv').get('mine');
  return new Promise((ok, no) => { r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
}
const describe = f => `${f.name.split('.').pop().toUpperCase()} • ${Math.ceil(f.size / 1024)} KB`;
