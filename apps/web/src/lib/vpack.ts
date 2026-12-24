import type { PageItem } from './api';

type VpackEntry = [number, number, number, string]; // [byteLen, width, height, mime]

export async function streamDecodeVpack(
  url: string,
  onPage: (page: PageItem) => void,
  startIndex: number,
  signal: AbortSignal
): Promise<number> {
  const res = await fetch(url, { signal });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }

  // Fallback if ReadableStream is unavailable
  if (!res.body) {
    const buf = new Uint8Array(await res.arrayBuffer());
    return decodeBufferWhole(buf, onPage, startIndex);
  }

  const reader = res.body.getReader();
  let buf: Uint8Array = new Uint8Array(0);
  let headerLen: number | null = null;
  let entries: VpackEntry[] | null = null;
  let cursor = 0;
  let entryIdx = 0;

  const appendChunk = (chunk: Uint8Array) => {
    if (buf.length === 0) {
      buf = new Uint8Array(chunk);
      return;
    }
    const merged = new Uint8Array(buf.length + chunk.length);
    merged.set(buf, 0);
    merged.set(chunk, buf.length);
    buf = merged;
  };

  const compactBuffer = () => {
    if (cursor > 0 && cursor >= buf.length) {
      buf = new Uint8Array(0);
      cursor = 0;
    } else if (cursor > 65536) {
      buf = buf.slice(cursor);
      cursor = 0;
    }
  };

  while (true) {
    const { done, value } = await reader.read();
    if (value && value.byteLength > 0) {
      appendChunk(value);
    }

    if (headerLen === null && buf.length - cursor >= 8) {
      if (
        buf[cursor] !== 0x56 || // V
        buf[cursor + 1] !== 0x50 || // P
        buf[cursor + 2] !== 0x4b || // K
        buf[cursor + 3] !== 0x31 // 1
      ) {
        throw new Error('Invalid VPK1 header');
      }
      const dv = new DataView(buf.buffer, buf.byteOffset + cursor + 4, 4);
      headerLen = dv.getUint32(0, true);
      cursor += 8;
    }

    if (headerLen !== null && entries === null && buf.length - cursor >= headerLen) {
      const headerBytes = buf.subarray(cursor, cursor + headerLen);
      const headerText = new TextDecoder().decode(headerBytes);
      entries = JSON.parse(headerText) as VpackEntry[];
      cursor += headerLen;
    }

    if (entries !== null) {
      while (entryIdx < entries.length) {
        const [byteLen, w, h, mime] = entries[entryIdx];
        if (buf.length - cursor < byteLen) break;
        const pageSlice = buf.slice(cursor, cursor + byteLen);
        cursor += byteLen;
        const blob = new Blob([pageSlice], { type: mime || 'image/avif' });
        const objectUrl = URL.createObjectURL(blob);
        onPage({
          index: startIndex + entryIdx,
          url: objectUrl,
          width: w || 1080,
          height: h || 1400,
          format: mime || 'image/avif',
        });
        entryIdx += 1;
      }
      compactBuffer();
    }

    if (done) break;
  }

  if (entries === null || entryIdx < entries.length) {
    throw new Error('Truncated vpack stream');
  }
  return entryIdx;
}

function decodeBufferWhole(
  buf: Uint8Array,
  onPage: (page: PageItem) => void,
  startIndex: number
): number {
  if (
    buf.length < 8 ||
    buf[0] !== 0x56 ||
    buf[1] !== 0x50 ||
    buf[2] !== 0x4b ||
    buf[3] !== 0x31
  ) {
    throw new Error('Invalid VPK1 header');
  }
  const dv = new DataView(buf.buffer, buf.byteOffset + 4, 4);
  const headerLen = dv.getUint32(0, true);
  let cursor = 8 + headerLen;
  const entries = JSON.parse(new TextDecoder().decode(buf.subarray(8, cursor))) as VpackEntry[];
  entries.forEach(([byteLen, w, h, mime], idx) => {
    const pageSlice = buf.slice(cursor, cursor + byteLen);
    cursor += byteLen;
    const blob = new Blob([pageSlice], { type: mime || 'image/avif' });
    onPage({
      index: startIndex + idx,
      url: URL.createObjectURL(blob),
      width: w || 1080,
      height: h || 1400,
      format: mime || 'image/avif',
    });
  });
  return entries.length;
}
