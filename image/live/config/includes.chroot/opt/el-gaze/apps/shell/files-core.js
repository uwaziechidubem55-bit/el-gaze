/* User-selected local file vault backed by the browser's IndexedDB. */
(function (root) {
  'use strict';
  const DB_NAME = 'el-gaze-files';
  const STORE = 'files';
  const MAX_FILES = 100;
  const MAX_FILE_BYTES = 100 * 1024 * 1024;
  function validateFiles(files) {
    if (!files || files.length < 1) throw new TypeError('Select at least one file.');
    if (files.length > MAX_FILES) throw new RangeError(`Select no more than ${MAX_FILES} files at once.`);
    let total = 0;
    for (const file of files) { if (file.size > MAX_FILE_BYTES) throw new RangeError(`${file.name || 'A file'} exceeds the 100 MB per-file limit.`); total += file.size; }
    if (total > 500 * 1024 * 1024) throw new RangeError('Selected files exceed the 500 MB per-import limit.');
    return true;
  }
  function openDB() {
    if (!root.indexedDB) return Promise.reject(new Error('IndexedDB is unavailable in this browser.'));
    return new Promise((resolve, reject) => {
      const req = root.indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: 'id' });
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error || new Error('Could not open local file storage.'));
    });
  }
  async function importFiles(files) {
    validateFiles(files);
    const db = await openDB();
    try {
      await new Promise((resolve, reject) => {
        const tx = db.transaction(STORE, 'readwrite'), store = tx.objectStore(STORE);
        for (const file of files) store.put({ id: root.crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}`, name: file.name, type: file.type || 'application/octet-stream', size: file.size, lastModified: file.lastModified || 0, importedAt: Date.now(), blob: file });
        tx.oncomplete = resolve; tx.onerror = () => reject(tx.error || new Error('Could not save files locally.')); tx.onabort = () => reject(tx.error || new Error('Local file import was cancelled.'));
      });
    } finally { db.close(); }
  }
  async function listFiles() {
    const db = await openDB();
    try { return await new Promise((resolve, reject) => { const req = db.transaction(STORE).objectStore(STORE).getAll(); req.onsuccess = () => resolve(req.result.sort((a,b) => b.importedAt-a.importedAt)); req.onerror = () => reject(req.error); }); }
    finally { db.close(); }
  }
  async function getFile(id) {
    const db = await openDB();
    try { return await new Promise((resolve, reject) => { const req = db.transaction(STORE).objectStore(STORE).get(id); req.onsuccess = () => resolve(req.result || null); req.onerror = () => reject(req.error); }); }
    finally { db.close(); }
  }
  async function deleteFile(id) {
    const db = await openDB();
    try { await new Promise((resolve, reject) => { const tx = db.transaction(STORE, 'readwrite'); tx.objectStore(STORE).delete(id); tx.oncomplete = resolve; tx.onerror = () => reject(tx.error); }); }
    finally { db.close(); }
  }
  const api = { validateFiles, importFiles, listFiles, getFile, deleteFile };
  root.ELGazeFiles = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
