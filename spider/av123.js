// 123AV —— FongMi TVBox QuickJS（type 3）独立蜘蛛
// 列表、搜索、详情直连 123av.ink；播放优先用 MissAV 官方适配器按番号取 1080P，
// 其次用 KanAV 同名番号取 m3u8，最后回退 FongMi 的 webview:// 播放 123AV 页面。

import {Spider} from "catvod";

let NET = null;
const HOST = "https://123av.ink";
const WORKER = "https://tvboxsaber.dpdns.org";
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
const PAGE_LIMIT = 24;

const CATS = [
  {id: "latest", name: "最新", path: "/"},
  {id: "uncensored", name: "Uncensored", path: "/uncensored"},
  {id: "censored", name: "Censored", path: "/censored"},
  {id: "uncensored-leaked", name: "Uncensored Leaked", path: "/uncensored-leaked"},
  {id: "amateur", name: "Amateur", path: "/amateur"},
  {id: "chinese", name: "Chinese AV", path: "/chinese"}
];

function ensureHost(spider) {
  if (spider && spider.net) NET = spider.net;
}
function decodeEntities(s) {
  return String(s == null ? "" : s)
    .replace(/&amp;/gi, "&")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&nbsp;/gi, " ");
}
function stripTags(s) {
  return decodeEntities(String(s == null ? "" : s).replace(/<[^>]*>/g, " ")).replace(/\s+/g, " ").trim();
}
function absUrl(u) {
  u = decodeEntities(String(u || "").trim());
  if (!u) return "";
  if (u.indexOf("//") === 0) return "https:" + u;
  if (u.charAt(0) === "/") return HOST + u;
  return u;
}
function b64uEncode(s) {
  s = String(s == null ? "" : s);
  const bytes = [];
  for (let i = 0; i < s.length; i++) {
    let c = s.charCodeAt(i);
    if (c >= 0xD800 && c <= 0xDBFF && i + 1 < s.length) {
      const c2 = s.charCodeAt(i + 1);
      if (c2 >= 0xDC00 && c2 <= 0xDFFF) {
        c = 0x10000 + ((c - 0xD800) << 10) + (c2 - 0xDC00);
        i++;
      }
    }
    if (c < 0x80) bytes.push(c);
    else if (c < 0x800) bytes.push(0xC0 | (c >> 6), 0x80 | (c & 63));
    else if (c < 0x10000) bytes.push(0xE0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    else bytes.push(0xF0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  const B = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  let out = "";
  for (let i = 0; i < bytes.length; i += 3) {
    const n = ((bytes[i] || 0) << 16) | ((bytes[i + 1] || 0) << 8) | (bytes[i + 2] || 0);
    out += B[(n >> 18) & 63] + B[(n >> 12) & 63];
    if (i + 1 < bytes.length) out += B[(n >> 6) & 63];
    if (i + 2 < bytes.length) out += B[n & 63];
  }
  return out;
}
function encodeRef(obj) {
  return b64uEncode(JSON.stringify(obj));
}
function picUrl(u) {
  const full = absUrl(u);
  return full ? WORKER + "/bf/pic?u=" + b64uEncode(full) : "";
}
function decodeRef(s) {
  try {
    const B = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    const str = String(s || "").replace(/=+$/, "");
    const out = [];
    for (let i = 0; i < str.length; i += 4) {
      const a = B.indexOf(str[i]), b = B.indexOf(str[i + 1]);
      const c = i + 2 < str.length ? B.indexOf(str[i + 2]) : -1;
      const d = i + 3 < str.length ? B.indexOf(str[i + 3]) : -1;
      if (a < 0 || b < 0) continue;
      const n = (a << 18) | (b << 12) | ((c < 0 ? 0 : c) << 6) | (d < 0 ? 0 : d);
      out.push((n >> 16) & 255);
      if (c >= 0) out.push((n >> 8) & 255);
      if (d >= 0) out.push(n & 255);
    }
    let text = "";
    for (let i = 0; i < out.length;) {
      const c = out[i++];
      if (c < 0x80) text += String.fromCharCode(c);
      else if (c < 0xE0) text += String.fromCharCode(((c & 31) << 6) | (out[i++] & 63));
      else if (c < 0xF0) text += String.fromCharCode(((c & 15) << 12) | ((out[i++] & 63) << 6) | (out[i++] & 63));
      else {
        let cp = ((c & 7) << 18) | ((out[i++] & 63) << 12) | ((out[i++] & 63) << 6) | (out[i++] & 63);
        cp -= 0x10000;
        text += String.fromCharCode(0xD800 + (cp >> 10), 0xDC00 + (cp & 1023));
      }
    }
    return JSON.parse(text);
  } catch (_) {
    return null;
  }
}
function cleanLabel(s) {
  return String(s == null ? "" : s).replace(/[\r\n]+/g, " ").replace(/\$/g, "＄").replace(/#/g, "＃").trim();
}

async function getHtml(path) {
  if (!NET) throw new Error("网络未初始化");
  let last = null;
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const res = await NET.req(HOST + path, {
        method: "GET",
        headers: {
          "User-Agent": UA,
          "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
          "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
          "Referer": HOST + "/"
        },
        timeout: 15000,
        callTimeout: 15000,
        cookie: false
      });
      if (!res || res.error) throw new Error(res && res.error ? String(res.error) : "空响应");
      const code = Number(res.code) || 0;
      if (code && code !== 200) throw new Error("HTTP " + code);
      return String(res.content || "");
    } catch (e) {
      last = e;
      if (attempt < 3) await NET.sleep(500 * attempt);
    }
  }
  throw new Error("123AV 请求失败: " + (last && last.message ? last.message : last));
}

async function workerGet(path) {
  if (!NET) throw new Error("网络未初始化");
  const res = await NET.req(WORKER + path, {
    method: "GET",
    headers: {
      "User-Agent": UA,
      "Accept": "*/*",
      "Referer": HOST + "/"
    },
    timeout: 12000,
    callTimeout: 12000,
    cookie: false
  });
  if (!res || res.error) throw new Error(res && res.error ? String(res.error) : "空响应");
  const code = Number(res.code) || 0;
  if (code && code !== 200) throw new Error("HTTP " + code);
  return String(res.content || "");
}

function pickPlayUrl(vodPlayUrl) {
  const parts = String(vodPlayUrl || "").split("#");
  const entries = [];
  for (const p of parts) {
    const i = p.indexOf("$");
    if (i <= 0) continue;
    entries.push({ name: p.slice(0, i).trim(), url: p.slice(i + 1).trim() });
  }
  for (const name of ["1080P", "720P", "自动"]) {
    const e = entries.find(x => x.name.toUpperCase() === name.toUpperCase());
    if (e && e.url) return e.url;
  }
  return entries.length ? entries[0].url : "";
}

async function mmvPlayUrl(slug) {
  const candidates = [slug];
  const base = slug.replace(/-(sub|uncensored-leak|uncensored|leak)$/i, "");
  if (base && base !== slug) candidates.push(base);
  for (const id of candidates) {
    try {
      const text = await workerGet("/mmv/?ac=detail&ids=" + encodeURIComponent(id));
      const data = JSON.parse(text);
      const item = data && data.list && data.list[0];
      const url = item && pickPlayUrl(item.vod_play_url);
      if (url) return url;
    } catch (e) {
      console.log("123AV MissAV fallback " + id + ": " + e);
    }
  }
  return "";
}

function kanavSearchIds(html, code) {
  const out = [];
  const seen = {};
  const re = /<div\s+class="card-list-item-video"[\s\S]*?<a\s+class="image-container"\s+href="([^"]+)"[\s\S]*?<\/div>\s*<div\s+class="card-list-item-desc">([\s\S]*?)<\/div>/gi;
  let m;
  while ((m = re.exec(String(html || "")))) {
    const title = stripTags(m[2]).toUpperCase();
    if (title.indexOf(code) < 0) continue;
    const idm = m[1].match(/\/page\/([^\/?#]+)/i);
    const id = idm ? idm[1] : "";
    if (!id || seen[id]) continue;
    seen[id] = 1;
    out.push(id);
  }
  return out;
}

async function kanavPlayUrl(slug) {
  const code = slug.replace(/-(sub|uncensored-leak|uncensored|leak)$/i, "").toUpperCase();
  if (!code) return "";
  const search = "https://kanav.so/search/?query=" + encodeURIComponent(code);
  const html = await workerGet("/?u=" + b64uEncode(search));
  const ids = kanavSearchIds(html, code);
  for (const id of ids.slice(0, 3)) {
    const detail = await workerGet("/?u=" + b64uEncode("https://kanav.so/page/" + id + "/"));
    const m = detail.match(/data-url="([^"]+\.m3u8[^"]*)"/i);
    if (m) return decodeEntities(m[1]);
  }
  return "";
}

async function resolve123Playback(slug) {
  try {
    const url = await mmvPlayUrl(slug);
    if (url) return url;
  } catch (e) {
    console.log("123AV mmv: " + e);
  }
  try {
    const url = await kanavPlayUrl(slug);
    if (url) return url;
  } catch (e) {
    console.log("123AV kanav: " + e);
  }
  return "";
}

function slugFromHref(href) {
  let m = String(href || "").match(/video\.php\?slug=([^&"'#]+)/i);
  if (m) return decodeURIComponent(m[1]);
  m = String(href || "").match(/\/video\/([^\/"'?#]+)/i);
  return m ? decodeURIComponent(m[1]) : "";
}

function parseList(html) {
  const out = [];
  const seen = {};
  const re = /<div\s+class=['"]box-item['"][\s\S]*?(?=<div\s+class=['"]col-|<\/section>|$)/gi;
  let m;
  while ((m = re.exec(String(html || "")))) {
    const block = m[0];
    const a = block.match(/<a[^>]+href=['"]([^'"]+)['"][^>]*>\s*<img/i);
    const img = block.match(/<img[^>]+(?:src|data-src)=['"]([^'"]+)['"][^>]*>/i);
    const alt = img && img[0].match(/alt=['"]([^'"]*)['"]/i);
    const detail = block.match(/<div\s+class=['"]detail['"][\s\S]*?<a[^>]*>([\s\S]*?)<\/a>/i);
    const href = a ? a[1] : "";
    const id = slugFromHref(href);
    if (!id || seen[id]) continue;
    seen[id] = 1;
    const name = stripTags(alt ? alt[1] : "") || stripTags(detail ? detail[1] : "") || id.toUpperCase();
    out.push({
      vod_id: id,
      vod_name: name,
      vod_pic: picUrl(img ? img[1] : ""),
      vod_remarks: "",
      type_name: "123AV"
    });
  }
  return out;
}

function maxPage(html, current) {
  let max = current || 1;
  const re = /[?&]page=(\d+)/g;
  let m;
  while ((m = re.exec(String(html || "")))) {
    const n = parseInt(m[1], 10);
    if (n > max) max = n;
  }
  return max;
}

function metaContent(html, name) {
  const re = /<meta\b[^>]*>/gi;
  let m;
  while ((m = re.exec(String(html || "")))) {
    const tag = m[0];
    const n = tag.match(/(?:name|property)\s*=\s*(?:"([^"]*)"|'([^']*)')/i);
    if (!n || (n[1] || n[2]) !== name) continue;
    const c = tag.match(/content\s*=\s*(?:"([^"]*)"|'([^']*)')/i);
    if (c) return decodeEntities(c[1] || c[2] || "");
  }
  return "";
}

function buildDetail(html, slug) {
  const h1 = html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/i);
  const title = stripTags(h1 ? h1[1] : "") || metaContent(html, "og:title").replace(/\s*\|\s*123AV[\s\S]*$/i, "").trim() || slug.toUpperCase();
  const desc = metaContent(html, "description") || metaContent(html, "og:description");
  const pic = metaContent(html, "og:image");
  const content = [];
  if (desc) content.push(desc);
  content.push("", "播放线路：优先 MissAV 1080P，其次 KanAV m3u8，最后 123AV WebView");
  return {
    vod_id: slug,
    vod_name: title,
    vod_pic: picUrl(pic),
    vod_remarks: "",
    vod_play_from: "123AV",
    vod_play_url: "正片$" + encodeRef({w: HOST + "/video/" + encodeURIComponent(slug)}),
    vod_content: content.join("\n"),
    type_name: "123AV"
  };
}

export default class AV123 extends Spider {
  async init(extend) {
    ensureHost(this);
  }

  async homeContent(filter) {
    ensureHost(this);
    return {
      class: CATS.map(c => ({type_id: c.id, type_name: c.name})),
      filters: {}
    };
  }

  async homeVideoContent() {
    ensureHost(this);
    try {
      const html = await getHtml("/");
      return {list: parseList(html).slice(0, PAGE_LIMIT)};
  } catch (e) {
    console.log("123AV homeVideoContent: " + e);
    return {list: []};
  }
  }

  async categoryContent(tid, pg, filter, extend) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    let cat = CATS[0];
    for (const c of CATS) if (c.id === String(tid)) { cat = c; break; }
    const sep = cat.path.indexOf("?") >= 0 ? "&" : "?";
    try {
      const html = await getHtml(cat.path + (page > 1 ? sep + "page=" + page : ""));
      return {page, pagecount: maxPage(html, page), limit: PAGE_LIMIT, list: parseList(html)};
    } catch (e) {
      console.log("123AV categoryContent " + cat.id + ": " + e);
      return {page, pagecount: 0, limit: PAGE_LIMIT, list: []};
    }
  }

  async searchContent(wd, quick, pg) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const keyword = String(wd == null ? "" : wd).trim();
    if (!keyword) return {page, pagecount: 0, limit: PAGE_LIMIT, list: []};
    try {
      const html = await getHtml("/search?keyword=" + encodeURIComponent(keyword) + (page > 1 ? "&page=" + page : ""));
      return {page, pagecount: maxPage(html, page), limit: PAGE_LIMIT, list: parseList(html)};
    } catch (e) {
      console.log("123AV searchContent: " + e);
      return {page, pagecount: 0, limit: PAGE_LIMIT, list: []};
    }
  }

  async detailContent(ids) {
    ensureHost(this);
    const raw = Array.isArray(ids) ? String(ids[0] || "") : String(ids == null ? "" : ids);
    const slug = raw.split("@")[0].trim();
    if (!slug) throw new Error("条目 id 缺失");
    const html = await getHtml("/video/" + encodeURIComponent(slug));
    return {list: [buildDetail(html, slug)]};
  }

  async playerContent(flag, id, vipFlags) {
    ensureHost(this);
    const raw = String(id == null ? "" : id);
    let ref = decodeRef(raw);
    if (!ref) {
      if (/^webview:\/\//i.test(raw)) return {parse: 0, url: raw, header: {"User-Agent": UA}};
      if (/^https?:\/\//i.test(raw)) return {parse: 0, url: "webview://" + raw, header: {"User-Agent": UA}};
      throw new Error("播放参数无效");
    }
    if (ref.w) {
      const slug = String(ref.w).split("/").pop().split("?")[0];
      const direct = await resolve123Playback(decodeURIComponent(slug));
      if (direct) {
        return {
          parse: 0,
          url: direct,
          header: {"User-Agent": UA, "Referer": HOST + "/"}
        };
      }
      return {
        parse: 0,
        url: "webview://" + String(ref.w),
        header: {"User-Agent": UA, "Referer": HOST + "/"}
      };
    }
    throw new Error("123AV 播放地址为空");
  }
}
