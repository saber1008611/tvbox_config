// 野果短剧 QuickJS 爬虫（FongMi 影视TV / BieCuiLe type 3）
// 站点：发布页 https://ygdj35.com/（Base64 门户里 var lineAry / backupLine 是当前线路）
//       永久站 https://yeguodj.com/（直连常被污染，只作兜底）
// 协议：POST {origin}/api.php<path>，form 公共参数；外层 {errcode,data:"<base64 AES-CBC>"}
//       key=2acf7e91e9864673 iv=1c29882d3ddfcfd6，解出 {status,data,msg,...}，status===1 成功
// 全部请求在设备侧直连完成，不经 worker / 中转。
import { Spider, aesX } from 'catvod';

const UA = 'Mozilla/5.0 (Linux; Android 12; Pixel 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36';
const PORTAL = 'https://ygdj35.com/';
const FALLBACK_ORIGINS = ['https://www.yeguodj.com'];
const AES_KEY = '2acf7e91e9864673';
const AES_IV = '1c29882d3ddfcfd6';
const LIMIT = 20;
const ORIGIN_KEY = 'yg_origin_v1';
const ORIGIN_TTL = 10 * 60 * 1000;
const COMMON = {
  bundleId: 'com.pwa.mater',
  version: '1.3.2',
  oauth_type: 'web',
  language: 'zh',
  via: 'pwa',
  oauth_id: '7d05538c4b8a5e74e82f93c0dab0163c',
  token: '',
  trace_id: '7d05538c4b8a5e74e82f93c0dab0163c',
};

const CATS = [
  { type_id: 'home', type_name: '推荐' },
  { type_id: 'original', type_name: '野果原创' },
  { type_id: 'explore', type_name: '探索分类' },
  { type_id: 'rank', type_name: '排行榜' },
  { type_id: 'urge', type_name: '催更榜' },
];

const FALLBACK_EXPLORE_FILTERS = [
  { key: 'theme', name: '主题', options: [
    { value: 7, name: '野果原创' }, { value: 8, name: '真人短剧' }, { value: 9, name: '魔改漫剧' }, { value: 10, name: '网红改编' },
    { value: 11, name: 'PMV裸舞' }, { value: 47, name: '成人综艺' }, { value: 50, name: '精品里番' }, { value: 54, name: '3D同人' } ] },
  { key: 'setting', name: '设定', options: [
    { value: 23, name: '禁忌伦理' }, { value: 24, name: '职场反差' }, { value: 25, name: '改造调教' }, { value: 26, name: '出轨绿帽' },
    { value: 27, name: '高H剧情' }, { value: 28, name: '后宫多人' }, { value: 29, name: '逆袭系统' } ] },
  { key: 'background', name: '背景', options: [
    { value: 39, name: '校园' }, { value: 40, name: '都市' }, { value: 41, name: '年代' }, { value: 43, name: '古代' },
    { value: 44, name: '玄幻' }, { value: 45, name: '末世' }, { value: 46, name: '灵异' } ] },
  { key: 'time', name: '时间', options: [
    { value: 1, name: '7天内' }, { value: 2, name: '14天内' }, { value: 3, name: '30天内' }, { value: 4, name: '90天内' } ] },
  { key: 'recommend', name: '推荐', options: [
    { value: 1, name: '最新' }, { value: 2, name: '最热' } ] },
];

const RANK_FILTERS = [
  { key: 'rank', name: '榜单', init: 'week', value: [
    { n: '周榜', v: 'week' }, { n: '月榜', v: 'month' } ] },
];
const URGE_FILTERS = [
  { key: 'period', name: '周期', init: 'week', value: [
    { n: '今日', v: 'today' }, { n: '近7天', v: 'week' }, { n: '总计', v: 'all' } ] },
];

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

function b64ToBytes(s) {
  s = String(s || '').replace(/\s+/g, '').replace(/-/g, '+').replace(/_/g, '/');
  if (typeof atob === 'function') {
    const bin = atob(s);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i) & 0xff;
    return out;
  }
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  const out = [];
  let buf = 0, bits = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s.charAt(i);
    if (c === '=') break;
    const v = chars.indexOf(c);
    if (v < 0) continue;
    buf = (buf << 6) | v;
    bits += 6;
    if (bits >= 8) { bits -= 8; out.push((buf >> bits) & 0xff); }
  }
  return new Uint8Array(out);
}

function u8ToText(u8) {
  if (typeof TextDecoder === 'function') return new TextDecoder('utf-8').decode(u8);
  let s = '';
  for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
  try { return decodeURIComponent(escape(s)); } catch (e) { return s; }
}

// ---- 纯 JS AES-128-CBC 解密（aesX 缺失时的兜底）----
function ygGfMul(a, b) {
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
const YG_SBOX = new Uint8Array(256);
const YG_ISBOX = new Uint8Array(256);
(function () {
  for (let a = 0; a < 256; a++) {
    let inv = 0;
    if (a) {
      inv = 1;
      for (let i = 0; i < 254; i++) inv = ygGfMul(inv, a);
    }
    let s = inv, x = inv;
    for (let i = 0; i < 4; i++) { x = ((x << 1) | (x >> 7)) & 0xff; s ^= x; }
    s ^= 0x63;
    YG_SBOX[a] = s;
    YG_ISBOX[s] = a;
  }
})();
function ygExpandKey(key) {
  const w = new Uint8Array(176);
  w.set(key);
  let rcon = 1;
  for (let i = 16; i < 176; i += 4) {
    let t0 = w[i - 4], t1 = w[i - 3], t2 = w[i - 2], t3 = w[i - 1];
    if (i % 16 === 0) {
      const tmp = t0;
      t0 = YG_SBOX[t1] ^ rcon;
      t1 = YG_SBOX[t2];
      t2 = YG_SBOX[t3];
      t3 = YG_SBOX[tmp];
      rcon = ygGfMul(rcon, 2);
    }
    w[i] = w[i - 16] ^ t0;
    w[i + 1] = w[i - 15] ^ t1;
    w[i + 2] = w[i - 14] ^ t2;
    w[i + 3] = w[i - 13] ^ t3;
  }
  return w;
}
const YG_M9 = new Uint8Array(256);
const YG_M11 = new Uint8Array(256);
const YG_M13 = new Uint8Array(256);
const YG_M14 = new Uint8Array(256);
(function () {
  for (let i = 0; i < 256; i++) {
    YG_M9[i] = ygGfMul(i, 9);
    YG_M11[i] = ygGfMul(i, 11);
    YG_M13[i] = ygGfMul(i, 13);
    YG_M14[i] = ygGfMul(i, 14);
  }
})();
const YG_A = new Uint8Array(16);
const YG_B = new Uint8Array(16);
function ygDecBlock(rk, src, so, dst, dOff) {
  const s = YG_A, t = YG_B;
  for (let i = 0; i < 16; i++) s[i] = src[so + i] ^ rk[160 + i];
  for (let round = 9; round >= 0; round--) {
    t.set(s);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) s[r + 4 * c] = YG_ISBOX[t[r + 4 * ((c - r + 4) & 3)]];
    }
    const k = round * 16;
    for (let i = 0; i < 16; i++) s[i] ^= rk[k + i];
    if (round > 0) {
      for (let c = 0; c < 4; c++) {
        const a0 = s[4 * c], a1 = s[4 * c + 1], a2 = s[4 * c + 2], a3 = s[4 * c + 3];
        t[4 * c] = YG_M14[a0] ^ YG_M11[a1] ^ YG_M13[a2] ^ YG_M9[a3];
        t[4 * c + 1] = YG_M9[a0] ^ YG_M14[a1] ^ YG_M11[a2] ^ YG_M13[a3];
        t[4 * c + 2] = YG_M13[a0] ^ YG_M9[a1] ^ YG_M14[a2] ^ YG_M11[a3];
        t[4 * c + 3] = YG_M11[a0] ^ YG_M13[a1] ^ YG_M9[a2] ^ YG_M14[a3];
      }
      s.set(t);
    }
  }
  for (let i = 0; i < 16; i++) dst[dOff + i] = s[i];
}
function ygAesCbcDec(key, iv, data) {
  const rk = ygExpandKey(key);
  const n = data.length - (data.length % 16);
  const out = new Uint8Array(n);
  let prev = iv;
  for (let off = 0; off < n; off += 16) {
    ygDecBlock(rk, data, off, out, off);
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
function aesDecrypt(dataB64) {
  let plain = '';
  if (typeof aesX === 'function') {
    try { plain = aesX('AES/CBC', false, String(dataB64), true, AES_KEY, AES_IV, false); } catch (e) { plain = ''; }
  }
  if (plain) return plain;
  try {
    const key = b64ToBytes(btoa(AES_KEY));
    const iv = b64ToBytes(btoa(AES_IV));
    return u8ToText(pkcs7Unpad(ygAesCbcDec(key, iv, b64ToBytes(dataB64))));
  } catch (e) {
    return '';
  }
}

function decodePortal(html) {
  const m = /Base64\.decode\(\s*["']([^"']+)["']\s*\)/.exec(html || '');
  if (!m) return '';
  try { return u8ToText(b64ToBytes(m[1])); } catch (e) { return ''; }
}

function parseLineAry(text) {
  const out = [];
  if (!text) return out;
  ['lineAry', 'backupLine'].forEach(function (name) {
    const m = new RegExp('var\\s+' + name + '\\s*=\\s*\\[([\\s\\S]*?)\\]').exec(text);
    if (!m) return;
    const re = /["']([^"']+)["']/g;
    let x;
    while ((x = re.exec(m[1]))) {
      const u = x[1].replace(/\\\//g, '/').replace(/\/+$/, '');
      if (/^https?:\/\//.test(u) && out.indexOf(u) < 0) out.push(u);
    }
  });
  return out;
}

export default class YGSpider extends Spider {
  constructor() {
    super();
    this.origin = '';
    this.originAt = 0;
    this._filters = null;
    this._filtersAt = 0;
  }

  async reqText(url, opt) {
    const r = await this.net.req(url, opt);
    if (!r) throw new Error('yg net empty');
    if (r.error) throw new Error('yg net ' + r.error);
    if (r.code && Number(r.code) !== 200) throw new Error('yg http ' + r.code);
    return toText(r.content);
  }

  async rawApi(origin, path, params) {
    const form = {};
    Object.keys(COMMON).forEach((k) => { form[k] = COMMON[k]; });
    Object.keys(params || {}).forEach((k) => {
      const v = params[k];
      if (v !== undefined && v !== null) form[k] = String(v);
    });
    const body = Object.keys(form)
      .map((k) => encodeURIComponent(k) + '=' + encodeURIComponent(form[k]))
      .join('&');
    const text = await this.reqText(origin + '/api.php' + path, {
      method: 'POST',
      headers: {
        'User-Agent': UA,
        'Content-Type': 'application/x-www-form-urlencoded',
        Accept: 'application/json',
        Referer: origin + '/',
        Origin: origin,
      },
      body: body,
      timeout: 15000,
    });
    let outer;
    try { outer = JSON.parse(text); } catch (e) { throw new Error('yg bad json ' + text.slice(0, 60)); }
    if (!outer || outer.errcode !== 0 || !outer.data) throw new Error('yg outer ' + (outer && outer.errcode));
    const plain = aesDecrypt(String(outer.data));
    if (!plain) throw new Error('yg decrypt empty');
    const obj = JSON.parse(plain);
    if (obj.status !== 1) throw new Error('yg api ' + (obj.msg || obj.status));
    return obj.data;
  }

  async ping(origin) {
    try {
      const d = await this.rawApi(origin, '/api/theater/exploreList', { page: 1, limit: 1 });
      return !!(d && Array.isArray(d.list));
    } catch (e) {
      return false;
    }
  }

  async discoverOrigin(force) {
    const now = Date.now();
    if (!force && this.origin && now - this.originAt < ORIGIN_TTL) return this.origin;
    if (!force) {
      let c = null;
      try { c = this.net.local.get(ORIGIN_KEY, null); } catch (e) {}
      if (c && c.origin && c.ts && now - c.ts < ORIGIN_TTL) {
        if (await this.ping(c.origin)) {
          this.origin = c.origin;
          this.originAt = now;
          return c.origin;
        }
      }
    }
    const cands = [];
    try {
      const html = await this.reqText(PORTAL, { headers: { 'User-Agent': UA }, timeout: 15000 });
      parseLineAry(decodePortal(html)).forEach((u) => { if (cands.indexOf(u) < 0) cands.push(u); });
    } catch (e) {}
    FALLBACK_ORIGINS.forEach((u) => { if (cands.indexOf(u) < 0) cands.push(u); });
    for (let i = 0; i < cands.length; i++) {
      const u = cands[i];
      if (await this.ping(u)) {
        this.origin = u;
        this.originAt = Date.now();
        try { this.net.local.set(ORIGIN_KEY, { origin: u, ts: this.originAt }); } catch (e) {}
        return u;
      }
    }
    throw new Error('yg no origin');
  }

  async api(path, params) {
    const origin = await this.discoverOrigin(false);
    try {
      return await this.rawApi(origin, path, params);
    } catch (e) {
      this.origin = '';
      this.originAt = 0;
      try { this.net.local.delete(ORIGIN_KEY); } catch (e2) {}
      const o2 = await this.discoverOrigin(true);
      return await this.rawApi(o2, path, params);
    }
  }

  parseItem(it) {
    const id = it && (it.video_id !== undefined ? it.video_id : it.id);
    const badge = it && it.badge ? (it.badge.text || '') : '';
    return {
      vod_id: String(id === undefined || id === null ? '' : id),
      vod_name: String((it && (it.title || it.name)) || '').trim(),
      vod_pic: (it && (it.cover || it.cover_img)) || '',
      vod_remarks: String((it && (it.serialize_status_text || badge || it.play_count_text)) || '').trim(),
    };
  }

  listResp(d, page) {
    const arr = (d && Array.isArray(d.list)) ? d.list : [];
    const total = Number(d && d.total) || arr.length;
    const limit = Number(d && d.limit) || LIMIT;
    return {
      list: arr.map((x) => this.parseItem(x)),
      page: page,
      pagecount: Math.max(1, Math.ceil(total / limit)),
    };
  }

  async exploreFilters() {
    try {
      const d = await this.api('/api/theater/exploreList', { page: 1, limit: 1 });
      const fs = (d && d.filters) || [];
      const arr = fs.filter((f) => f && f.key).map((f) => ({
        key: f.key,
        name: f.title || f.key,
        init: '',
        value: [{ n: '全部', v: '' }].concat((f.options || []).map((o) => ({ n: o.name, v: String(o.value) }))),
      }));
      if (arr.length) return arr;
    } catch (e) {}
    return FALLBACK_EXPLORE_FILTERS.map((f) => ({
      key: f.key,
      name: f.name,
      init: '',
      value: [{ n: '全部', v: '' }].concat(f.options.map((o) => ({ n: o.name, v: String(o.value) }))),
    }));
  }

  async filtersOf() {
    const now = Date.now();
    if (this._filters && now - this._filtersAt < 30 * 60 * 1000) return this._filters;
    const out = {};
    out.explore = await this.exploreFilters();
    out.rank = RANK_FILTERS;
    out.urge = URGE_FILTERS;
    this._filters = out;
    this._filtersAt = now;
    return out;
  }

  async homeContent(filter) {
    const filters = await this.filtersOf();
    return { class: CATS, filters };
  }

  async categoryContent(tid, pg, filter, extend) {
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const ext = extend || {};
    if (tid === 'home') {
      const d = await this.api('/api/home/homePage', {});
      const seen = {};
      const arr = [];
      const push = (it) => {
        if (!it) return;
        const id = String(it.video_id !== undefined ? it.video_id : it.id);
        if (!id || seen[id]) return;
        seen[id] = 1;
        arr.push(it);
      };
      ((d && d.top_list) || []).forEach(push);
      (((d && d.modules) || {}).list || []).forEach((m) => (m.items || []).forEach(push));
      return { list: arr.map((x) => this.parseItem(x)), page: 1, pagecount: 1 };
    }
    if (tid === 'original') {
      const d = await this.api('/api/theater/originalList', { page: page, limit: LIMIT });
      return this.listResp(d, page);
    }
    if (tid === 'explore') {
      const params = { page: page, limit: LIMIT };
      ['theme', 'setting', 'background', 'time', 'recommend'].forEach((k) => {
        const v = ext[k];
        if (v !== undefined && v !== null && String(v) !== '') params[k] = String(v);
      });
      const d = await this.api('/api/theater/exploreList', params);
      return this.listResp(d, page);
    }
    if (tid === 'rank') {
      const d = await this.api('/api/theater/videoRank', { page: page, limit: LIMIT, rank: ext.rank || 'week' });
      return this.listResp(d, page);
    }
    if (tid === 'urge') {
      const d = await this.api('/api/urge/rank', { page: page, limit: LIMIT, period: ext.period || 'week' });
      return this.listResp(d, page);
    }
    return { list: [], page: page, pagecount: 1 };
  }

  async detailContent(ids) {
    const id = Array.isArray(ids) ? ids[0] : ids;
    const d = await this.api('/api/playlet/detail', { video_id: id });
    const eps = (d && d.episodes) || [];
    const vid = String((d && d.video_id) || id);
    const playUrl = eps.map((ep, i) => {
      const name = String(ep.title || ('第' + (ep.sort || (i + 1)) + '集')).replace(/[$#]/g, ' ');
      return name + '$' + vid + '|' + ep.id;
    }).join('#');
    const tags = (d && d.tags) || [];
    return {
      list: [{
        vod_id: vid,
        vod_name: String((d && d.title) || '').trim(),
        vod_pic: (d && d.cover) || '',
        vod_content: String((d && d.description) || '') + (tags.length ? '\n标签：' + tags.join(' / ') : ''),
        vod_remarks: String((d && d.serialize_status_text) || '').trim(),
        vod_play_from: '野果',
        vod_play_url: playUrl,
      }],
    };
  }

  async playerContent(flag, id, vipFlags) {
    const parts = String(id).split('|');
    const vid = parts[0];
    const epId = parts[1];
    const d = await this.api('/api/playlet/play', { video_id: vid, episode_id: epId });
    let url = (d && d.video_url) || '';
    if (!url && d && Array.isArray(d.video_lines) && d.video_lines.length) url = d.video_lines[0].url || '';
    if (!url) return { parse: 0, url: '' };
    return {
      parse: 0,
      url: url,
      header: { 'User-Agent': UA },
      format: /\.mp4(\?|$)/i.test(url) ? 'video/mp4' : 'application/x-mpegURL',
    };
  }

  async searchContent(key, quick, pg) {
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const d = await this.api('/api/search/result', { keyword: key, page: page, limit: LIMIT });
    return this.listResp(d, page);
  }

  isVideoFormat(url) {
    return /\.(m3u8|mp4)(\?|$)/i.test(String(url || ''));
  }
}
