// 秒播 QuickJS 爬虫（FongMi 影視TV type 3）+ WebView 嗅探
//
// 背景（2026-12-04 实测）：列表/详情/封面(.txt XOR 解密)网页端全通；播放页 player_aaaa.url
// 是裸 32 位 hex hash（from=bkplayer，不在 player_list → Parse 空），hash→m3u8 的换源逻辑在
// 秒播 app 原生层，网页端无 JS 可循。=> 用 WebView 嗅探：详情给播放页 URL + parse:1 +
// click 触发站点 JS 走壳跳转，isVideoFormat 嗅探 m3u8/mp4 请求直接播放。
//
// 列表/封面逻辑与 bfa_mb.js 一致（已线上验证）：
//   壳页 var str='<双 base64>' → 双层 base64 → 真实页面
//   卡片 a[href=/index.php/vod/detail/id/<id>.html] + img[src=<chisha>.txt] + <p>名</p>
//   封面 .txt = base64(XOR(raw, MB_ENC_KEY='OzoTeoS7D>6Y^@z39JmD'))
import { Spider, md5X } from 'catvod';

const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36';
const B = 'https://edge-us1.8k.delivery';
const MB_ENC_KEY = 'OzoTeoS7D>6Y^@z39JmD';
const WORKER = 'https://tvboxsaber.dpdns.org';

function b64url(s) {
  s = String(s).replace(/\s+/g, '').replace(/-/g, '+').replace(/_/g, '/');
  while (s.length % 4) s += '=';
  return s;
}

function b64urlEncode2(s) {
  return btoa(String(s)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function b64dec(s) {
  // atob 出 latin1 字符串；把 UTF-8 字节还原成真实文本（同 uu.js xorDec 手法）
  const bin = atob(b64url(s));
  const bytes = [];
  for (let i = 0; i < bin.length; i++) bytes.push(bin.charCodeAt(i) & 0xff);
  try { return new TextDecoder('utf-8').decode(new Uint8Array(bytes)); }
  catch (e) {
    let out = '', i = 0;
    while (i < bytes.length) {
      const b = bytes[i];
      if (b < 0x80) { out += String.fromCharCode(b); i += 1; }
      else if (b < 0xe0) { out += String.fromCharCode(((b & 0x1f) << 6) | (bytes[i + 1] & 0x3f)); i += 2; }
      else if (b < 0xf0) { out += String.fromCharCode(((b & 0x0f) << 12) | ((bytes[i + 1] & 0x3f) << 6) | (bytes[i + 2] & 0x3f)); i += 3; }
      else {
        const cp = ((b & 0x07) << 18) | ((bytes[i + 1] & 0x3f) << 12) | ((bytes[i + 2] & 0x3f) << 6) | (bytes[i + 3] & 0x3f);
        out += String.fromCharCode(0xd800 + ((cp - 0x10000) >> 10), 0xdc00 + ((cp - 0x10000) & 0x3ff));
        i += 4;
      }
    }
    return out;
  }
}

// 壳页解包：var str = '<双 base64>'（等号两侧有空格）→ 逐层 base64 直到出现 html 标记
function unwrap(html) {
  const m = String(html || '').match(/var str\s*=\s*['"]([^'"]+)['"]/);
  if (!m) return String(html || '');
  let cur = m[1];
  for (let i = 0; i < 5; i++) {
    if (/<!DOCTYPE|<!doctype|<html/i.test(cur)) return cur;
    try {
      const nxt = b64dec(cur);
      if (!nxt || nxt.length < 100) break;
      cur = nxt;
    } catch (e) { break; }
  }
  return cur;
}

function abs(base, u) {
  const s = String(u || '').trim();
  if (/^https?:\/\//i.test(s)) return s;
  return base.replace(/\/+$/, '') + (s.charAt(0) === '/' ? '' : '/') + s;
}

// 封面 .txt → XOR 解密 JPEG（供真机图片；QuickJS 侧不做二进制 → 走 proxy）
function htmlUnescape(s) {
  return String(s || '')
    .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").trim();
}

const CATES = [
  ['7', 'AV解说'], ['8', '萝莉少女'], ['3', '黑料吃瓜'], ['4', '厂牌原创'], ['5', '国产精选'],
  ['6', '明星换脸'], ['10', '大奶聚集'], ['11', '网红福利'], ['12', '良家熟女'], ['17', '综艺'],
  ['28', '国产大片'], ['31', '欧美劲爆'], ['34', '三级伦理'], ['35', '探花约炮'], ['69', 'AI短剧'],
];

function toText(content) {
  if (typeof content === 'string') return content;
  try {
    let arr = content;
    if (typeof arr === 'string') arr = arr.split(',').map(Number);
    if (arr instanceof ArrayBuffer) arr = new Uint8Array(arr);
    if (Array.isArray(arr) || ArrayBuffer.isView(arr)) {
      const u8 = arr instanceof Uint8Array ? arr : new Uint8Array(arr);
      return new TextDecoder('utf-8').decode(u8);
    }
    return String(arr);
  } catch (e) { return String(content); }
}
export default class MBSpider extends Spider {
  init(ext) {}

  homeContent(filter) {
    return {
      class: CATES.map(([id, name]) => ({ type_id: id, type_name: name })),
    };
  }

  homeVideoContent() { return { list: [] }; }

  async fetchPage(url, referer) {
    // 站点有间歇 WAF（随机回 318 字节 alert 壳 / var str=' '），重试 2 次
    let last = '';
    for (let i = 0; i < 3; i++) {
      try {
        const r = await this.net.req(url, { headers: { 'User-Agent': UA, Referer: referer || B + '/' }, buffer: 1 });
        const t = toText(r.content);
        console.log('[mb.js] code=' + r.code + ' len=' + t.length + ' head=' + t.slice(0, 120).replace(/\s+/g, ' '));
        if (t.length > 2000 && /var str|vod|<html/i.test(t)) return t;
        last = t;
      } catch (e) {}
      await new Promise((res) => setTimeout(res, 1200));
    }
    return last.length > 2000 ? last : '';
  }

  parseCards(html, base) {
    const list = [];
    const seen = {};
    const re = /<a[^>]*?href="(\/index\.php\/vod\/detail\/id\/(\d+)\.html)"[^>]*>([\s\S]{0,900}?)<\/a>/g;
    let m;
    while ((m = re.exec(html)) !== null) {
      const id = m[2];
      if (seen[id]) continue;
      const blk = m[3];
      const name = (blk.match(/<p[^>]*>([^<]+)<\/p>/) || [])[1] ||
                   (blk.match(/title="([^"]+)"/) || [])[1] || '';
      const pic = (blk.match(/<img[^>]*?src="(https?:\/\/[^"]+?\.txt)"/) || [])[1] || '';
      if (name.trim()) {
        seen[id] = 1;
        list.push({
          vod_id: id,
          vod_name: htmlUnescape(name),
          vod_pic: pic ? WORKER + '/mbpic?u=' + b64urlEncode2(abs(base, pic)) : '',
          vod_remarks: '',
        });
      }
    }
    return list;
  }

  async categoryContent(tid, pg, filter, extend) {
    const page = Math.max(1, parseInt(pg || '1', 10) || 1);
    let list = [];
    try {
      // 站点分页：/index.php/vod/type/id/<tid>.html（首页 tid=1 走 /）
      const url = (tid === '1' && page === 1)
        ? B + '/'
        : B + '/index.php/vod/type/id/' + tid + (page > 1 ? '/page/' + page + '.html' : '.html');
      const raw = await this.fetchPage(url);
      const unw = unwrap(raw);
      console.log('[mb.js] cat raw=' + raw.length + ' unw=' + unw.length + ' head=' + unw.slice(0, 80).replace(/\s+/g, ' '));
      list = this.parseCards(unw, B);
      console.log('[mb.js] cards=' + list.length);
    } catch (e) {}
    return { list, page, pagecount: 9999 };
  }

  async detailContent(ids) {
    const id = String((ids && ids[0]) || '').replace(/[^0-9]/g, '') || String(ids && ids[0]);
    const out = [];
    let title = '';
    let pic = '';
    try {
      const dh = unwrap(await this.fetchPage(B + '/index.php/vod/detail/id/' + id + '.html'));
      const tm = dh.match(/<title>([^<]+?)(?:详情介绍|<\/title>)/);
      if (tm) title = htmlUnescape(tm[1]);
      const dm = dh.match(/src="(https?:\/\/[^"]+?\.txt)"/);
      if (dm) pic = WORKER + '/mbpic?u=' + b64urlEncode2(abs(B, dm[1]));
    } catch (e) {}
    // 播放链：播放页壳解开后 player_aaaa.url=<md5> → iframe chisha.ouuoou.cn/play1a5w1/index.php?url=<md5>
    // → 页内 api.php?mpd=<md5b> 返回签名 m3u8（移动云 eos 直链，24h 有效）
    let playUrl = '';
    try {
      const ph = unwrap(await this.fetchPage(B + '/index.php/vod/play/id/' + id + '/sid/1/nid/1.html'));
      const am = ph.match(/var player_aaaa=\{[\s\S]*?\}<\/script>/);
      if (am) {
        const pa = am[0];
        const urlm = pa.match(/"url"\s*:\s*"((?:[^"\\]|\\.)*)"/);
        const rawUrl = urlm ? urlm[1].replace(/\\\//g, '/') : '';
        console.log('[mb.js] detail url=' + rawUrl.slice(0, 90));
        if (/^[0-9a-f]{32}$/.test(rawUrl)) {
          // bkplayer 链：mpd 令牌一次性，预取即废；只存 md5，playerContent 播放时现取
          playUrl = 'mbmd5:' + rawUrl;
        } else if (/^https?:\/\//.test(rawUrl)) {
          // mgtv 等直链 —— chisha.pplom.cn 拒手机 IP，一律经 worker 透传代理
          playUrl = WORKER + '/mbprox?u=' + b64urlEncode2(rawUrl);
        } else {
          playUrl = ''; // 空壳，无播放数据
        }
      } else {
        console.log('[mb.js] detail no player_aaaa, len=' + ph.length + ' head=' + ph.slice(0, 120).replace(/\s+/g, ' '));
      }
    } catch (e) {
      console.log('[mb.js] detail ERR ' + (e && e.message));
    }
    out.push({
      vod_id: id,
      vod_name: title || ('秒播 ' + id),
      vod_pic: pic,
      vod_content: '',
      vod_play_from: playUrl ? '秒播' : '嗅探',
      vod_play_url: '第1集$' + (playUrl || B + '/index.php/vod/play/id/' + id + '/sid/1/nid/1.html'),
    });
    return { list: out };
  }

  async playerContent(flag, id, vipFlags) {
    const u = String(id || '');
    const HDR = { 'User-Agent': UA, Referer: B + '/' };
    // 详情预存 md5：播放瞬间现场换新鲜 mpd（令牌一次性，预取即废）
    if (u.startsWith('mbmd5:')) {
      const md5v = u.slice(6);
      if (!md5v) {
        console.log('[mb.js] no play data, fallback sniff');
        return { parse: 1, url: u, header: HDR };
      }
      try {
        const r1 = await this.net.req('https://chisha.ouuoou.cn/play1a5w1/index.php?url=' + md5v, { headers: HDR, buffer: 1 });
        const p1 = toText(r1.content);
        const mm = p1.match(/api\.php\?mpd=([0-9a-f]{32})/);
        console.log('[mb.js] play iframe=' + r1.code + ' mpd=' + (mm ? mm[1] : 'none'));
        if (mm) {
          const r2 = await this.net.req('https://chisha.ouuoou.cn/play1a5w1/api.php?mpd=' + mm[1],
            { headers: { 'User-Agent': UA, Referer: 'https://chisha.ouuoou.cn/play1a5w1/index.php?url=' + md5v }, buffer: 1 });
          const t2 = toText(r2.content);
          console.log('[mb.js] play mpd=' + r2.code + ' len=' + t2.length + ' head=' + t2.slice(0, 7));
          if (r2.code === 200 && t2.startsWith('#EXTM3U')) {
            return { parse: 0, url: WORKER + '/mbprox?u=' + b64urlEncode2('https://chisha.ouuoou.cn/play1a5w1/api.php?mpd=' + mm[1]), header: { 'User-Agent': UA }, format: 'application/x-mpegURL' };
          }
        }
      } catch (e) {
        console.log('[mb.js] play ERR ' + (e && e.message));
      }
      return { parse: 0, url: '', header: HDR, format: 'application/x-mpegURL' };
    }
    if (/\.m3u8(\?|$)/i.test(u) || /api\.php\?mpd=/i.test(u)) {
      return { parse: 0, url: u, header: HDR, format: 'application/x-mpegURL' };
    }
    return { parse: 1, url: u, header: HDR };
  }

  isVideoFormat(url) {
    // 嗅探过滤：只要媒体流请求；排除图片/字体/统计/广告
    const u = String(url || '');
    if (/\.(txt|png|jpe?g|gif|webp|svg|ico|css|js|html?)(\?|$)/i.test(u)) return false;
    if (/byteimg|alicdn|s90i\.faiusr|unipus|zastatic|bcebos|ouuoou\.cn\/dpz|hm\.baidu|cnzz|umeng/i.test(u)) return false;
    return /\.(m3u8|mp4|flv)(\?|$)/i.test(u) || /m3u8|\/video\/|\.ts(\?|$)/i.test(u);
  }

  manualVideoCheck() { return true; }

  async searchContent(key, quick) { return { list: [] }; }
}
