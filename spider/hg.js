// 黄果短剧 QuickJS 爬虫（FongMi 影视TV type 3）
// 站点：发布页 https://huangguo6.com/（线路域名频繁轮换：运行时抓发布页 → 探活 → 缓存）
//       备用 https://hgdhy1.com/way-home
// 接口：GET  /api/videos/{id}、POST /api/videos/{id}/episodes/{ep}/playback
// 全部请求在设备侧直连完成，不经 worker / 中转。
// 封面是 AES-128-CBC 密文（key/iv 见下），由本爬虫的 proxy() 在设备侧解密后返回。
import { Spider, aesX } from 'catvod';

const UA = 'Mozilla/5.0 (Linux; Android 12; Pixel 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36';
const PUB = [
  'https://huangguo6.com/',
  'https://huangguoai.ai/',
  'https://hgdhy1.com/way-home',
];
const FALLBACK = [
  'https://xjudu.nx51k64p.cc', 'https://imgue2.nx51k64p.cc', 'https://sdyz5.nx51k64p.cc',
];
const BAN = /(huangguo|hgdhy1|hgdj|googletag|cloudflare|cloudfront|gstatic|google|yandex|x\.com|t\.me|jsdelivr|allorigins|instagram|youtube|ahrefs|gmail|tc41p53k|ikorimlt)/i;
const TTL = 10 * 60 * 1000;
const BASE_KEY = 'hg_base_v1';
const PIC_KEY = 'f5d965df75336270';
const PIC_IV = '97b60394abc2fbe1';

const CATS = [
  { type_id: 'original', type_name: '黄果原创' },
  { type_id: 'ai-duanju', type_name: 'AI短剧' },
  { type_id: 'ai-manju', type_name: 'AI漫剧' },
  { type_id: 'newest', type_name: '全部上新' },
  { type_id: 'recommend', type_name: '更多热播' },
  { type_id: 'ranks', type_name: '排行榜' },
];

const FILTERS = {
  original: [
    { key: 'sub', name: '类型', init: '', value: [
      { n: '全部', v: '' }, { n: '漫剧', v: 'manju' }, { n: '短剧', v: 'duanju' } ] },
  ],
  'ai-duanju': [
    { key: 'tab', name: '排序', init: 'hot', value: [
      { n: '热播', v: 'hot' }, { n: '最近更新', v: 'latest' }, { n: '随机', v: 'random' } ] },
  ],
  'ai-manju': [
    { key: 'tab', name: '排序', init: 'hot', value: [
      { n: '热播', v: 'hot' }, { n: '最近更新', v: 'latest' }, { n: '随机', v: 'random' } ] },
  ],
  ranks: [
    { key: 'tab', name: '榜单', init: 'hot', value: [
      { n: '热播榜', v: 'hot' }, { n: '推荐榜', v: 'recommend' }, { n: '飙升榜', v: 'potential' } ] },
  ],
};

function utf8Bytes(s) {
  const out = [];
  for (let i = 0; i < s.length; i++) {
    let c = s.charCodeAt(i);
    if (c < 0x80) out.push(c);
    else if (c < 0x800) { out.push(0xc0 | (c >> 6), 0x80 | (c & 63)); }
    else if (c >= 0xd800 && c <= 0xdbff && i + 1 < s.length) {
      const d = s.charCodeAt(i + 1);
      if (d >= 0xdc00 && d <= 0xdfff) {
        const cp = 0x10000 + ((c - 0xd800) << 10) + (d - 0xdc00);
        out.push(0xf0 | (cp >> 18), 0x80 | ((cp >> 12) & 63), 0x80 | ((cp >> 6) & 63), 0x80 | (cp & 63));
        i++;
      } else { out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63)); }
    } else { out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63)); }
  }
  return new Uint8Array(out);
}

function toText(content) {
  if (content === null || content === undefined) return '';
  if (typeof content === 'string') return content;
  try {
    const u8 = content instanceof Uint8Array ? content : new Uint8Array(content);
    if (typeof TextDecoder === 'function') return new TextDecoder('utf-8').decode(u8);
    let s = '';
    for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
    return s;
  } catch (e) {
    return String(content);
  }
}

function toBytes(content) {
  if (content === null || content === undefined) return new Uint8Array(0);
  if (content instanceof Uint8Array) return content;
  if (typeof ArrayBuffer !== 'undefined' && content instanceof ArrayBuffer) return new Uint8Array(content);
  if (ArrayBuffer.isView(content)) return new Uint8Array(content.buffer, content.byteOffset, content.byteLength);
  if (typeof content === 'string') return utf8Bytes(content);
  return new Uint8Array(content);
}

const B64C = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';

function b64ToBytes(s) {
  s = String(s || '').replace(/\s+/g, '').replace(/-/g, '+').replace(/_/g, '/');
  if (typeof atob === 'function') {
    try {
      const bin = atob(s);
      const out = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i) & 0xff;
      return out;
    } catch (e) {}
  }
  const out = [];
  let buf = 0, bits = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s.charAt(i);
    if (c === '=') break;
    const v = B64C.indexOf(c);
    if (v < 0) continue;
    buf = (buf << 6) | v;
    bits += 6;
    if (bits >= 8) { bits -= 8; out.push((buf >> bits) & 0xff); }
  }
  return new Uint8Array(out);
}

function b64Enc(bytes) {
  if (typeof btoa === 'function') {
    let s = '';
    for (let i = 0; i < bytes.length; i += 8192) {
      s += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192));
    }
    return btoa(s);
  }
  const parts = [];
  for (let i = 0; i < bytes.length; i += 3) {
    const b0 = bytes[i];
    const b1 = i + 1 < bytes.length ? bytes[i + 1] : 0;
    const b2 = i + 2 < bytes.length ? bytes[i + 2] : 0;
    parts.push(B64C[b0 >> 2] + B64C[((b0 & 3) << 4) | (b1 >> 4)]);
    parts.push(i + 1 < bytes.length ? B64C[((b1 & 15) << 2) | (b2 >> 6)] : '=');
    parts.push(i + 2 < bytes.length ? B64C[b2 & 63] : '=');
  }
  return parts.join('');
}

function u8ToText(u8) {
  if (typeof TextDecoder === 'function') return new TextDecoder('utf-8').decode(u8);
  let s = '';
  for (let i = 0; i < u8.length; i += 8192) {
    s += String.fromCharCode.apply(null, u8.subarray(i, i + 8192));
  }
  try { return decodeURIComponent(escape(s)); } catch (e) { return s; }
}

function b64url(s) {
  return b64Enc(utf8Bytes(String(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function unb64url(s) {
  return u8ToText(b64ToBytes(String(s || '')));
}

function asciiBytes(s) {
  const out = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i) & 0xff;
  return out;
}

// ---- 纯 JS AES-128-CBC 解密（aesX 缺失时的兜底）----
function hgGfMul(a, b) {
  let p = 0;
  for (let i = 0; i < 8; i++) {
    if (b & 1) p ^= a;
    const hi = a & 0x80;
    a = (a << 1) & 0xff;
    if (hi) a ^= 0x1b;
    b >>= 1;
  }
  return p;
}
const HG_SBOX = new Uint8Array(256);
const HG_ISBOX = new Uint8Array(256);
(function () {
  for (let a = 0; a < 256; a++) {
    let inv = 0;
    if (a) {
      inv = 1;
      for (let i = 0; i < 254; i++) inv = hgGfMul(inv, a);
    }
    let s = inv, x = inv;
    for (let i = 0; i < 4; i++) { x = ((x << 1) | (x >> 7)) & 0xff; s ^= x; }
    s ^= 0x63;
    HG_SBOX[a] = s;
    HG_ISBOX[s] = a;
  }
})();
function hgExpandKey(key) {
  const w = new Uint8Array(176);
  w.set(key);
  let rcon = 1;
  for (let i = 16; i < 176; i += 4) {
    let t0 = w[i - 4], t1 = w[i - 3], t2 = w[i - 2], t3 = w[i - 1];
    if (i % 16 === 0) {
      const tmp = t0;
      t0 = HG_SBOX[t1] ^ rcon;
      t1 = HG_SBOX[t2];
      t2 = HG_SBOX[t3];
      t3 = HG_SBOX[tmp];
      rcon = hgGfMul(rcon, 2);
    }
    w[i] = w[i - 16] ^ t0;
    w[i + 1] = w[i - 15] ^ t1;
    w[i + 2] = w[i - 14] ^ t2;
    w[i + 3] = w[i - 13] ^ t3;
  }
  return w;
}
const HG_M9 = new Uint8Array(256);
const HG_M11 = new Uint8Array(256);
const HG_M13 = new Uint8Array(256);
const HG_M14 = new Uint8Array(256);
(function () {
  for (let i = 0; i < 256; i++) {
    HG_M9[i] = hgGfMul(i, 9);
    HG_M11[i] = hgGfMul(i, 11);
    HG_M13[i] = hgGfMul(i, 13);
    HG_M14[i] = hgGfMul(i, 14);
  }
})();
const HG_A = new Uint8Array(16);
const HG_B = new Uint8Array(16);
function hgDecBlock(rk, src, so, dst, dOff) {
  const s = HG_A, t = HG_B;
  for (let i = 0; i < 16; i++) s[i] = src[so + i] ^ rk[160 + i];
  for (let round = 9; round >= 0; round--) {
    t.set(s);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) s[r + 4 * c] = HG_ISBOX[t[r + 4 * ((c - r + 4) & 3)]];
    }
    const k = round * 16;
    for (let i = 0; i < 16; i++) s[i] ^= rk[k + i];
    if (round > 0) {
      for (let c = 0; c < 4; c++) {
        const a0 = s[4 * c], a1 = s[4 * c + 1], a2 = s[4 * c + 2], a3 = s[4 * c + 3];
        t[4 * c] = HG_M14[a0] ^ HG_M11[a1] ^ HG_M13[a2] ^ HG_M9[a3];
        t[4 * c + 1] = HG_M9[a0] ^ HG_M14[a1] ^ HG_M11[a2] ^ HG_M13[a3];
        t[4 * c + 2] = HG_M13[a0] ^ HG_M9[a1] ^ HG_M14[a2] ^ HG_M11[a3];
        t[4 * c + 3] = HG_M11[a0] ^ HG_M13[a1] ^ HG_M9[a2] ^ HG_M14[a3];
      }
      s.set(t);
    }
  }
  for (let i = 0; i < 16; i++) dst[dOff + i] = s[i];
}
function hgAesCbcDec(key, iv, data) {
  const rk = hgExpandKey(key);
  const n = data.length - (data.length % 16);
  const out = new Uint8Array(n);
  let prev = iv;
  for (let off = 0; off < n; off += 16) {
    hgDecBlock(rk, data, off, out, off);
    for (let i = 0; i < 16; i++) out[off + i] ^= prev[i];
    prev = data.subarray(off, off + 16);
  }
  return out;
}
function pkcs7Unpad(u8) {
  const n = u8.length;
  if (!n) return u8;
  const pad = u8[n - 1];
  if (pad < 1 || pad > 16 || pad > n) return u8;
  for (let i = n - pad; i < n; i++) if (u8[i] !== pad) return u8;
  return u8.subarray(0, n - pad);
}

function imageMime(bytes) {
  if (!bytes || bytes.length < 4) return '';
  const b = bytes;
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return 'image/png';
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return 'image/jpeg';
  if (b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x38) return 'image/gif';
  if (b.length >= 12 && b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46
    && b[8] === 0x57 && b[9] === 0x45 && b[10] === 0x42 && b[11] === 0x50) return 'image/webp';
  if (b[0] === 0x42 && b[1] === 0x4d) return 'image/bmp';
  return '';
}

function decryptPicBytes(data) {
  if (!data || data.length < 16 || data.length % 16 !== 0) return null;
  let plain = null;
  if (typeof aesX === 'function') {
    try {
      const out = aesX('AES/CBC', false, b64Enc(data), true, PIC_KEY, PIC_IV, true);
      if (out) plain = b64ToBytes(out);
    } catch (e) {
      console.log('hg aesX ' + ((e && e.message) || e));
    }
  }
  if (plain && plain.length) {
    const p = pkcs7Unpad(plain);
    if (imageMime(p)) return p;
  }
  try {
    return pkcs7Unpad(hgAesCbcDec(asciiBytes(PIC_KEY), asciiBytes(PIC_IV), data));
  } catch (e) {
    console.log('hg aes ' + ((e && e.message) || e));
    return null;
  }
}

function stripHtml(s) {
  return decodeEntities(String(s || '').replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
}

function decodeEntities(s) {
  return String(s || '')
    .replace(/&nbsp;/g, ' ')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&apos;/g, "'")
    .replace(/&amp;/g, '&')
    .replace(/&#x([0-9a-f]+);/gi, function (m, h) { return String.fromCharCode(parseInt(h, 16)); })
    .replace(/&#(\d+);/g, function (m, d) { return String.fromCharCode(parseInt(d, 10)); });
}

function extractDomains(html) {
  const out = [];
  const push = function (d) {
    if (!d) return;
    const host = String(d).toLowerCase().replace(/^https?:\/\//, '').replace(/\/.*$/, '');
    if (host && !BAN.test(host)) {
      const u = 'https://' + host;
      if (out.indexOf(u) < 0) out.push(u);
    }
  };
  const s = String(html || '');
  let m;
  const r1 = /线路\s*\d+\s*地址\s*([a-z0-9][a-z0-9.-]*\.[a-z]+)/gi;
  while ((m = r1.exec(s)) !== null) push(m[1]);
  const r2 = /https?:\/\/([a-z0-9-]+\.[a-z0-9-]+\.cc)\b/gi;
  while ((m = r2.exec(s)) !== null) push(m[1]);
  const r3 = /routeDomain__[A-Za-z0-9_]+">([a-z0-9][a-z0-9.-]*\.[a-z]{2,})</gi;
  while ((m = r3.exec(s)) !== null) push(m[1]);
  const r4 = /立即进入\s*(https?:\/\/[a-z0-9][a-z0-9.-]*\.[a-z]{2,})/gi;
  while ((m = r4.exec(s)) !== null) push(m[1]);
  // 三段式线路域名优先（官网两段式放后面）
  out.sort(function (a, b) {
    const na = a.replace(/^https?:\/\//, '').split('.').length;
    const nb = b.replace(/^https?:\/\//, '').split('.').length;
    return nb - na;
  });
  return out;
}

function isContent(html) {
  const s = String(html || '');
  return s.indexOf('hg-card-grid') >= 0 || s.indexOf('hg-drama-card') >= 0;
}

function mainPart(html) {
  const s = String(html || '');
  const m = /<main\b[^>]*>([\s\S]*?)<\/main>/i.exec(s);
  return m ? m[1] : s;
}

function parseCard(slice) {
  const idm = /href="\/video\/(\d+)\//.exec(slice);
  if (!idm) return null;
  const tm = /hg-drama-card__title[^>]*>\s*<a[^>]*>([\s\S]*?)<\/a>/.exec(slice);
  const name = stripHtml(tm ? tm[1] : '');
  if (!name) return null;
  let img = '';
  const dm = /data-src="([^"]+)"/.exec(slice);
  if (dm) img = dm[1];
  if (!img) {
    const sm = /<img[^>]*\bsrc="([^"]+)"/.exec(slice);
    if (sm && !/placeholder/i.test(sm[1])) img = sm[1];
  }
  const em = /hg-drama-card__episode[^>]*>([\s\S]*?)<\/span>/.exec(slice);
  const scm = /hg-drama-card__score[^>]*>([\s\S]*?)<\/span>/.exec(slice);
  const parts = [];
  if (em) parts.push(stripHtml(em[1]));
  if (scm) parts.push(stripHtml(scm[1]));
  return {
    id: idm[1],
    name: name,
    img: decodeEntities(img || ''),
    remarks: parts.filter(function (x) { return x; }).join(' · '),
  };
}

function parseCards(html, opts) {
  const o = opts || {};
  const seg = mainPart(html);
  const grids = [];
  const re = /<div\s+class="([^"]*\bhg-card-grid\b[^"]*)"([^>]*)>/g;
  let m;
  while ((m = re.exec(seg))) {
    grids.push({ start: m.index, end: m.index + m[0].length, cls: m[1], attrs: m[2] });
  }
  if (!grids.length) return { list: [], pagecount: 1 };
  let idx = -1;
  if (o.panel) {
    const pr = new RegExp('data-channel-panel="' + o.panel + '"');
    for (let i = 0; i < grids.length; i++) {
      if (pr.test(grids[i].attrs)) { idx = i; break; }
    }
  }
  if (idx < 0) {
    for (let i = 0; i < grids.length; i++) {
      if (/\bis-active\b/.test(grids[i].cls)) { idx = i; break; }
    }
  }
  if (idx < 0) {
    for (let i = 0; i < grids.length; i++) {
      if (!/\bhidden\b/.test(grids[i].attrs)) { idx = i; break; }
    }
  }
  if (idx < 0) idx = 0;
  const g = grids[idx];
  const next = idx + 1 < grids.length ? grids[idx + 1].start : seg.length;
  const region = seg.slice(g.end, next);
  let pagecount = 1;
  const pj = /data-pages="(\d+)"/g;
  let pm;
  while ((pm = pj.exec(region))) {
    const n = parseInt(pm[1], 10) || 0;
    if (n > pagecount) pagecount = n;
  }
  const list = [];
  const cre = /<div\s+class="hg-drama-card(?:\s[^"]*)?"[^>]*>/g;
  const starts = [];
  let cm;
  while ((cm = cre.exec(region))) starts.push({ at: cm.index });
  for (let i = 0; i < starts.length; i++) {
    const slice = region.slice(starts[i].at, i + 1 < starts.length ? starts[i + 1].at : region.length);
    const item = parseCard(slice);
    if (item) list.push(item);
  }
  return { list: list, pagecount: pagecount };
}

function parseRank(slice) {
  const idm = /href="\/video\/(\d+)\//.exec(slice);
  if (!idm) return null;
  const tm = /hg-rank-item__title[^>]*>\s*<a[^>]*>([\s\S]*?)<\/a>/.exec(slice);
  const name = stripHtml(tm ? tm[1] : '');
  if (!name) return null;
  let img = '';
  const dm = /data-src="([^"]+)"/.exec(slice);
  if (dm) img = dm[1];
  if (!img) {
    const sm = /<img[^>]*\bsrc="([^"]+)"/.exec(slice);
    if (sm && !/placeholder/i.test(sm[1])) img = sm[1];
  }
  const em = /hg-rank-item__ep[^>]*>([\s\S]*?)<\/span>/.exec(slice);
  const scm = /hg-rank-item__score[^>]*>([\s\S]*?)<\/span>/.exec(slice);
  const parts = [];
  if (em) parts.push(stripHtml(em[1]));
  if (scm) parts.push(stripHtml(scm[1]));
  return {
    id: idm[1],
    name: name,
    img: decodeEntities(img || ''),
    remarks: parts.filter(function (x) { return x; }).join(' · '),
  };
}

function parseRanks(html) {
  const seg = mainPart(html);
  const list = [];
  const re = /<div\s+class="hg-rank-item(?:\s[^"]*)?"[^>]*>/g;
  const starts = [];
  let m;
  while ((m = re.exec(seg))) starts.push({ at: m.index });
  for (let i = 0; i < starts.length; i++) {
    const slice = seg.slice(starts[i].at, i + 1 < starts.length ? starts[i + 1].at : seg.length);
    const item = parseRank(slice);
    if (item) list.push(item);
  }
  return list;
}

function cleanEpName(title, epNum) {
  const t = String(title || '').replace(/[$#]/g, ' ').trim();
  if (t && t.length <= 16) return t;
  return '第' + (epNum || 1) + '集';
}

export default class HGSpider extends Spider {
  constructor() {
    super();
    this.base = '';
    this.baseAt = 0;
  }

  async reqText(url, opt) {
    const o = Object.assign({ headers: { 'User-Agent': UA } }, opt || {});
    const r = await this.net.req(url, o);
    if (!r) throw new Error('hg net empty');
    if (r.error) throw new Error('hg net ' + r.error);
    if (r.code && Number(r.code) !== 200) throw new Error('hg http ' + r.code);
    return toText(r.content);
  }

  async reqBytes(url, opt) {
    const o = Object.assign({ headers: { 'User-Agent': UA } }, opt || {});
    o.buffer = 3;
    const r = await this.net.req(url, o);
    if (!r) throw new Error('hg net empty');
    if (r.error) throw new Error('hg net ' + r.error);
    if (r.code && Number(r.code) !== 200) throw new Error('hg http ' + r.code);
    return toBytes(r.content);
  }

  async probe(base) {
    try {
      const html = await this.reqText(base + '/', { headers: { 'User-Agent': UA }, timeout: 9000 });
      return isContent(html);
    } catch (e) {
      console.log('hg probe ' + base + ' ' + ((e && e.message) || e));
      return false;
    }
  }

  async discover(force) {
    const now = Date.now();
    if (!force && this.base && now - this.baseAt < TTL) return this.base;
    if (!force) {
      let c = null;
      try { c = this.local.get(BASE_KEY, null); } catch (e) { console.log('hg local ' + ((e && e.message) || e)); }
      if (c && c.base && c.ts && now - c.ts < TTL) {
        if (await this.probe(c.base)) {
          this.base = c.base;
          this.baseAt = now;
          return c.base;
        }
      }
    }
    const cands = [];
    const texts = await Promise.all(PUB.map((u) => this.reqText(u, {
      headers: { 'User-Agent': UA }, timeout: 9000,
    }).catch((e) => {
      console.log('hg pub ' + u + ' ' + ((e && e.message) || e));
      return '';
    })));
    texts.forEach((t) => {
      if (!t) return;
      extractDomains(t).forEach((u) => { if (cands.indexOf(u) < 0) cands.push(u); });
    });
    FALLBACK.forEach((u) => { if (cands.indexOf(u) < 0) cands.push(u); });
    const winner = await new Promise((resolve) => {
      let left = cands.length;
      let done = false;
      if (!left) { resolve(''); return; }
      cands.forEach((b) => {
        this.probe(b).then((ok) => {
          if (ok && !done) { done = true; resolve(b); }
          left--;
          if (!left && !done) resolve('');
        }, () => {
          left--;
          if (!left && !done) resolve('');
        });
      });
    });
    if (!winner) throw new Error('hg no base');
    this.base = winner;
    this.baseAt = Date.now();
    try { this.local.set(BASE_KEY, { base: winner, ts: this.baseAt }); } catch (e) { console.log('hg local set ' + ((e && e.message) || e)); }
    return winner;
  }

  async page(path) {
    const base = await this.discover(false);
    try {
      return await this.reqText(base + path, {
        headers: { 'User-Agent': UA, Referer: base + '/', Accept: 'text/html,application/xhtml+xml' },
        timeout: 15000,
      });
    } catch (e) {
      console.log('hg page ' + path + ' ' + ((e && e.message) || e));
      this.base = '';
      this.baseAt = 0;
      try { this.local.delete(BASE_KEY); } catch (e2) {}
      const b2 = await this.discover(true);
      return await this.reqText(b2 + path, {
        headers: { 'User-Agent': UA, Referer: b2 + '/', Accept: 'text/html,application/xhtml+xml' },
        timeout: 15000,
      });
    }
  }

  async apiOnce(base, method, path, body) {
    const opt = {
      method: method,
      headers: {
        'User-Agent': UA,
        Accept: 'application/json, text/plain, */*',
        Referer: base + '/',
        Origin: base,
      },
      timeout: 15000,
    };
    if (method === 'POST') {
      opt.headers['Content-Type'] = 'application/json';
      opt.body = body || '{}';
    }
    const text = await this.reqText(base + path, opt);
    let obj;
    try { obj = JSON.parse(text); } catch (e) { throw new Error('hg bad json ' + text.slice(0, 80)); }
    if (!obj || obj.status !== 1) throw new Error('hg api ' + (obj && (obj.msg || obj.status)));
    return obj.data;
  }

  async api(method, path, body) {
    const base = await this.discover(false);
    try {
      return await this.apiOnce(base, method, path, body);
    } catch (e) {
      console.log('hg api ' + path + ' ' + ((e && e.message) || e));
      this.base = '';
      this.baseAt = 0;
      try { this.local.delete(BASE_KEY); } catch (e2) {}
      const b2 = await this.discover(true);
      return await this.apiOnce(b2, method, path, body);
    }
  }

  picUrl(raw) {
    const s = String(raw || '');
    if (!s) return '';
    try {
      return this.proxyUrl({ url: b64url(s), type: 'img' });
    } catch (e) {
      console.log('hg picUrl ' + ((e && e.message) || e));
      return s;
    }
  }

  toItem(it) {
    return {
      vod_id: String(it.id),
      vod_name: it.name,
      vod_pic: this.picUrl(it.img),
      vod_remarks: it.remarks,
    };
  }

  async proxy(params) {
    try {
      const p = params || {};
      const raw = p.url || p.u || '';
      if (!raw) return [400, 'text/plain', 'missing url', {}];
      const target = /^https?:\/\//i.test(raw) ? raw : unb64url(raw);
      if (!/^https?:\/\//i.test(target)) return [400, 'text/plain', 'bad url', {}];
      const host = ((/^https?:\/\/([^/?#]+)/i.exec(target) || [])[1] || '').toLowerCase();
      const hostName = host.replace(/:\d+$/, '');
      const isLocal = !hostName || hostName === 'localhost' || /\.local$/i.test(hostName)
        || /^127\./.test(hostName) || /^10\./.test(hostName) || /^192\.168\./.test(hostName)
        || /^169\.254\./.test(hostName) || /^172\.(1[6-9]|2\d|3[01])\./.test(hostName)
        || hostName === '0.0.0.0' || hostName.indexOf('[') === 0;
      if (isLocal) return [403, 'text/plain', 'host not allowed', {}];
      const data = await this.reqBytes(target, {
        headers: { 'User-Agent': UA, Referer: target, Accept: 'image/*,*/*' },
        timeout: 20000,
      });
      let mime = imageMime(data);
      let body = data;
      if (!mime) {
        const plain = decryptPicBytes(data);
        if (plain) {
          const m2 = imageMime(plain);
          if (m2) { body = plain; mime = m2; }
        }
      }
      if (!mime) return [502, 'text/plain', 'not image', {}];
      return [200, mime, Array.from(body), { 'Cache-Control': 'public, max-age=86400' }];
    } catch (e) {
      console.log('hg proxy ' + ((e && e.message) || e));
      return [502, 'text/plain', String((e && e.message) || e), {}];
    }
  }

  async homeContent(filter) {
    return { class: CATS, filters: FILTERS };
  }

  async categoryContent(tid, pg, filter, extend) {
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const ext = extend || {};
    const p = page > 1 ? '/' + page + '/' : '';
    if (tid === 'ranks') {
      const tab = String(ext.tab || 'hot');
      const t = ['hot', 'recommend', 'potential'].indexOf(tab) >= 0 ? tab : 'hot';
      if (page > 1) return { list: [], page: page, pagecount: 1 };
      const html = await this.page('/ranks/' + t + '/');
      return { list: parseRanks(html).map((x) => this.toItem(x)), page: 1, pagecount: 1 };
    }
    if (tid === 'original') {
      const sub = String(ext.sub || '');
      let prefix = '/original/';
      if (sub === 'manju') prefix = '/original/manju/';
      else if (sub === 'duanju') prefix = '/original/duanju/';
      const html = await this.page(prefix + (page > 1 ? page + '/' : ''));
      const r = parseCards(html, {});
      return { list: r.list.map((x) => this.toItem(x)), page: page, pagecount: r.pagecount };
    }
    if (tid === 'ai-duanju' || tid === 'ai-manju') {
      const root = tid === 'ai-duanju' ? '/ai-duanju' : '/ai-manju';
      const tab = ['hot', 'latest', 'random'].indexOf(String(ext.tab || 'hot')) >= 0 ? String(ext.tab || 'hot') : 'hot';
      let path;
      if (tab === 'random') path = root + '/random/' + (page > 1 ? page + '/' : '');
      else if (tab === 'latest') path = page > 1 ? root + '/' + page + '/' : root + '/';
      else path = page > 1 ? root + '/hot/' + page + '/' : root + '/';
      const html = await this.page(path);
      const r = parseCards(html, { panel: tab });
      return { list: r.list.map((x) => this.toItem(x)), page: page, pagecount: r.pagecount };
    }
    if (tid === 'newest') {
      const html = await this.page('/newest' + p);
      const r = parseCards(html, {});
      return { list: r.list.map((x) => this.toItem(x)), page: page, pagecount: r.pagecount };
    }
    if (tid === 'recommend') {
      const html = await this.page('/recommend' + p);
      const r = parseCards(html, {});
      return { list: r.list.map((x) => this.toItem(x)), page: page, pagecount: r.pagecount };
    }
    return { list: [], page: page, pagecount: 1 };
  }

  async detailContent(ids) {
    const id = Array.isArray(ids) ? ids[0] : ids;
    const d = await this.api('GET', '/api/videos/' + encodeURIComponent(String(id)));
    const eps = (d && Array.isArray(d.episodes)) ? d.episodes : [];
    const vid = String((d && d.id) || id);
    const n = eps.length || Number(d && d.episode_count) || 0;
    const playUrl = eps.map((ep, i) => {
      const epNum = ep.ep_num !== undefined ? ep.ep_num : (i + 1);
      const name = cleanEpName(ep.title, epNum);
      return name + '$' + vid + '|' + epNum;
    }).join('#');
    const tags = (d && Array.isArray(d.tags)) ? d.tags : [];
    const desc = String((d && d.description) || '').trim();
    const remarks = d && d.is_finished ? ('已完结 · 共' + n + '集') : ('更新至' + n + '集');
    return {
      list: [{
        vod_id: vid,
        vod_name: String((d && d.title) || '').trim(),
        vod_pic: this.picUrl((d && d.cover) || ''),
        vod_content: desc + (tags.length ? '\n标签：' + tags.join(' / ') : ''),
        vod_remarks: remarks,
        vod_play_from: '黄果',
        vod_play_url: playUrl,
      }],
    };
  }

  async playerContent(flag, id, vipFlags) {
    const parts = String(id).split('|');
    const vid = parts[0];
    const ep = parts[1] || '1';
    const d = await this.api('POST', '/api/videos/' + encodeURIComponent(vid) + '/episodes/' + encodeURIComponent(ep) + '/playback', '{}');
    const streams = (d && d.streams) || {};
    const url = streams.main || '';
    if (!url) return { parse: 0, url: '' };
    const header = { 'User-Agent': UA };
    const cdn = (d && d.cdn) || {};
    if (cdn.authKey && cdn.authValue) header[String(cdn.authKey)] = String(cdn.authValue);
    return {
      parse: 0,
      url: url,
      header: header,
      format: /\.mp4(\?|$)/i.test(url) ? 'video/mp4' : 'application/x-mpegURL',
    };
  }

  async searchContent(key, quick, pg) {
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const kw = encodeURIComponent(String(key || ''));
    const html = await this.page('/search/video/' + kw + '/' + (page > 1 ? page + '/' : ''));
    const r = parseCards(html, {});
    return { list: r.list.map((x) => this.toItem(x)), page: page, pagecount: r.pagecount };
  }

  isVideoFormat(url) {
    return /\.(m3u8|mp4)(\?|$)/i.test(String(url || ''));
  }
}
