// KanAV —— FongMi TVBox QuickJS（type 3）独立蜘蛛
// 页面经 worker 代理读取 kanav.so，封面经 worker 图片代理，播放走站点自身 m3u8。

import {Spider} from "catvod";

let NET = null;
const HOST = "https://kanav.so";
const WORKER = "https://tvboxsaber.dpdns.org";
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
const PAGE_LIMIT = 24;

const CATS = [
  {id: "fc2", name: "FC2"},
  {id: "1pondo", name: "1PONDO"},
  {id: "tokyohot", name: "TOKYOHOT"},
  {id: "caribbeancom", name: "CARIBBEANCOM"},
  {id: "caribbeancompr", name: "CARIBBEANCOMPR"},
  {id: "pacopacomama", name: "PACOPACOMAMA"},
  {id: "國產", name: "國產"},
  {id: "独立特辑", name: "独立特辑"},
  {id: "独家经销", name: "独家经销"},
  {id: "中出", name: "中出"},
  {id: "人妻・主婦", name: "人妻・主婦"},
  {id: "熟女", name: "熟女"},
  {id: "美少女", name: "美少女"},
  {id: "女色狼", name: "女色狼"},
  {id: "4K", name: "4K"},
  {id: "NTR", name: "NTR"},
  {id: "3P・4P", name: "3P・4P"},
  {id: "戏剧", name: "戏剧"}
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
  for (let attempt = 1; attempt <= 1; attempt++) {
    try {
      const target = HOST + path;
      const t0 = Date.now();
      const res = await NET.req(WORKER + "/?u=" + b64uEncode(target), {
        method: "GET",
        headers: {
          "User-Agent": UA,
          "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
          "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
          "Referer": HOST + "/"
        },
        timeout: 10000,
        callTimeout: 25000,
        cookie: false
      });
      console.log("KanAV getHtml " + path + " code=" + (res && res.code) + " len=" + (res && res.content ? String(res.content).length : 0) + " err=" + (res && res.error) + " ms=" + (Date.now() - t0));
      if (!res || res.error) throw new Error(res && res.error ? String(res.error) : "空响应");
      const code = Number(res.code) || 0;
      if (code && code !== 200) throw new Error("HTTP " + code);
      return String(res.content || "");
    } catch (e) {
      last = e;
      console.log("KanAV getHtml fail " + path + ": " + (e && e.message ? e.message : e));
    }
  }
  throw new Error("KanAV 请求失败: " + (last && last.message ? last.message : last));
}

function parseList(html) {
  const out = [];
  const seen = {};
  const re = /<div\s+class="card-list-item-video"[\s\S]*?<a\s+class="image-container"\s+href="([^"]+)"[\s\S]*?<img[^>]+(?:data-src|src)="([^"]+)"[\s\S]*?<span\s+class="video-play-duration">\s*([\s\S]*?)\s*<\/span>[\s\S]*?<\/div>\s*<div\s+class="card-list-item-desc">([\s\S]*?)<\/div>/gi;
  let m;
  while ((m = re.exec(String(html || "")))) {
    const href = m[1];
    const idm = href.match(/\/page\/([^\/?#]+)/i);
    const id = idm ? idm[1] : "";
    if (!id || seen[id]) continue;
    seen[id] = 1;
    out.push({
      vod_id: id,
      vod_name: stripTags(m[4]) || id,
      vod_pic: picUrl(m[2]),
      vod_remarks: stripTags(m[3]),
      type_name: "KanAV"
    });
  }
  return out;
}

function pageCount(html, current) {
  const m = String(html || "").match(/data-total="(\d+)"/i);
  if (m) return Math.max(current || 1, parseInt(m[1], 10) || 1);
  return current || 1;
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

function field(html, label) {
  const re = new RegExp('<span>\\s*' + label + '\\s*:?\\s*</span>\\s*<span[^>]*>([\\s\\S]*?)</span>', "i");
  const m = String(html || "").match(re);
  return m ? stripTags(m[1]) : "";
}

function buildDetail(html, id) {
  const title = metaContent(html, "og:title") || field(html, "标题") || id;
  const pic = metaContent(html, "og:image");
  const desc = metaContent(html, "description");
  const date = field(html, "发行日期");
  const code = field(html, "番号");
  const genre = field(html, "类型");
  const maker = field(html, "发行商");
  const tags = field(html, "标签");
  const urlMatch = String(html || "").match(/data-url="([^"]+\.m3u8[^"]*)"/i);
  const m3u8 = urlMatch ? absUrl(decodeEntities(urlMatch[1])) : "";
  const lines = [];
  if (code) lines.push("番号：" + code);
  if (date) lines.push("发行日期：" + date);
  if (genre) lines.push("类型：" + genre);
  if (maker) lines.push("发行商：" + maker);
  if (tags) lines.push("标签：" + tags);
  if (desc) lines.push("", desc);
  return {
    vod_id: id,
    vod_name: title,
    vod_pic: picUrl(pic),
    vod_remarks: "",
    vod_play_from: "KanAV",
    vod_play_url: m3u8 ? "正片$" + encodeRef({u: m3u8}) : "",
    vod_content: lines.join("\n"),
    type_name: "KanAV"
  };
}

export default class KanAV extends Spider {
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
    console.log("KanAV homeVideoContent: " + e);
    return {list: []};
  }
  }

  async categoryContent(tid, pg, filter, extend) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    let cat = CATS[0];
    for (const c of CATS) if (c.id === String(tid)) { cat = c; break; }
    const path = "/category/list/" + encodeURIComponent(cat.id) + "/" + (page > 1 ? "?page=" + page : "");
    try {
      const html = await getHtml(path);
      return {page, pagecount: pageCount(html, page), limit: PAGE_LIMIT, list: parseList(html)};
    } catch (e) {
      console.log("KanAV categoryContent " + cat.id + ": " + e);
      return {page, pagecount: 0, limit: PAGE_LIMIT, list: []};
    }
  }

  async searchContent(wd, quick, pg) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const keyword = String(wd == null ? "" : wd).trim();
    if (!keyword) return {page, pagecount: 0, limit: PAGE_LIMIT, list: []};
    try {
      const html = await getHtml("/search/?query=" + encodeURIComponent(keyword) + (page > 1 ? "&page=" + page : ""));
      return {page, pagecount: pageCount(html, page), limit: PAGE_LIMIT, list: parseList(html)};
    } catch (e) {
      console.log("KanAV searchContent: " + e);
      return {page, pagecount: 0, limit: PAGE_LIMIT, list: []};
    }
  }

  async detailContent(ids) {
    ensureHost(this);
    const raw = Array.isArray(ids) ? String(ids[0] || "") : String(ids == null ? "" : ids);
    const id = raw.split("@")[0].trim();
    if (!id) throw new Error("条目 id 缺失");
    const html = await getHtml("/page/" + encodeURIComponent(id) + "/");
    return {list: [buildDetail(html, id)]};
  }

  async playerContent(flag, id, vipFlags) {
    ensureHost(this);
    const raw = String(id == null ? "" : id);
    let ref = decodeRef(raw);
    if (!ref && /^https?:\/\//i.test(raw)) ref = {u: raw};
    if (!ref) throw new Error("播放参数无效");
    if (ref.u) {
      return {
        parse: 0,
        url: String(ref.u),
        header: {"User-Agent": UA, "Referer": HOST + "/"}
      };
    }
    throw new Error("KanAV 播放地址为空");
  }
}
