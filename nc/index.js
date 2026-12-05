'use strict';
// ============================================================
// 嫩草 nc18 · 猫源（CatVod / CatPawOpen Node 源协议）
//   加载方式：宿主下载 index.js + 校验 index.js.md5，用内置 Node 起进程，
//   调用 start(config)；宿主注入 globalThis.catServerFactory / catDartServerPort。
//   对外接口：GET /config → {video:{sites:[...]}}
//             POST /spider/nc/3/{init,home,category,detail,play,search}
//   站点不是 MacCMS：静态 HTML（FFCMS 风格），裸 IP 非标端口 30100，只能设备直连。
//     列表  /Html/<cat>/                第 1 页
//           /Html/<cat>/index_<n>.html   第 n 页（实测 index-N.html 会回落首页）
//     详情  /Html/player/play-<id>-0-1.html
//     播放  页面内联 getPlayUrl('https://d.9xxav.com/<path>.mp4')
//           → https://<np 播放域>/<path>.mp4.m3u8（HLS，需探活选域）
//   封面  getPicUrl('/....webp') → 图床域（实测 niuniuxbvdfwd.com 存活）
// ============================================================
const http = require('node:http');
const https = require('node:https');

const UA = 'okhttp/3.15';
const BROWSER_UA =
  'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36';
const BASE = 'https://198.2.225.121:30100';
const PIC_HOST = 'https://niuniuxbvdfwd.com';
const SITE_KEY = 'nc';
const SITE_TYPE = 3;
const PREFIX = '/spider/' + SITE_KEY + '/' + SITE_TYPE;

// 播放域候选（站点 /js/player/v.js 的 players + peak_players，2026-12-05 抓取）。
// 站点轮换域名，硬编码单域会失效：依次探活，取第一个可达的，缓存 30 分钟。
const PLAY_HOSTS = [
  'npbymfyyrcgf.com', 'npaynfuwngpc.com', 'npzutjxbfqnt.com', 'npgafstmpkgt.com',
  'npfgrbqenctg.com', 'npuryjqerhxc.com', 'nptnguyztgrb.com', 'npvpkfbbseje.com',
  'npmfxdxjmdyh.com', 'npdrnxfpazfk.com',
  'npvshkstfjfv.com', 'nptdyvxznmjw.com',
];
const HOST_TTL = 30 * 60 * 1000;
let playHostCache = { host: '', ts: 0 };

const CATES = [
  ['2', '国产精品'], ['94', '中文字幕'], ['1', '女优'], ['91', '网红'],
  ['90', '少妇'], ['87', '美腿'], ['62', '欧美'], ['109', '三级'],
  ['114', '情欲'], ['113', '重口'], ['64', '漫画'], ['101', '动漫'],
];

// ---------- HTTP ----------
function request(url, opt) {
  const o = opt || {};
  const u = new URL(url);
  const mod = u.protocol === 'http:' ? http : https;
  return new Promise(function (resolve, reject) {
    const req = mod.request(
      {
        protocol: u.protocol,
        hostname: u.hostname,
        port: u.port || (u.protocol === 'http:' ? 80 : 443),
        path: u.pathname + u.search,
        method: o.method || 'GET',
        headers: Object.assign(
          {
            'User-Agent': o.ua || UA,
            Accept: '*/*',
            'Accept-Language': 'zh-CN,zh;q=0.9',
          },
          o.referer ? { Referer: o.referer } : {}
        ),
        rejectUnauthorized: false,
        timeout: o.timeout || 15000,
      },
      function (res) {
        const chunks = [];
        res.on('data', function (c) { chunks.push(c); });
        res.on('end', function () {
          resolve({
            code: res.statusCode || 0,
            headers: res.headers || {},
            text: Buffer.concat(chunks).toString('utf8'),
            buffer: Buffer.concat(chunks),
          });
        });
      }
    );
    req.on('timeout', function () { req.destroy(new Error('timeout ' + url)); });
    req.on('error', reject);
    req.end(o.body || undefined);
  });
}

async function getText(url, o) {
  try {
    const r = await request(url, o);
    return r.text || '';
  } catch (e) {
    console.error('[nc] GET fail ' + url + ' : ' + (e && e.message));
    return '';
  }
}

// ---------- 解析 ----------
function absImg(p) {
  const s = String(p || '').trim();
  if (!s) return '';
  if (/^https?:\/\//i.test(s)) return s;
  return PIC_HOST + (s.charAt(0) === '/' ? '' : '/') + s;
}

function pickCard(block) {
  const id = (block.match(/play-(\d+)-0-1\.html/) || [])[1] || '';
  if (!id) return null;
  const name =
    (block.match(/class="mytle"[^>]*>([^<]+)</) || [])[1] ||
    (block.match(/<a[^>]*title="([^"]+)"/) || [])[1] ||
    '';
  const pic = absImg((block.match(/getPicUrl\("([^"]+)"\)/) || [])[1]);
  return {
    vod_id: id,
    vod_name: String(name).replace(/&nbsp;?/gi, ' ').replace(/\s+/g, ' ').trim(),
    vod_pic: pic,
    vod_remarks: '',
  };
}

function parseList(html) {
  const out = [];
  const seen = {};
  // 卡片块长度实测 850~1000 字符（带 lazy 图的页更长），窗口给 3000 足够且不会跨卡
  const re = /<a[^>]*?href="\/Html\/player\/play-(\d+)-0-1\.html"[^>]*>([\s\S]{0,3000}?)<\/a>/g;
  let m;
  while ((m = re.exec(html)) !== null) {
    if (seen[m[1]]) continue;
    const c = pickCard(m[0]);
    if (c && c.vod_name) {
      seen[m[1]] = 1;
      out.push(c);
    }
  }
  return out;
}

async function pickPlayHost() {
  const now = Date.now();
  if (playHostCache.host && now - playHostCache.ts < HOST_TTL) return playHostCache.host;
  for (let i = 0; i < PLAY_HOSTS.length; i++) {
    const h = PLAY_HOSTS[i];
    try {
      const r = await request('https://' + h + '/', {
        ua: BROWSER_UA,
        referer: BASE + '/',
        timeout: 8000,
      });
      // 403 也算可达（域名解析 + TLS 通，仅根路径被拒）
      if (r.code === 200 || r.code === 403) {
        playHostCache = { host: h, ts: now };
        console.log('[nc] playHost = ' + h + ' code=' + r.code);
        return h;
      }
    } catch (e) {
      console.log('[nc] playHost dead: ' + h + ' ' + (e && e.message));
    }
  }
  return playHostCache.host || PLAY_HOSTS[0];
}

function toPlayUrl(raw, host) {
  if (!raw) return '';
  const path = raw.replace(/^https?:\/\/[^/]+\//, '');
  return 'https://' + host + '/' + path + '.m3u8';
}

// ---------- 站点接口 ----------
async function apiInit() {
  return {};
}

async function apiHome() {
  return {
    class: CATES.map(function (c) {
      return { type_id: c[0], type_name: c[1] };
    }),
  };
}

async function apiCategory(body) {
  const tid = String(body.id || body.tid || '');
  let pg = parseInt(body.page || body.pg || '1', 10);
  if (!pg || pg < 1) pg = 1;
  // 站点真实分页是 index-<n>.html（index_<n>.html / ?page=n 都回落第 1 页）
  const url = BASE + '/Html/' + tid + '/' + (pg > 1 ? 'index-' + pg + '.html' : '');
  const html = await getText(url, { referer: BASE + '/' });
  const list = html ? parseList(html) : [];
  console.log('[nc] category tid=' + tid + ' pg=' + pg + ' len=' + html.length + ' items=' + list.length);
  return { page: pg, pagecount: 9999, total: list.length, list: list };
}

async function apiDetail(body) {
  let ids = body.ids || body.id || [];
  if (!Array.isArray(ids)) ids = [ids];
  const out = [];
  for (let i = 0; i < ids.length; i++) {
    const id = String(ids[i] || '');
    if (!id) continue;
    const html = await getText(BASE + '/Html/player/play-' + id + '-0-1.html', { referer: BASE + '/' });
    const name = ((html.match(/<h1 class="videotle"[^>]*>([^<]+)</) || [])[1] || '嫩草 ' + id).trim();
    const pic = absImg((html.match(/img_url\s*=\s*getPicUrl\('([^']+)'\)/) || [])[1]);
    const raw = (html.match(/https:\/\/d\.9xxav\.com\/[^"'\s]*?\.(?:mp4|m3u8)/) || [])[0] || '';
    const host = await pickPlayHost();
    const playUrl = toPlayUrl(raw, host);
    out.push({
      vod_id: id,
      vod_name: name,
      vod_pic: pic,
      vod_content: '',
      vod_play_from: '嫩草',
      vod_play_url: '播放$' + (playUrl || id),
    });
  }
  return { list: out };
}

async function apiPlay(body) {
  const id = String(body.id || '');
  if (/^https?:\/\//i.test(id)) {
    return {
      parse: 0,
      url: id,
      header: { 'User-Agent': UA },
      format: /\.mp4$/i.test(id) ? 'video/mp4' : 'application/x-mpegURL',
    };
  }
  const html = await getText(BASE + '/Html/player/play-' + id + '-0-1.html', { referer: BASE + '/' });
  const raw = (html.match(/https:\/\/d\.9xxav\.com\/[^"'\s]*?\.(?:mp4|m3u8)/) || [])[0] || '';
  if (!raw) return { parse: 0, url: '', msg: '嫩草：未取到播放地址' };
  const host = await pickPlayHost();
  const url = toPlayUrl(raw, host);
  return {
    parse: 0,
    url: url,
    header: { 'User-Agent': UA },
    format: 'application/x-mpegURL',
  };
}

async function apiSearch() {
  // 站点无网页搜索（/sou/ 等全部回落首页）
  return { page: 1, pagecount: 0, total: 0, list: [] };
}

// ---------- 路由 ----------
function siteConfig() {
  return {
    key: 'csp_' + SITE_KEY,
    name: '嫩草',
    type: SITE_TYPE,
    api: PREFIX,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    ext: '',
  };
}

function send(res, code, obj) {
  const body = Buffer.from(typeof obj === 'string' ? obj : JSON.stringify(obj), 'utf8');
  res.writeHead(code, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': body.length,
  });
  res.end(body);
}

function readBody(req) {
  return new Promise(function (resolve) {
    const chunks = [];
    req.on('data', function (c) { chunks.push(c); });
    req.on('end', function () {
      const raw = Buffer.concat(chunks).toString('utf8');
      if (!raw) return resolve({});
      try {
        resolve(JSON.parse(raw));
      } catch (e) {
        resolve({});
      }
    });
  });
}

async function handler(req, res) {
  const path = (req.url || '').split('?')[0];
  if (req.method === 'GET' && (path === '/config' || path === '/')) {
    return send(res, 200, {
      video: { sites: [siteConfig()] },
      read: { sites: [] },
      comic: { sites: [] },
      music: { sites: [] },
      pan: { sites: [] },
    });
  }
  if (req.method === 'GET' && path === '/check') return send(res, 200, { run: true });
  if (!path.startsWith(PREFIX + '/')) return send(res, 404, { error: 'not found' });

  const route = path.slice(PREFIX.length + 1);
  const body = req.method === 'POST' ? await readBody(req) : {};
  try {
    let out;
    if (route === 'init') out = await apiInit(body);
    else if (route === 'home') out = await apiHome(body);
    else if (route === 'category') out = await apiCategory(body);
    else if (route === 'detail') out = await apiDetail(body);
    else if (route === 'play') out = await apiPlay(body);
    else if (route === 'search') out = await apiSearch(body);
    else return send(res, 404, { error: 'no route ' + route });
    return send(res, 200, out);
  } catch (e) {
    console.error('[nc] ' + route + ' ERR ' + (e && (e.stack || e.message)));
    return send(res, 500, { error: String((e && e.message) || e) });
  }
}

// ---------- 生命周期（宿主调用） ----------
let server = null;

async function start(config) {
  const cfg = config || {};
  const port = Number(
    process.env.DEV_HTTP_PORT || process.env.PORT || process.env.CATPAW_PORT || 0
  );
  if (cfg && cfg.nc && cfg.nc.base) {
    // 允许通过 index.config.js 覆盖站点基址
    console.log('[nc] base override = ' + cfg.nc.base);
  }
  server = http.createServer(function (req, res) {
    handler(req, res).catch(function (e) {
      console.error('[nc] fatal ' + (e && e.stack));
      try { send(res, 500, { error: String(e) }); } catch (x) {}
    });
  });
  await new Promise(function (resolve) {
    server.listen(port || 9989, '127.0.0.1', resolve);
  });
  const addr = server.address();
  console.log('[nc] listening on http://127.0.0.1:' + addr.port + PREFIX);
}

async function stop() {
  if (!server) return;
  const s = server;
  server = null;
  await new Promise(function (resolve) {
    try { s.close(resolve); } catch (e) { resolve(); }
  });
}

module.exports = { start: start, stop: stop };
module.exports.default = module.exports;
