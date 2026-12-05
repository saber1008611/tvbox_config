// 嫩草 QuickJS 爬虫（FongMi 影視TV type 3, api: "./spider/nc.js"）
// 逻辑全部实测：列表 /Html/<id>/ 14 卡片；封面在 <script> getPicUrl("/...mp4.webp")；
// 封面域实测仅 https://niuniuxbvdfwd.com 存活；播放 https://d.9xxav.com/<path>.mp4 裸直链。
// 不做搜索（站点无可用搜索接口）。
import { Spider, md5X } from 'catvod';

const UA = 'okhttp/3.15';
const BASE = 'https://198.2.225.121:30100';
const PIC = 'https://niuniuxbvdfwd.com';
// 播放域候选（来源：站点 /js/player/v.js 的 players + peak_players 数组，2026-12-05 抓取）。
// 站点轮换域名，硬编码单域会失效；playerContent 依次探活取第一个通的，并缓存。
const PLAY_HOSTS = [
  'npbymfyyrcgf.com', 'npaynfuwngpc.com', 'npzutjxbfqnt.com', 'npgafstmpkgt.com',
  'npfgrbqenctg.com', 'npuryjqerhxc.com', 'nptnguyztgrb.com', 'npvpkfbbseje.com',
  'npmfxdxjmdyh.com', 'npdrnxfpazfk.com',
  'npvshkstfjfv.com', 'nptdyvxznmjw.com', // peak 域（夜间高概率）
];
let playHostCache = { host: '', ts: 0 };
const HOST_TTL = 30 * 60 * 1000; // 探活结果缓存 30 分钟

async function pickPlayHost(net) {
  const now = Date.now();
  if (playHostCache.host && now - playHostCache.ts < HOST_TTL) return playHostCache.host;
  for (const h of PLAY_HOSTS) {
    try {
      // 请求一个真实存在的 m3u8 片段路径形态：用根路径带 Referer + 浏览器 UA 探测
      const r = await net.req('https://' + h + '/', {
        headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36', Referer: 'https://198.2.225.121:30100/' },
      });
      if (r && (r.code === 200 || r.code === 403)) { // 403 也算可达（域名解析+TLS 通，仅根路径被拒）
        playHostCache = { host: h, ts: now };
        console.log('[nc.js] playHost picked: ' + h + ' code=' + r.code);
        return h;
      }
    } catch (e) { console.log('[nc.js] playHost dead: ' + h + ' ' + (e && e.message || e)); }
  }
  return playHostCache.host || PLAY_HOSTS[0]; // 全挂时退回首选，宁可报错也不空转
}

const CATES = [
  ['2', '国产精品'], ['94', '中文字幕'], ['1', '女优'], ['91', '网红'],
  ['90', '少妇'], ['87', '美腿'], ['62', '欧美'], ['109', '三级'],
  ['114', '情欲'], ['113', '重口'], ['64', '漫画'], ['101', '动漫'],
];

function absImg(p) {
  const s = String(p || '').trim();
  if (!s) return '';
  if (/^https?:\/\//i.test(s)) return s;
  return PIC + (s.charAt(0) === '/' ? '' : '/') + s;
}

// buffer:1 时 content 是字节数组（"60,33,68..."）→ 手动 UTF-8 解码
function toText(content) {
  if (typeof content === 'string') return content;
  try {
    let arr = content;
    if (typeof arr === 'string') arr = arr.split(',').map(Number);
    if (arr instanceof ArrayBuffer) arr = new Uint8Array(arr);
    if (Array.isArray(arr) || ArrayBuffer.isView(arr)) {
      const u8 = arr instanceof Uint8Array ? arr : new Uint8Array(arr);
      const dec = new TextDecoder('utf-8');
      return dec.decode(u8);
    }
    return String(arr);
  } catch (e) { return String(content); }
}

function pickCard(block) {
  const id = (block.match(/play-(\d+)-0-1\.html/) || [])[1] || '';
  if (!id) return null;
  const name = (block.match(/class="mytle"[^>]*>([^<]+)</) || [])[1] ||
               (block.match(/<a[^>]*title="([^"]+)"/) || [])[1] || '';
  const pic = absImg((block.match(/getPicUrl\("([^"]+)"\)/) || [])[1]);
  return { vod_id: id, vod_name: name.trim(), vod_pic: pic, vod_remarks: '' };
}

export default class NCSpider extends Spider {
  init(ext) {}

  homeContent(filter) {
    return {
      class: CATES.map(([id, name]) => ({ type_id: id, type_name: name })),
    };
  }

  homeVideoContent() {
    return { list: [] };
  }

  async categoryContent(tid, pg, filter, extend) {
    const page = Math.max(1, parseInt(pg || '1', 10) || 1);
    let list = [];
    try {
      const url = BASE + '/Html/' + tid + '/' + (page > 1 ? 'index-' + page + '.html' : '');
      const r = await this.net.req(url, { headers: { 'User-Agent': UA }, buffer: 1 });
      const html = toText(r.content);
      console.log('[nc.js] code=' + r.code + ' len=' + html.length + ' head=' + html.slice(0, 150).replace(/\s+/g, ' '));
      // 卡片：a[href=play-<id>-0-1.html] ... 3000 字符窗口（第 2 页起 a-span 993 字符，900 会漏）
      const re = /<a[^>]*?href="\/Html\/player\/play-(\d+)-0-1\.html"[^>]*>([\s\S]{0,3000}?)<\/a>/g;
      let m;
      const seen = {};
      while ((m = re.exec(html)) !== null) {
        const id = m[1];
        if (seen[id]) continue;
        const c = pickCard(m[0]);
        if (c && c.vod_name) { seen[id] = 1; list.push(c); }
      }
    } catch (e) { console.log('[nc.js] categoryContent ERR ' + (e && e.message || e)); }
    return { list, page, pagecount: 9999 };
  }

  async detailContent(ids) {
    const id = String((ids && ids[0]) || '');
    const out = [];
    try {
      const url = BASE + '/Html/player/play-' + id + '-0-1.html';
      const r = await this.net.req(url, { headers: { 'User-Agent': UA }, buffer: 1 });
      const html = toText(r.content);
      const name = ((html.match(/<h1 class="videotle"[^>]*>([^<]+)</) || [])[1] || ('嫩草 ' + id)).trim();
      const pic = absImg((html.match(/img_url\s*=\s*getPicUrl\('([^']+)'\)/) || [])[1]);
      const m3u8orMp4 = (html.match(/https:\/\/d\.9xxav\.com\/[^"'\s]*?\.(?:mp4|m3u8)/) || [])[0] || '';
      // 播放域改写：d.9xxav.com 手机/PC 均超时，改候选播放域 m3u8（探活选活域）
      const host = await pickPlayHost(this.net);
      const playUrl = m3u8orMp4 ? m3u8orMp4.replace('https://d.9xxav.com/', 'https://' + host + '/') + '.m3u8' : '';
      out.push({
        vod_id: id,
        vod_name: name,
        vod_pic: pic,
        vod_content: '',
        vod_play_from: '嫩草',
        vod_play_url: '播放$' + (playUrl || 'play-' + id),
      });
    } catch (e) {
      out.push({ vod_id: id, vod_name: '嫩草 ' + id, vod_pic: '', vod_play_from: '嫩草', vod_play_url: '播放$err' });
    }
    return { list: out };
  }

  async playerContent(flag, id, vipFlags) {
    // id 即播放页 id；detail 已给出直链，但 TVBox 点击选集后走这里换真地址。
    if (/^https?:\/\//i.test(id)) {
      return {
        parse: 0,
        url: id,
        header: { 'User-Agent': UA },
        format: /\.(mp4)$/i.test(id) ? 'video/mp4' : 'application/x-mpegURL',
      };
    }
    let url = '';
    try {
      const r = await this.net.req(BASE + '/Html/player/play-' + id + '-0-1.html',
        { headers: { 'User-Agent': UA }, buffer: 1 });
      const html = toText(r.content);
      // 页面 JS：d.9xxav.com/<path>.mp4 → 播放域/<path>.mp4.m3u8（d.9xxav 直连封大陆）；
      // 播放域从候选列表探活选取（站点轮换域名，站点 /js/player/v.js 的 players 数组）
      const raw = (html.match(/https:\/\/d\.9xxav\.com\/[^"'\s]*?\.(?:mp4|m3u8)/) || [])[0] || '';
      if (raw) {
        const host = await pickPlayHost(this.net);
        url = raw.replace('https://d.9xxav.com/', 'https://' + host + '/') + '.m3u8';
      }
    } catch (e) {}
    if (!url) return { parse: 0, url: '', msg: '嫩草：未取到播放地址' };
    return {
      parse: 0,
      url,
      header: { 'User-Agent': UA },
      format: /\.mp4$/i.test(url) ? 'video/mp4' : 'application/x-mpegURL',
    };
  }

  async searchContent(key, quick) {
    return { list: [] };
  }

  isVideoFormat(url) { return /\.(mp4|m3u8)(\?|$)/i.test(String(url)); }
  manualVideoCheck() { return false; }
}
