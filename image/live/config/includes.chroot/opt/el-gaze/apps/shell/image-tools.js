/* Local image facts and pairwise similarity only; no network or authenticity claims. */
(function (root) {
  'use strict';
  const MAX_BYTES = 30 * 1024 * 1024;
  const TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
  async function load(file) {
    if (!(file instanceof Blob) || !TYPES.has(file.type)) throw new TypeError('Choose a JPEG, PNG, or WebP image.');
    if (file.size > MAX_BYTES) throw new RangeError('Image exceeds the 30 MB local analysis limit.');
    if (typeof createImageBitmap !== 'function') throw new Error('This browser cannot decode local images.');
    const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
    if (bitmap.width * bitmap.height > 40000000) { bitmap.close(); throw new RangeError('Image exceeds the 40-megapixel analysis limit.'); }
    return bitmap;
  }
  async function digest(file) {
    if (!root.crypto || !root.crypto.subtle) return 'SHA-256 unavailable in this browser context';
    const bytes = await file.arrayBuffer();
    const hash = await root.crypto.subtle.digest('SHA-256', bytes);
    return [...new Uint8Array(hash)].map(v => v.toString(16).padStart(2, '0')).join('');
  }
  async function analyze(file) {
    const bitmap = await load(file);
    try {
      const canvas = document.createElement('canvas'); canvas.width = Math.min(64, bitmap.width); canvas.height = Math.min(64, bitmap.height);
      const context = canvas.getContext('2d', { willReadFrequently: true }); context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
      let r = 0, g = 0, b = 0, alpha = false;
      for (let i = 0; i < pixels.length; i += 4) { r += pixels[i]; g += pixels[i + 1]; b += pixels[i + 2]; if (pixels[i + 3] < 255) alpha = true; }
      const count = pixels.length / 4;
      return { name: file.name, type: file.type, bytes: file.size, width: bitmap.width, height: bitmap.height, aspectRatio: +(bitmap.width / bitmap.height).toFixed(4), alpha, averageRgb: [Math.round(r / count), Math.round(g / count), Math.round(b / count)], sha256: await digest(file), notice: 'These are file/image characteristics, not proof of authenticity, editing, or origin.' };
    } finally { bitmap.close(); }
  }
  async function compare(fileA, fileB) {
    const [a, b] = await Promise.all([load(fileA), load(fileB)]);
    try {
      const sample = bitmap => {
        const c = document.createElement('canvas'); c.width = 9; c.height = 8;
        const ctx = c.getContext('2d', { willReadFrequently: true }); ctx.drawImage(bitmap, 0, 0, 9, 8);
        const p = ctx.getImageData(0, 0, 9, 8).data, gray = [];
        for (let i = 0; i < p.length; i += 4) gray.push(.299 * p[i] + .587 * p[i + 1] + .114 * p[i + 2]);
        let hash = 0n, bit = 0n;
        for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++, bit++) if (gray[y * 9 + x] > gray[y * 9 + x + 1]) hash |= 1n << bit;
        return hash;
      };
      const x = sample(a), y = sample(b); let diff = x ^ y, distance = 0;
      while (diff) { distance += Number(diff & 1n); diff >>= 1n; }
      return { fileA: fileA.name, fileB: fileB.name, differenceBits: distance, similarityPercent: Math.round((64 - distance) / 64 * 100), method: '64-bit difference hash; similar scores are only a visual-similarity hint, not identity or provenance.' };
    } finally { a.close(); b.close(); }
  }
  const api = { analyze, compare };
  root.ELGazeImageTools = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
