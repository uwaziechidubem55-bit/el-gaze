/* Local image metadata inspection and re-encoding. Files are never uploaded. */
(function (root) {
  'use strict';
  const TAGS = {
    0x010f: 'Camera make', 0x0110: 'Camera model', 0x0132: 'File date/time',
    0x829a: 'Exposure time', 0x829d: 'F-number', 0x8822: 'Exposure program',
    0x8827: 'ISO', 0x9003: 'Original date/time', 0x9004: 'Digitized date/time',
    0x920a: 'Focal length', 0xa002: 'Image width', 0xa003: 'Image height',
    0x013b: 'Artist', 0x8298: 'Copyright', 0x0112: 'Orientation'
  };
  function tiffInfo(bytes, start, end) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    if (start + 8 > end) return {};
    const little = bytes[start] === 0x49 && bytes[start + 1] === 0x49;
    if (!little && !(bytes[start] === 0x4d && bytes[start + 1] === 0x4d)) return {};
    const u16 = p => p + 2 <= end ? view.getUint16(p, little) : 0;
    const u32 = p => p + 4 <= end ? view.getUint32(p, little) : 0;
    if (u16(start + 2) !== 42) return {};
    const result = {};
    const visited = new Set();
    const readIfd = (offset, depth) => {
      const p = start + offset;
      if (depth > 2 || visited.has(p) || p + 2 > end) return;
      visited.add(p);
      const count = Math.min(u16(p), 512);
      let exifOffset = 0;
      for (let i = 0; i < count; i++) {
        const e = p + 2 + i * 12;
        if (e + 12 > end) break;
        const tag = u16(e), type = u16(e + 2), n = u32(e + 4);
        if (tag === 0x8769) { exifOffset = u32(e + 8); continue; }
        if (tag === 0x8825) continue;
        const name = TAGS[tag];
        if (!name || !n || n > 4096) continue;
        const sizes = { 1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8 };
        const unit = sizes[type]; if (!unit) continue;
        const length = n * unit;
        const data = length <= 4 ? e + 8 : start + u32(e + 8);
        if (data < start || data + length > end) continue;
        let value;
        if (type === 2) {
          value = String.fromCharCode(...bytes.subarray(data, data + Math.min(n, 256))).replace(/\0+$/, '').trim();
        } else if (type === 3) value = n === 1 ? u16(data) : Array.from({ length: Math.min(n, 8) }, (_, j) => u16(data + j * 2));
        else if (type === 4) value = u32(data);
        else if (type === 5 && n === 1) { const den = u32(data + 4); value = den ? `${u32(data)}/${den}` : 'undefined'; }
        else if (type === 9) value = view.getInt32(data, little);
        else value = `[${n} value(s)]`;
        if (value !== '' && value !== undefined) result[name] = value;
      }
      if (exifOffset) readIfd(exifOffset, depth + 1);
    };
    readIfd(u32(start + 4), 0);
    return result;
  }
  function extractExif(input) {
    const b = input instanceof Uint8Array ? input : new Uint8Array(input);
    const metadata = {};
    if (b.length >= 4 && b[0] === 0xff && b[1] === 0xd8) {
      let p = 2;
      while (p + 4 <= b.length) {
        if (b[p] !== 0xff) break;
        const marker = b[p + 1]; p += 2;
        if (marker === 0xd9 || marker === 0xda) break;
        if (marker >= 0xd0 && marker <= 0xd7) continue;
        const len = (b[p] << 8) | b[p + 1];
        if (len < 2 || p + len > b.length) break;
        const data = p + 2, end = p + len;
        if (marker === 0xe1 && data + 6 <= end && String.fromCharCode(...b.subarray(data, data + 6)) === 'Exif\0\0') Object.assign(metadata, tiffInfo(b, data + 6, end));
        p += len;
      }
    } else if (b.length >= 8 && b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) {
      let p = 8;
      while (p + 12 <= b.length) {
        const len = new DataView(b.buffer, b.byteOffset, b.byteLength).getUint32(p);
        if (len > b.length - p - 12) break;
        const type = String.fromCharCode(...b.subarray(p + 4, p + 8));
        if (type === 'eXIf') Object.assign(metadata, tiffInfo(b, p + 8, p + 8 + len));
        if (type === 'IEND') break;
        p += 12 + len;
      }
    }
    return metadata;
  }
  async function inspectImage(file) {
    if (!(file instanceof Blob)) throw new TypeError('Choose a local image file.');
    if (file.size > 30 * 1024 * 1024) throw new RangeError('Image exceeds the 30 MB local inspection limit.');
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) throw new TypeError('Choose a JPEG, PNG, or WebP image.');
    return { name: file.name, type: file.type, size: file.size, metadata: extractExif(await file.arrayBuffer()) };
  }
  async function cleanImage(file) {
    if (typeof createImageBitmap !== 'function') throw new Error('This browser does not support local image cleaning.');
    const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
    if (bitmap.width * bitmap.height > 40000000) { bitmap.close(); throw new RangeError('Image exceeds the 40-megapixel cleaning limit.'); }
    const canvas = document.createElement('canvas'); canvas.width = bitmap.width; canvas.height = bitmap.height;
    const context = canvas.getContext('2d', { alpha: file.type !== 'image/jpeg' });
    context.drawImage(bitmap, 0, 0); bitmap.close();
    const outputType = file.type === 'image/webp' ? 'image/webp' : file.type;
    return await new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(new Error('Could not create a metadata-cleaned image.')), outputType, 0.94));
  }
  root.ELGazeMetadata = { extractExif, inspectImage, cleanImage };
  if (typeof module !== 'undefined' && module.exports) module.exports = root.ELGazeMetadata;
})(typeof globalThis !== 'undefined' ? globalThis : this);
