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
  async function forensicVisuals(file) {
    const bitmap = await load(file);
    try {
      const scale = Math.min(1, 1024 / bitmap.width, 1024 / bitmap.height);
      const width = Math.max(1, Math.round(bitmap.width * scale)), height = Math.max(1, Math.round(bitmap.height * scale));
      const sourceCanvas = document.createElement('canvas'); sourceCanvas.width = width; sourceCanvas.height = height;
      const sourceContext = sourceCanvas.getContext('2d', { willReadFrequently: true });
      sourceContext.drawImage(bitmap, 0, 0, width, height);
      const original = sourceContext.getImageData(0, 0, width, height).data;
      const recompressed = await new Promise((resolve, reject) => sourceCanvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('JPEG recompression is unavailable in this browser.')), 'image/jpeg', 0.9));
      const recompressedBitmap = await createImageBitmap(recompressed);
      let elaCanvas;
      try {
        elaCanvas = document.createElement('canvas'); elaCanvas.width = width; elaCanvas.height = height;
        const elaContext = elaCanvas.getContext('2d', { willReadFrequently: true }); elaContext.drawImage(recompressedBitmap, 0, 0, width, height);
        const compressed = elaContext.getImageData(0, 0, width, height).data;
        const ela = elaContext.createImageData(width, height); let total = 0, samples = 0;
        for (let i = 0; i < original.length; i += 4) {
          const difference = Math.max(Math.abs(original[i] - compressed[i]), Math.abs(original[i + 1] - compressed[i + 1]), Math.abs(original[i + 2] - compressed[i + 2]));
          total += difference; samples++;
          const amplified = Math.min(255, difference * 4);
          ela.data[i] = ela.data[i + 1] = ela.data[i + 2] = amplified; ela.data[i + 3] = 255;
        }
        elaContext.putImageData(ela, 0, 0);
        const edgeCanvas = document.createElement('canvas'); edgeCanvas.width = width; edgeCanvas.height = height;
        const edgeContext = edgeCanvas.getContext('2d', { willReadFrequently: true });
        const edges = edgeContext.createImageData(width, height);
        const lum = new Float32Array(width * height);
        for (let i = 0, p = 0; i < original.length; i += 4, p++) lum[p] = .299 * original[i] + .587 * original[i + 1] + .114 * original[i + 2];
        let edgeTotal = 0, edgeSamples = 0;
        for (let y = 1; y < height - 1; y++) for (let x = 1; x < width - 1; x++) {
          const p = y * width + x;
          const gx = -lum[p-width-1] + lum[p-width+1] - 2*lum[p-1] + 2*lum[p+1] - lum[p+width-1] + lum[p+width+1];
          const gy = -lum[p-width-1] - 2*lum[p-width] - lum[p-width+1] + lum[p+width-1] + 2*lum[p+width] + lum[p+width+1];
          const magnitude = Math.min(255, Math.hypot(gx, gy)); edgeTotal += magnitude; edgeSamples++;
          const i = p * 4; edges.data[i] = edges.data[i+1] = edges.data[i+2] = magnitude; edges.data[i+3] = 255;
        }
        edgeContext.putImageData(edges, 0, 0);
        const noiseCanvas = document.createElement('canvas'); noiseCanvas.width = width; noiseCanvas.height = height;
        const noiseContext = noiseCanvas.getContext('2d', { willReadFrequently: true }), noise = noiseContext.createImageData(width, height);
        let noiseTotal = 0, noiseSamples = 0;
        for (let y = 1; y < height - 1; y++) for (let x = 1; x < width - 1; x++) {
          const p = y * width + x, i = p * 4;
          const localMean = (lum[p-width-1]+lum[p-width]+lum[p-width+1]+lum[p-1]+lum[p]+lum[p+1]+lum[p+width-1]+lum[p+width]+lum[p+width+1]) / 9;
          const residual = Math.abs(lum[p] - localMean); noiseTotal += residual; noiseSamples++;
          const value = Math.min(255, residual * 5); noise.data[i] = noise.data[i+1] = noise.data[i+2] = value; noise.data[i+3] = 255;
        }
        noiseContext.putImageData(noise, 0, 0);
        const cloneCanvas = document.createElement('canvas'); cloneCanvas.width = width; cloneCanvas.height = height;
        const cloneContext = cloneCanvas.getContext('2d'); cloneContext.drawImage(sourceCanvas, 0, 0);
        const candidates = [], signatures = new Map(), block = 16, stride = 16;
        if (width >= 128 && height >= 128) {
          for (let y = 0; y + block <= height; y += stride) for (let x = 0; x + block <= width; x += stride) {
            let sum = 0, sumSq = 0;
            for (let by = 0; by < block; by += 2) for (let bx = 0; bx < block; bx += 2) { const value = lum[(y+by)*width+x+bx]; sum += value; sumSq += value*value; }
            const n = (block/2)*(block/2), mean = sum/n, variance = Math.max(0, sumSq/n-mean*mean);
            if (variance < 20) continue;
            const key = `${Math.round(mean/5)}:${Math.round(variance/20)}`;
            const prior = signatures.get(key) || [];
            for (const point of prior) {
              if (Math.abs(point.x-x) > block*2 || Math.abs(point.y-y) > block*2) {
                candidates.push({a:{x:point.x,y:point.y},b:{x,y},similarityHint:'coarse brightness/texture match'});
                if (candidates.length >= 20) break;
              }
            }
            if (candidates.length >= 20) break;
            prior.push({x,y}); signatures.set(key, prior);
          }
        }
        if (candidates.length && typeof cloneContext.strokeRect === 'function') {
          cloneContext.lineWidth = Math.max(2, Math.round(Math.min(width,height)/300)); cloneContext.strokeStyle = '#ff3355';
          for (const pair of candidates) { cloneContext.strokeRect(pair.a.x,pair.a.y,block,block); cloneContext.strokeRect(pair.b.x,pair.b.y,block,block); }
        }
        return { width, height, elaDataUrl: elaCanvas.toDataURL('image/png'), edgeDataUrl: edgeCanvas.toDataURL('image/png'), noiseDataUrl: noiseCanvas.toDataURL('image/png'), cloneDataUrl: cloneCanvas.toDataURL('image/png'), possibleClonePairs: candidates, meanJpegDifference: samples ? +(total / samples).toFixed(3) : 0, meanEdgeMagnitude: edgeSamples ? +(edgeTotal / edgeSamples).toFixed(3) : 0, meanNoiseResidual: noiseSamples ? +(noiseTotal / noiseSamples).toFixed(3) : 0, method: 'JPEG recompression difference, Sobel edges, high-pass residual and coarse patch-similarity candidates. These are exploratory indicators, not proof of editing or authenticity; repeated textures can produce false positives.' };
      } finally { recompressedBitmap.close(); }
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
  const api = { analyze, compare, forensicVisuals };
  root.ELGazeImageTools = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
