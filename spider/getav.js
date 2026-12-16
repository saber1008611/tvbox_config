// GetAV —— FongMi TVBox QuickJS（type 3）独立蜘蛛
// 直连 getav.net，不经过 cf-relay / 代理；列表、搜索、详情、播放均走官方 API。
// 分类来自站点：最新、热门、无码、有码、中文字幕、4K、高清。

import {Spider} from "catvod";

let NET = null;
let HOST = "";

const UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1";
const HOSTS = ["https://getav.net", "https://getav.me", "https://getav.live", "https://getav.co", "https://getav.top"];
const REQ_MS = 4000;
const PAGE_LIMIT = 24;
const NO_RESULT_ID = "__getav_no_result__";
const NO_RESULT_TEXT = "getav没有这个资源";

const CATS = [
  {id: "latest", name: "最新", cat: "latest", sort: "latest"},
  {id: "hot", name: "热门", cat: "latest", sort: "popular"},
  {id: "uncensored", name: "无码", cat: "uncensored", sort: "latest"},
  {id: "censored", name: "有码", cat: "censored", sort: "latest"},
  {id: "subtitle", name: "中文字幕", cat: "subtitle", sort: "latest"},
  {id: "4k", name: "4K", cat: "4k", sort: "latest"},
  {id: "hd", name: "高清", cat: "hd", sort: "latest"}
];
const SORT_FILTER = {
  key: "sort",
  name: "排序",
  value: [
    {n: "最新", v: "latest"},
    {n: "最热", v: "popular"},
    {n: "最多喜欢", v: "likes"},
    {n: "最长", v: "duration"}
  ]
};

function ensureHost(spider) {
  if (spider && spider.net) NET = spider.net;
}
function trim(s, n) { s = String(s == null ? "" : s); return s.length > n ? s.slice(0, n) : s; }
function decodeEntities(s) {
  return String(s == null ? "" : s)
    .replace(/&amp;/gi, "&")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">");
}
function parseJsonText(data) {
  if (data && typeof data === "object") return data;
  let text = typeof data === "string" ? data : "";
  const pre = text.match(/<pre[^>]*>([\s\S]*?)<\/pre>/i);
  if (pre) text = pre[1];
  text = decodeEntities(text).trim();
  try { return JSON.parse(text); } catch (_) {}
  const at = text.indexOf("{");
  if (at > 0) { try { return JSON.parse(text.slice(at).trim()); } catch (_) {} }
  return null;
}
function qs(params) {
  return Object.keys(params).filter(k => params[k] !== undefined && params[k] !== null && params[k] !== "")
    .map(k => encodeURIComponent(k) + "=" + encodeURIComponent(params[k])).join("&");
}

async function apiGet(path, ms) {
  if (!NET) throw new Error("网络未初始化");
  const hosts = [];
  if (HOST) hosts.push(HOST);
  for (const h of HOSTS) if (hosts.indexOf(h) < 0) hosts.push(h);
  const timeout = ms || REQ_MS;
  const tasks = hosts.map(async (h) => {
    try {
      const res = await NET.req(h + path, {
        method: "GET",
        headers: {
          "User-Agent": UA,
          "Accept": "application/json, text/plain, */*",
          "Referer": h + "/zh"
        },
        timeout: timeout,
        callTimeout: timeout,
        cookie: false
      });
      if (!res || res.error) return null;
      const code = Number(res.code) || 0;
      const j = parseJsonText(res.content);
      if (code === 200 && j && j.success) return { h, j };
    } catch (e) {
      return null;
    }
    return null;
  });
  const first = await new Promise((resolve) => {
    let left = tasks.length;
    let done = false;
    if (!left) { resolve(null); return; }
    tasks.forEach((task) => {
      task.then((r) => {
        if (done) return;
        if (r && r.j) { done = true; resolve(r); return; }
        if (--left === 0) resolve(null);
      }).catch(() => {
        if (done) return;
        if (--left === 0) resolve(null);
      });
    });
  });
  if (first && first.j) { HOST = first.h; return first.j; }
  throw new Error("GetAV 请求失败：网络不可用（Cloudflare 拦截或超时）");
}

function coverOf(m) {
  let u = String((m && (m.localImg || m.img || m.posterUrl)) || "").trim();
  if (!u) return "";
  u = decodeEntities(u);
  if (u.indexOf("//") === 0) return "https:" + u;
  if (u.charAt(0) === "/") return "https://static.worldstatic.com" + u;
  return u;
}
function yearOf(s) {
  const m = String(s || "").match(/(\d{4})/);
  return m ? m[1] : "";
}
function fmtDuration(sec, formatted) {
  let s = String(formatted || "").replace(/\.\d+$/, "");
  if (s) return s;
  let n = Number(sec) || 0;
  if (!n) return "";
  const h = Math.floor(n / 3600), m = Math.floor((n % 3600) / 60), r = Math.floor(n % 60);
  return (h ? h + ":" : "") + String(m).padStart(2, "0") + ":" + String(r).padStart(2, "0");
}
function cardOf(m) {
  const y = yearOf(m && m.date);
  const dur = fmtDuration(m && m.videoLength, m && m.durationFormatted);
  const remarks = [y, dur].filter(Boolean).join(" · ");
  return {
    vod_id: String((m && m.id) || ""),
    vod_name: String((m && m.title) || (m && m.id) || ""),
    vod_pic: coverOf(m),
    vod_remarks: remarks,
    type_name: "GetAV"
  };
}
function resultOf(j, page, limit) {
  const d = (j && j.data) || {};
  const movies = Array.isArray(d.movies) ? d.movies : [];
  const cur = Number(d.page) || page || 1;
  const lim = Number(d.limit) || limit || PAGE_LIMIT;
  let pc = Number(d.totalPages) || 0;
  if (!pc && d.total) pc = Math.ceil(Number(d.total) / lim);
  if (!pc) pc = movies.length >= lim ? cur + 1 : cur;
  return { page: cur, pagecount: pc, limit: lim, list: movies.map(cardOf) };
}
function noResultCard(remarks) {
  return {
    vod_id: NO_RESULT_ID,
    vod_name: NO_RESULT_TEXT,
    vod_pic: "",
    vod_remarks: remarks || "未找到",
    type_name: "GetAV"
  };
}
function unavailableCard() {
  return {
    vod_id: "__getav_unavailable__",
    vod_name: "GetAV 当前网络不可用",
    vod_pic: "",
    vod_remarks: "Cloudflare 拦截或连接超时",
    type_name: "GetAV"
  };
}

function getavAbsStream(u) {
  u = decodeEntities(String(u || "").trim());
  if (!u) return "";
  if (u.indexOf("//") === 0) return "https:" + u;
  if (u.charAt(0) === "/") return "https://static.worldstatic.com" + u;
  return u;
}
function getavQRank(s) {
  const v = String(s || "").toLowerCase();
  if (v.indexOf("4k") >= 0 || v.indexOf("2160") >= 0) return 2160;
  const m = v.match(/(\d{3,4})p/);
  return m ? parseInt(m[1], 10) : 0;
}
function getavVer(s) {
  const v = String(s || "").toLowerCase();
  if (/(^|_)cn(_|$)/.test(v) || v.indexOf("cnsub") >= 0) return "中字";
  if (/(^|_)uc(_|$)/.test(v) || v.indexOf("uncensored") >= 0) return "流出";
  return "";
}
function getavLabel(rank, ver) {
  let s = "正片";
  if (rank) s += " · " + (rank >= 2160 ? "4K" : rank + "P");
  if (ver) s += " · " + ver;
  return s;
}
function getavTiers(data) {
  const all = [];
  for (const vs of (data.videoSources || [])) {
    const u = getavAbsStream(vs && vs.url);
    if (u) all.push({rank: getavQRank(vs.type), ver: getavVer(vs.type), pri: Number((vs && vs.priority) || 0), url: u});
  }
  if (data.localM3u8Path4k) all.push({rank: 2160, ver: "", pri: -1, url: getavAbsStream(data.localM3u8Path4k)});
  if (data.localM3u8Path) all.push({rank: 1080, ver: "", pri: -1, url: getavAbsStream(data.localM3u8Path)});
  if (data.localM3u8PathCn) all.push({rank: 1080, ver: "中字", pri: -1, url: getavAbsStream(data.localM3u8PathCn)});
  if (data.localM3u8PathUc) all.push({rank: 720, ver: "流出", pri: -1, url: getavAbsStream(data.localM3u8PathUc)});
  const byKey = {};
  for (const c of all) {
    if (!c.url) continue;
    const k = c.rank + "|" + c.ver;
    if (!byKey[k] || byKey[k].pri < c.pri) byKey[k] = c;
  }
  const tiers = Object.keys(byKey).map(k => byKey[k]).sort((a, b) => (b.rank - a.rank) || (b.pri - a.pri));
  for (const t of tiers) t.label = getavLabel(t.rank, t.ver);
  return tiers;
}
function getavM3u8Suffix(u) {
  u = String(u || "");
  if (/\.m3u8(?:[?#]|$)/i.test(u)) return u;
  const i = u.search(/[?#]/);
  const p = i < 0 ? u : u.slice(0, i), rest = i < 0 ? "" : u.slice(i);
  return (/\.txt$/i.test(p) ? p.replace(/\.txt$/i, ".m3u8") : p + ".m3u8") + rest;
}

const B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
function utf8Bytes(s) {
  const out = [];
  const str = String(s);
  for (let i = 0; i < str.length; i++) {
    let c = str.charCodeAt(i);
    if (c >= 0xD800 && c <= 0xDBFF && i + 1 < str.length) {
      const c2 = str.charCodeAt(i + 1);
      if (c2 >= 0xDC00 && c2 <= 0xDFFF) {
        c = 0x10000 + ((c - 0xD800) << 10) + (c2 - 0xDC00);
        i++;
      }
    }
    if (c < 0x80) out.push(c);
    else if (c < 0x800) out.push(0xC0 | (c >> 6), 0x80 | (c & 63));
    else if (c < 0x10000) out.push(0xE0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    else out.push(0xF0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  return new Uint8Array(out);
}
function utf8Text(bytes) {
  const b = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  let out = "";
  for (let i = 0; i < b.length;) {
    const c = b[i++];
    if (c < 0x80) out += String.fromCharCode(c);
    else if (c >= 0xC0 && c < 0xE0) out += String.fromCharCode(((c & 31) << 6) | (b[i++] & 63));
    else if (c >= 0xE0 && c < 0xF0) out += String.fromCharCode(((c & 15) << 12) | ((b[i++] & 63) << 6) | (b[i++] & 63));
    else {
      let cp = ((c & 7) << 18) | ((b[i++] & 63) << 12) | ((b[i++] & 63) << 6) | (b[i++] & 63);
      cp -= 0x10000;
      out += String.fromCharCode(0xD800 + (cp >> 10), 0xDC00 + (cp & 1023));
    }
  }
  return out;
}
function b64uEncodeBytes(bytes) {
  let out = "";
  for (let i = 0; i < bytes.length; i += 3) {
    const n = ((bytes[i] || 0) << 16) | ((bytes[i + 1] || 0) << 8) | (bytes[i + 2] || 0);
    out += B64[(n >> 18) & 63] + B64[(n >> 12) & 63];
    if (i + 1 < bytes.length) out += B64[(n >> 6) & 63];
    if (i + 2 < bytes.length) out += B64[n & 63];
  }
  return out;
}
function b64uDecodeBytes(s) {
  const str = String(s || "").replace(/=+$/, "");
  const out = [];
  for (let i = 0; i < str.length; i += 4) {
    const a = B64.indexOf(str[i]), b = B64.indexOf(str[i + 1]);
    const c = i + 2 < str.length ? B64.indexOf(str[i + 2]) : -1;
    const d = i + 3 < str.length ? B64.indexOf(str[i + 3]) : -1;
    if (a < 0 || b < 0) continue;
    const n = (a << 18) | (b << 12) | ((c < 0 ? 0 : c) << 6) | (d < 0 ? 0 : d);
    out.push((n >> 16) & 255);
    if (c >= 0) out.push((n >> 8) & 255);
    if (d >= 0) out.push(n & 255);
  }
  return new Uint8Array(out);
}
function encodeRef(obj) { return b64uEncodeBytes(utf8Bytes(JSON.stringify(obj))); }
function decodeRef(s) {
  try { return JSON.parse(utf8Text(b64uDecodeBytes(s))); } catch (_) { return null; }
}
function cleanLabel(s) {
  return String(s == null ? "" : s).replace(/[\r\n]+/g, " ").replace(/\$/g, "＄").replace(/#/g, "＃").trim();
}

function buildDetail(d) {
  const tiers = getavTiers(d);
  const mags = (Array.isArray(d.magnets) ? d.magnets : []).filter(x => x && x.link);
  const groups = [];
  const urls = [];
  if (tiers.length) {
    groups.push("GetAV");
    urls.push(tiers.map(t => cleanLabel(t.label) + "$" + encodeRef({u: t.url})).join("#"));
  }
  if (mags.length) {
    groups.push("磁力");
    urls.push(mags.map((x, i) => cleanLabel((x.title || "磁力") + (x.size ? " · " + x.size : "") + " #" + (i + 1)) + "$" + encodeRef({m: x.link})).join("#"));
  }
  const lines = [];
  const id = String(d.id || "");
  const date = String(d.date || "").slice(0, 10);
  const dur = fmtDuration(d.videoLength, d.durationFormatted);
  if (id) lines.push("番号：" + id);
  if (date) lines.push("发行：" + date);
  if (dur) lines.push("时长：" + dur);
  if (d.rating) lines.push("评分：" + d.rating);
  if (d.director && d.director.name) lines.push("导演：" + d.director.name);
  if (Array.isArray(d.stars) && d.stars.length) {
    lines.push("演员：" + d.stars.map(x => x && x.name).filter(Boolean).join("、"));
  }
  if (Array.isArray(d.genres) && d.genres.length) {
    lines.push("分类：" + d.genres.map(x => x && x.name).filter(Boolean).join("、"));
  }
  const desc = String(d.description || d.plot || d.plotEn || "").trim();
  if (desc) lines.push("", desc);
  if (mags.length) {
    lines.push("", "磁力链接（共 " + mags.length + " 条，可在「磁力」线路播放）：");
    mags.slice(0, 12).forEach((x, i) => {
      lines.push((i + 1) + ". " + String(x.title || "磁力") + (x.size ? " · " + x.size : "") + "\n" + x.link);
    });
    if (mags.length > 12) lines.push("……其余 " + (mags.length - 12) + " 条见「磁力」线路");
  }
  const y = yearOf(d.date);
  const remarks = [y, dur].filter(Boolean).join(" · ");
  return {
    vod_id: id,
    vod_name: String(d.title || id),
    vod_pic: coverOf(d),
    vod_remarks: remarks,
    vod_play_from: groups.join("$$$"),
    vod_play_url: urls.join("$$$"),
    vod_content: lines.join("\n"),
    type_name: "GetAV"
  };
}

export default class GetAV extends Spider {
  async init(extend) {
    ensureHost(this);
    if (extend && typeof extend === "object" && extend.host) HOST = String(extend.host).trim();
  }

  async homeContent(filter) {
    ensureHost(this);
    const classes = CATS.map(c => ({type_id: c.id, type_name: c.name}));
    const filters = {};
    for (const c of CATS) filters[c.id] = [SORT_FILTER];
    return {class: classes, filters};
  }

  async homeVideoContent() {
    ensureHost(this);
    try {
      const j = await apiGet("/api/movies?" + qs({page: 1, limit: PAGE_LIMIT, category: "latest", sortBy: "latest", locale: "zh"}));
      return {list: resultOf(j, 1, PAGE_LIMIT).list};
    } catch (e) {
      return {list: [unavailableCard()]};
    }
  }

  async categoryContent(tid, pg, filter, extend) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    let cat = CATS[0];
    for (const c of CATS) if (c.id === String(tid)) { cat = c; break; }
    const sort = String((extend && extend.sort) || (filter && filter.sort) || cat.sort || "latest");
    try {
      const j = await apiGet("/api/movies?" + qs({
        page,
        limit: PAGE_LIMIT,
        category: cat.cat,
        sortBy: sort,
        locale: "zh"
      }));
      return resultOf(j, page, PAGE_LIMIT);
    } catch (e) {
      return {page, pagecount: 0, limit: PAGE_LIMIT, list: [unavailableCard()]};
    }
  }

  async searchContent(wd, quick, pg) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const keyword = String(wd == null ? "" : wd).trim();
    if (!keyword) return {page, pagecount: 0, limit: PAGE_LIMIT, list: []};
    let j;
    try {
      j = await apiGet("/api/search?" + qs({q: keyword, page, limit: PAGE_LIMIT}));
    } catch (e) {
      return {page, pagecount: 0, limit: PAGE_LIMIT, list: [noResultCard("搜索失败")]};
    }
    const r = resultOf(j, page, PAGE_LIMIT);
    if (!r.list.length) return {page: r.page || page, pagecount: 0, limit: r.limit || PAGE_LIMIT, list: [noResultCard("")]};
    return r;
  }

  async detailContent(ids) {
    ensureHost(this);
    const raw = Array.isArray(ids) ? String(ids[0] || "") : String(ids == null ? "" : ids);
    const id = raw.split("@")[0].trim();
    if (!id) throw new Error("条目 id 缺失");
    if (id === NO_RESULT_ID) {
      return {list: [{
        vod_id: NO_RESULT_ID,
        vod_name: NO_RESULT_TEXT,
        vod_pic: "",
        vod_remarks: "",
        vod_play_from: "",
        vod_play_url: "",
        vod_content: NO_RESULT_TEXT,
        type_name: "GetAV"
      }]};
    }
    if (id === "__getav_unavailable__") {
      return {list: [{
        vod_id: "__getav_unavailable__",
        vod_name: "GetAV 当前网络不可用",
        vod_pic: "",
        vod_remarks: "",
        vod_play_from: "",
        vod_play_url: "",
        vod_content: "GetAV 当前网络不可用：Cloudflare 拦截或连接超时。",
        type_name: "GetAV"
      }]};
    }
    const j = await apiGet("/api/movies/" + encodeURIComponent(id.toLowerCase()));
    const d = j && j.data;
    if (!d || typeof d !== "object") throw new Error("GetAV 详情为空");
    return {list: [buildDetail(d)]};
  }

  async playerContent(flag, id, vipFlags) {
    ensureHost(this);
    const raw = String(id == null ? "" : id);
    let ref = decodeRef(raw);
    if (!ref) {
      if (/^magnet:/i.test(raw)) ref = {m: raw};
      else if (/^https?:\/\//i.test(raw)) ref = {u: raw};
    }
    if (!ref) throw new Error("播放参数无效");
    if (ref.m) {
      return {parse: 0, url: String(ref.m), header: {"User-Agent": UA}};
    }
    if (ref.u) {
      return {parse: 0, url: getavM3u8Suffix(ref.u), header: {"User-Agent": UA}};
    }
    throw new Error("GetAV 播放地址为空");
  }
}
