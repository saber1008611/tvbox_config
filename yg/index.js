'use strict';
// ============================================================
// 野果短剧 · 猫源（CatVod / CatPawOpen Node 源协议）
//   加载方式：宿主下载 index.js + 校验 index.js.md5，用内置 Node 起进程，
//   调用 start(config)。
//   对外接口：GET /config → {video:{sites:[...]}}
//             POST /spider/yg/3/{init,home,category,detail,play,search}
//   站点协议：发布页 https://ygdj35.com/（Base64 门户含 lineAry / backupLine），
//             POST {origin}/api.php<path>，form 公共参数，响应 data 为
//             AES-128-CBC(base64) 密文（key=2acf7e91e9864673 iv=1c29882d3ddfcfd6）。
//             全部请求设备侧直连，不经 worker / 中转。
// ============================================================
const http = require('node:http');
const https = require('node:https');
const crypto = require('node:crypto');

const UA =
  'Mozilla/5.0 (Linux; Android 12; Pixel 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36';
const PORTAL = 'https://ygdj35.com/';
const FALLBACK_ORIGINS = ['https://www.yeguodj.com'];
const AES_KEY = '2acf7e91e9864673';
const AES_IV = '1c29882d3ddfcfd6';
const LIMIT = 20;
const ORIGIN_TTL = 10 * 60 * 1000;
const SITE_KEY = 'yg';
const SITE_TYPE = 3;
const PREFIX = '/spider/' + SITE_KEY + '/' + SITE_TYPE;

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
  ['home', '推荐'],
  ['original', '野果原创'],
  ['explore', '探索分类'],
  ['rank', '排行榜'],
  ['urge', '催更榜'],
];

const FALLBACK_EXPLORE_FILTERS = [
  { key: 'theme', title: '主题', options: [
    { value: 7, name: '野果原创' }, { value: 8, name: '真人短剧' }, { value: 9, name: '魔改漫剧' }, { value: 10, name: '网红改编' },
    { value: 11, name: 'PMV裸舞' }, { value: 47, name: '成人综艺' }, { value: 50, name: '精品里番' }, { value: 54, name: '3D同人' } ] },
  { key: 'setting', title: '设定', options: [
    { value: 23, name: '禁忌伦理' }, { value: 24, name: '职场反差' }, { value: 25, name: '改造调教' }, { value: 26, name: '出轨绿帽' },
    { value: 27, name: '高H剧情' }, { value: 28, name: '后宫多人' }, { value: 29, name: '逆袭系统' } ] },
  { key: 'background', title: '背景', options: [
    { value: 39, name: '校园' }, { value: 40, name: '都市' }, { value: 41, name: '年代' }, { value: 43, name: '古代' },
    { value: 44, name: '玄幻' }, { value: 45, name: '末世' }, { value: 46, name: '灵异' } ] },
  { key: 'time', title: '时间', options: [
    { value: 1, name: '7天内' }, { value: 2, name: '14天内' }, { value: 3, name: '30天内' }, { value: 4, name: '90天内' } ] },
  { key: 'recommend', title: '推荐', options: [
    { value: 1, name: '最新' }, { value: 2, name: '最热' } ] },
];

let originCache = { origin: '', ts: 0 };
let filtersCache = { data: null, ts: 0 };

// ---------- HTTP ----------
function request(url, opt) {
  const o = opt || {};
  const u = new URL(url);
  const mod = u.protocol === 'http:' ? http : https;
  return new Promise(function (resolve, reject) {
    const headers = Object.assign(
      {
        'User-Agent': UA,
        Accept: '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9',
      },
      o.headers || {}
    );
    const req = mod.request(
      {
        protocol: u.protocol,
        hostname: u.hostname,
        port: u.port || (u.protocol === 'http:' ? 80 : 443),
        path: u.pathname + u.search,
        method: o.method || 'GET',
        headers: headers,
        rejectUnauthorized: false,
        timeout: o.timeout || 15000,
      },
      function (res) {
        const chunks = [];
        res.on('data', function (c) { chunks.push(c); });
        res.on('end', function () {
          const buf = Buffer.concat(chunks);
          resolve({
            code: res.statusCode || 0,
            headers: res.headers || {},
            text: buf.toString('utf8'),
            buffer: buf,
          });
        });
      }
    );
    req.on('timeout', function () { req.destroy(new Error('timeout ' + url)); });
    req.on('error', reject);
    req.end(o.body || undefined);
  });
}

// ---------- 解密 ----------
function aesDecrypt(dataB64) {
  try {
    const d = crypto.createDecipheriv('aes-128-cbc', Buffer.from(AES_KEY, 'utf8'), Buffer.from(AES_IV, 'utf8'));
    return Buffer.concat([d.update(Buffer.from(String(dataB64), 'base64')), d.final()]).toString('utf8');
  } catch (e) {
    return '';
  }
}

function decodePortal(html) {
  const m = /Base64\.decode\(\s*["']([^"']+)["']\s*\)/.exec(html || '');
  if (!m) return '';
  try {
    return Buffer.from(m[1].replace(/\s+/g, ''), 'base64').toString('utf8');
  } catch (e) {
    return '';
  }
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

// ---------- 站点接口 ----------
async function rawApi(origin, path, params) {
  const form = Object.assign({}, COMMON);
  Object.keys(params || {}).forEach(function (k) {
    const v = params[k];
    if (v !== undefined && v !== null) form[k] = String(v);
  });
  const body = Object.keys(form)
    .map(function (k) { return encodeURIComponent(k) + '=' + encodeURIComponent(form[k]); })
    .join('&');
  const r = await request(origin + '/api.php' + path, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
      Accept: 'application/json',
      Referer: origin + '/',
      Origin: origin,
    },
    body: body,
  });
  if (!r.code || r.code !== 200) throw new Error('yg http ' + r.code + ' ' + (r.text || '').slice(0, 60));
  let outer;
  try { outer = JSON.parse(r.text); } catch (e) { throw new Error('yg bad json ' + (r.text || '').slice(0, 60)); }
  if (!outer || outer.errcode !== 0 || !outer.data) throw new Error('yg outer ' + (outer && outer.errcode));
  const plain = aesDecrypt(outer.data);
  if (!plain) throw new Error('yg decrypt empty');
  const obj = JSON.parse(plain);
  if (obj.status !== 1) throw new Error('yg api ' + (obj.msg || obj.status));
  return obj.data;
}

async function ping(origin) {
  try {
    const d = await rawApi(origin, '/api/theater/exploreList', { page: 1, limit: 1 });
    return !!(d && Array.isArray(d.list));
  } catch (e) {
    return false;
  }
}

async function discoverOrigin(force) {
  const now = Date.now();
  if (!force && originCache.origin && now - originCache.ts < ORIGIN_TTL) return originCache.origin;
  const cands = [];
  try {
    const r = await request(PORTAL, { timeout: 15000 });
    if (r.code === 200) parseLineAry(decodePortal(r.text)).forEach(function (u) { if (cands.indexOf(u) < 0) cands.push(u); });
  } catch (e) {
    console.error('[yg] portal fail ' + (e && e.message));
  }
  FALLBACK_ORIGINS.forEach(function (u) { if (cands.indexOf(u) < 0) cands.push(u); });
  for (let i = 0; i < cands.length; i++) {
    const u = cands[i];
    if (await ping(u)) {
      originCache = { origin: u, ts: Date.now() };
      console.log('[yg] origin = ' + u);
      return u;
    }
  }
  throw new Error('yg no origin');
}

async function api(path, params) {
  const origin = await discoverOrigin(false);
  try {
    return await rawApi(origin, path, params);
  } catch (e) {
    console.error('[yg] api ' + path + ' fail: ' + (e && e.message) + ' → rediscover');
    originCache = { origin: '', ts: 0 };
    const o2 = await discoverOrigin(true);
    return await rawApi(o2, path, params);
  }
}

function parseItem(it) {
  const id = it && (it.video_id !== undefined ? it.video_id : it.id);
  const badge = it && it.badge ? (it.badge.text || '') : '';
  return {
    vod_id: String(id === undefined || id === null ? '' : id),
    vod_name: String((it && (it.title || it.name)) || '').trim(),
    vod_pic: (it && (it.cover || it.cover_img)) || '',
    vod_remarks: String((it && (it.serialize_status_text || badge || it.play_count_text)) || '').trim(),
  };
}

function listResp(d, page) {
  const arr = (d && Array.isArray(d.list)) ? d.list : [];
  const total = Number(d && d.total) || arr.length;
  const limit = Number(d && d.limit) || LIMIT;
  return {
    list: arr.map(parseItem),
    page: page,
    pagecount: Math.max(1, Math.ceil(total / limit)),
    total: total,
  };
}

async function exploreFilters() {
  try {
    const d = await api('/api/theater/exploreList', { page: 1, limit: 1 });
    const fs = (d && d.filters) || [];
    const arr = fs.filter(function (f) { return f && f.key; }).map(function (f) {
      return {
        key: f.key,
        name: f.title || f.key,
        init: '',
        value: [{ n: '全部', v: '' }].concat((f.options || []).map(function (o) { return { n: o.name, v: String(o.value) }; })),
      };
    });
    if (arr.length) return arr;
  } catch (e) {
    console.error('[yg] exploreFilters fail ' + (e && e.message));
  }
  return FALLBACK_EXPLORE_FILTERS.map(function (f) {
    return {
      key: f.key,
      name: f.title,
      init: '',
      value: [{ n: '全部', v: '' }].concat(f.options.map(function (o) { return { n: o.name, v: String(o.value) }; })),
    };
  });
}

async function allFilters() {
  const now = Date.now();
  if (filtersCache.data && now - filtersCache.ts < 30 * 60 * 1000) return filtersCache.data;
  const out = {
    explore: await exploreFilters(),
    rank: [{ key: 'rank', name: '榜单', init: 'week', value: [
      { n: '周榜', v: 'week' }, { n: '月榜', v: 'month' } ] }],
    urge: [{ key: 'period', name: '周期', init: 'week', value: [
      { n: '今日', v: 'today' }, { n: '近7天', v: 'week' }, { n: '总计', v: 'all' } ] }],
  };
  filtersCache = { data: out, ts: now };
  return out;
}

async function apiInit() {
  return {};
}

async function apiHome() {
  return {
    class: CATS.map(function (c) { return { type_id: c[0], type_name: c[1] }; }),
    filters: await allFilters(),
  };
}

async function apiCategory(body) {
  const tid = String(body.id || body.tid || '');
  let page = parseInt(body.page || body.pg || '1', 10);
  if (!page || page < 1) page = 1;
  const ext = body.extend || body.filters || {};

  if (tid === 'home') {
    const d = await api('/api/home/homePage', {});
    const seen = {};
    const arr = [];
    const push = function (it) {
      if (!it) return;
      const id = String(it.video_id !== undefined ? it.video_id : it.id);
      if (!id || seen[id]) return;
      seen[id] = 1;
      arr.push(it);
    };
    ((d && d.top_list) || []).forEach(push);
    (((d && d.modules) || {}).list || []).forEach(function (m) { (m.items || []).forEach(push); });
    return { list: arr.map(parseItem), page: 1, pagecount: 1, total: arr.length };
  }
  if (tid === 'original') {
    return listResp(await api('/api/theater/originalList', { page: page, limit: LIMIT }), page);
  }
  if (tid === 'explore') {
    const params = { page: page, limit: LIMIT };
    ['theme', 'setting', 'background', 'time', 'recommend'].forEach(function (k) {
      const v = ext[k];
      if (v !== undefined && v !== null && String(v) !== '') params[k] = String(v);
    });
    return listResp(await api('/api/theater/exploreList', params), page);
  }
  if (tid === 'rank') {
    return listResp(await api('/api/theater/videoRank', { page: page, limit: LIMIT, rank: ext.rank || 'week' }), page);
  }
  if (tid === 'urge') {
    return listResp(await api('/api/urge/rank', { page: page, limit: LIMIT, period: ext.period || 'week' }), page);
  }
  return { page: page, pagecount: 1, total: 0, list: [] };
}

async function apiDetail(body) {
  let ids = body.ids || body.id || [];
  if (!Array.isArray(ids)) ids = [ids];
  const out = [];
  for (let i = 0; i < ids.length; i++) {
    const id = String(ids[i] || '');
    if (!id) continue;
    const d = await api('/api/playlet/detail', { video_id: id });
    const eps = (d && d.episodes) || [];
    const vid = String((d && d.video_id) || id);
    const playUrl = eps.map(function (ep, i2) {
      const name = String(ep.title || ('第' + (ep.sort || (i2 + 1)) + '集')).replace(/[$#]/g, ' ');
      return name + '$' + vid + '|' + ep.id;
    }).join('#');
    const tags = (d && d.tags) || [];
    out.push({
      vod_id: vid,
      vod_name: String((d && d.title) || '').trim(),
      vod_pic: (d && d.cover) || '',
      vod_content: String((d && d.description) || '') + (tags.length ? '\n标签：' + tags.join(' / ') : ''),
      vod_remarks: String((d && d.serialize_status_text) || '').trim(),
      vod_play_from: '野果',
      vod_play_url: playUrl,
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
      format: /\.mp4(\?|$)/i.test(id) ? 'video/mp4' : 'application/x-mpegURL',
    };
  }
  const parts = id.split('|');
  const vid = parts[0];
  const epId = parts[1];
  const d = await api('/api/playlet/play', { video_id: vid, episode_id: epId });
  let url = (d && d.video_url) || '';
  if (!url && d && Array.isArray(d.video_lines) && d.video_lines.length) url = d.video_lines[0].url || '';
  if (!url) return { parse: 0, url: '', msg: '野果：未取到播放地址' };
  return {
    parse: 0,
    url: url,
    header: { 'User-Agent': UA },
    format: /\.mp4(\?|$)/i.test(url) ? 'video/mp4' : 'application/x-mpegURL',
  };
}

async function apiSearch(body) {
  const key = String(body.wd || body.key || body.keyword || '');
  let page = parseInt(body.page || body.pg || '1', 10);
  if (!page || page < 1) page = 1;
  if (!key) return { page: page, pagecount: 0, total: 0, list: [] };
  const d = await api('/api/search/result', { keyword: key, page: page, limit: LIMIT });
  return listResp(d, page);
}

// ---------- 路由 ----------
function siteConfig() {
  return {
    key: 'csp_' + SITE_KEY,
    name: '野果短剧',
    type: SITE_TYPE,
    api: PREFIX,
    searchable: 1,
    quickSearch: 1,
    filterable: 1,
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
    console.error('[yg] ' + route + ' ERR ' + (e && (e.stack || e.message)));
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
  if (cfg && cfg.yg && cfg.yg.base) {
    console.log('[yg] base override = ' + cfg.yg.base);
  }
  server = http.createServer(function (req, res) {
    handler(req, res).catch(function (e) {
      console.error('[yg] fatal ' + (e && e.stack));
      try { send(res, 500, { error: String(e) }); } catch (x) {}
    });
  });
  await new Promise(function (resolve) {
    server.listen(port || 9989, '127.0.0.1', resolve);
  });
  const addr = server.address();
  console.log('[yg] listening on http://127.0.0.1:' + addr.port + PREFIX);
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
