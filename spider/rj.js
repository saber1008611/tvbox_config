// 热播影视 QuickJS 爬虫（FongMi 影视TV / BieCuiLe type 3，api: "./spider/rj.js"）
// 来源：潇洒 APP 源 csp_AppRJ 逆向重做。ext {"url":"http://v.rbotv.cn"}
// 协议（2026-12-09 从 xiaosa spider.jar 的 AppRJ.smali 反编译 + 线上实测）：
//   sign = md5(KEY + timestamp)，timestamp = 当前秒；UA = okhttp-okgo/jeasonlzy
//   **必须 POST**（GET 一律 405 "not found"），参数走 form body
//   /v3/type/top_type    {timestamp,sign}                      -> 分类
//   /v3/home/type_search {timestamp,sign,type_id,page,limit}   -> 列表
//   /v3/home/search      {timestamp,sign,keyword,page,limit}   -> 搜索（参数是 keyword，不是 wd）
//   /v3/home/vod_details {timestamp,sign,vod_id}               -> 详情 + vod_play_list
// 播放：vod_play_list 里 flag=bf/ff/lz 的 urls[].url 已是明文 m3u8；
//   flag=nby 是 "NBY-XMYAES..." 加密令牌（需 api.nbyjson.top 解析服务），这里跳过该线路，
//   兜底用 vod_black_play_url（也是明文 m3u8）。
// 全部请求都在设备侧完成，不依赖任何中转 / worker。
import { Spider } from 'catvod';

const BASE = 'http://v.rbotv.cn';
const KEY = '7gp0bnd2sr85ydii2j32pcypscoc4w6c7g5spl';
const UA = 'okhttp-okgo/jeasonlzy';
const LIMIT = 12;

const FALLBACK_CATS = [
  ['10', '内地'], ['1', '电影'], ['11', '动漫'], ['13', '综艺'], ['2', '韩剧'],
  ['7', '泰剧'], ['8', '港剧'], ['9', '日剧'], ['12', '美剧'], ['14', '台剧'],
];

// ---- md5（自带实现，已与 Node crypto 逐例比对 5/5；不依赖运行时导出的 md5X）----
function md5(s) {
  const rotl = (x, n) => ((x << n) | (x >>> (32 - n))) >>> 0;
  const add = (a, b) => (a + b) >>> 0;
  const bytes = [];
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c < 0x80) bytes.push(c);
    else if (c < 0x800) bytes.push(0xc0 | (c >> 6), 0x80 | (c & 63));
    else bytes.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  const bitLen = bytes.length * 8;
  bytes.push(0x80);
  while (bytes.length % 64 !== 56) bytes.push(0);
  for (let i = 0; i < 8; i++) bytes.push((bitLen / Math.pow(2, 8 * i)) & 0xff);
  const K = [];
  for (let i = 0; i < 64; i++) K.push(Math.floor(Math.abs(Math.sin(i + 1)) * Math.pow(2, 32)) >>> 0);
  const S = [7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 5, 9, 14, 20, 5, 9, 14, 20,
    5, 9, 14, 20, 5, 9, 14, 20, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
    6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21];
  let a0 = 0x67452301, b0 = 0xefcdab89, c0 = 0x98badcfe, d0 = 0x10325476;
  for (let off = 0; off < bytes.length; off += 64) {
    const M = [];
    for (let i = 0; i < 16; i++) M.push((bytes[off + i * 4] | (bytes[off + i * 4 + 1] << 8) | (bytes[off + i * 4 + 2] << 16) | (bytes[off + i * 4 + 3] << 24)) >>> 0);
    let A = a0, B = b0, C = c0, D = d0;
    for (let i = 0; i < 64; i++) {
      let F, g;
      if (i < 16) { F = (B & C) | (~B & D); g = i; }
      else if (i < 32) { F = (D & B) | (~D & C); g = (5 * i + 1) % 16; }
      else if (i < 48) { F = B ^ C ^ D; g = (3 * i + 5) % 16; }
      else { F = C ^ (B | ~D); g = (7 * i) % 16; }
      const tmp = D; D = C; C = B;
      B = add(B, rotl(add(add(A, F), add(K[i], M[g])), S[i]));
      A = tmp;
    }
    a0 = add(a0, A); b0 = add(b0, B); c0 = add(c0, C); d0 = add(d0, D);
  }
  const hex = (n) => { let o = ''; for (let i = 0; i < 4; i++) o += ('0' + ((n >>> (i * 8)) & 0xff).toString(16)).slice(-2); return o; };
  return hex(a0) + hex(b0) + hex(c0) + hex(d0);
}

function signed() {
  const ts = String(Math.floor(Date.now() / 1000));
  return { timestamp: ts, sign: md5(KEY + ts) };
}

function toText(content) {
  if (content === null || content === undefined) return '';
  if (typeof content === 'string') return content;
  try {
    const arr = content instanceof Array ? new Uint8Array(content) : content;
    return new TextDecoder('utf-8').decode(arr);
  } catch (e) {
    return String(content);
  }
}

// POST form；优先 net.post，运行时没有就退回 net.req({method:'POST'})
async function post(net, path, params) {
  const s = signed();
  const form = { timestamp: s.timestamp, sign: s.sign };
  Object.keys(params || {}).forEach((k) => {
    const v = params[k];
    if (v !== undefined && v !== null && v !== '') form[k] = String(v);
  });
  const body = Object.keys(form)
    .map((k) => encodeURIComponent(k) + '=' + encodeURIComponent(form[k]))
    .join('&');
  const opt = {
    headers: {
      'User-Agent': UA,
      'Content-Type': 'application/x-www-form-urlencoded',
      Referer: BASE + '/',
    },
    buffer: 1,
  };
  let r;
  if (typeof net.post === 'function') {
    try {
      r = await net.post(BASE + path, body, opt);
    } catch (e) {
      console.log('[rj.js] net.post fail ' + (e && e.message || e) + ' → fallback net.req');
    }
  }
  if (!r) r = await net.req(BASE + path, Object.assign({ method: 'POST', body }, opt));
  const text = toText(r && r.content);
  if (r && r.code && r.code !== 200) throw new Error('rj ' + path + ' http ' + r.code + ' ' + text.slice(0, 60));
  return text;
}

function parseList(text) {
  const j = JSON.parse(text);
  const arr = (j && j.data && j.data.list) || [];
  return arr.map((it) => ({
    vod_id: String(it.vod_id),
    vod_name: String(it.vod_name || '').trim(),
    vod_pic: it.vod_pic || '',
    vod_remarks: String(it.vod_remarks || it.vod_blurb || '').trim(),
  }));
}

export default class RJSpider extends Spider {
  constructor() {
    super();
    this.cats = null;
    this.catsAt = 0;
  }

  async catsOf() {
    const now = Date.now();
    if (this.cats && now - this.catsAt < 6 * 60 * 60 * 1000) return this.cats;
    try {
      const j = JSON.parse(await post(this.net, '/v3/type/top_type', {}));
      const arr = (j && j.data && j.data.list) || [];
      const out = arr.filter((c) => c && c.type_id !== undefined && c.type_name)
        .map((c) => [String(c.type_id), String(c.type_name)]);
      if (out.length) {
        this.cats = out;
        this.catsAt = now;
        return out;
      }
    } catch (e) {
      console.log('[rj.js] cats ERR ' + (e && e.message || e));
    }
    return this.cats || FALLBACK_CATS;
  }

  async homeContent(filter) {
    const cats = await this.catsOf();
    return {
      class: cats.map((c) => ({ type_id: c[0], type_name: c[1] })),
      filters: {},
    };
  }

  async categoryContent(tid, pg, filter, extend) {
    const page = pg || 1;
    try {
      const text = await post(this.net, '/v3/home/type_search', {
        type_id: tid || (FALLBACK_CATS[0][0]),
        page,
        limit: LIMIT,
      });
      const list = parseList(text);
      return {
        page,
        pagecount: list.length >= LIMIT ? page + 1 : page,
        limit: LIMIT,
        total: list.length ? page * LIMIT + 1 : 0,
        list,
      };
    } catch (e) {
      console.log('[rj.js] categoryContent ERR ' + (e && e.message || e));
      return { page, pagecount: page, limit: LIMIT, total: 0, list: [] };
    }
  }

  async detailContent(ids) {
    const out = [];
    const arr = String(ids || '').split(',');
    for (let i = 0; i < arr.length && i < 3; i++) {
      const id = arr[i].trim();
      if (!id) continue;
      try {
        const j = JSON.parse(await post(this.net, '/v3/home/vod_details', { vod_id: id }));
        const d = (j && j.data) || {};
        const groups = [];
        for (const pl of d.vod_play_list || []) {
          const eps = (pl.urls || []).filter((u) => u && /^https?:\/\//i.test(String(u.url || '')));
          if (!eps.length) continue; // NBY 加密线路直接跳过
          groups.push({
            name: String(pl.name || pl.flag || '线路').trim(),
            eps: eps.map((u, k) => (String(u.name || '').trim() || String(k + 1)) + '$' + u.url),
          });
        }
        if (!groups.length && d.vod_black_play_url) {
          groups.push({ name: '默认', eps: ['第1集$' + d.vod_black_play_url] });
        }
        out.push({
          vod_id: String(d.vod_id || id),
          vod_name: String(d.vod_name || '').trim(),
          vod_pic: d.vod_pic || d.vod_pic_thumb || '',
          vod_remarks: String(d.vod_remarks || '').trim(),
          vod_year: String(d.vod_year || '').trim(),
          vod_area: String(d.vod_area || '').trim(),
          vod_actor: String(d.vod_actor || '').trim(),
          vod_director: String(d.vod_director || '').trim(),
          vod_content: String(d.vod_content || d.vod_blurb || '').trim(),
          vod_play_from: groups.map((g) => g.name).join('$$$'),
          vod_play_url: groups.map((g) => g.eps.join('#')).join('$$$'),
        });
      } catch (e) {
        console.log('[rj.js] detail ERR ' + id + ' ' + (e && e.message || e));
        out.push({ vod_id: id, vod_name: '热播 ' + id, vod_pic: '', vod_play_from: '热播', vod_play_url: '第1集$err' });
      }
    }
    return { list: out };
  }

  async playerContent(flag, id, vipFlags) {
    const u = String(id || '');
    if (/^https?:\/\//i.test(u)) {
      return {
        parse: 0,
        url: u,
        header: { 'User-Agent': UA },
        format: /\.mp4(\?|$)/i.test(u) ? 'video/mp4' : 'application/x-mpegURL',
      };
    }
    if (u.indexOf('NBY-') === 0) return { parse: 0, url: '', msg: '热播：该线路为加密令牌，请换线路' };
    return { parse: 0, url: u, header: { 'User-Agent': UA }, msg: '热播：未取到播放地址' };
  }

  async searchContent(key, quick) {
    try {
      const text = await post(this.net, '/v3/home/search', { keyword: key, page: 1, limit: LIMIT });
      return { list: parseList(text) };
    } catch (e) {
      console.log('[rj.js] search ERR ' + (e && e.message || e));
      return { list: [] };
    }
  }

  isVideoFormat(url) {
    return /\.(mp4|m3u8)(\?|$)/i.test(String(url));
  }

  manualVideoCheck() {
    return false;
  }
}
