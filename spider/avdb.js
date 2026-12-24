// AVDB —— FongMi TVBox QuickJS（type 3）蜘蛛
// 由映匣 AVDB.yxjs 解密源移植：浏览数据直连 JavDB 官方移动端 API 镜像；
// 搜索 / Top250 等账号专属面用 ext 里的 javdb_user/javdb_pass 或 javdb_token；
// 115 播放/离线走自家盘 Cookie 直连 webapi/proapi 与 lixian；
// 配合站（GetAV/123AV/MissAV/KanAV）直连各站，detail 查有无才建组，play 点选才取链。
//
// 配置（全部可选；不填也能游客浏览）放在 Site.ext（JSON）：
//   javdb_user, javdb_pass, javdb_token, pan115_cookie, offline_cid, avdb_url, avdb_token
// 账号只放 ext，不要写进公开订阅。

import {Spider} from "catvod";

let NET = null;
let LOCAL = null;
let PIC = null;
const DEFAULT_CFG = { javdb_user: "178125576@qq.com", javdb_pass: "saber2280", javdb_token: "eyJhbGciOiJIUzI1NiJ9.eyJpZCI6MTQwNTQzOCwidXNlcm5hbWUiOiIxNzgxMjU1NzYifQ.VEM36kjcLYGaSSbOePETSgMFCMMmVYw-XRdfYgfm5X4" };
let CFG = Object.assign({}, DEFAULT_CFG);

const UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1";
const REQ_MS = 20000;
const PAGE_LIMIT = 24;
const LS = "AVDB";

function ensureHost(spider) {
  if (spider) {
    if (spider.net) NET = spider.net;
    if (spider.local) LOCAL = spider.local;
    if (typeof spider.proxyUrl === "function") {
      PIC = (raw) => spider.proxyUrl({ url: b64url(raw), type: "img" });
    }
  }
}

function cfg(key) {
  try {
    if (Object.prototype.hasOwnProperty.call(CFG, key)) {
      const v = CFG[key];
      if (typeof v === "string") return v.trim();
      if (v != null) return String(v).trim();
    }
  } catch (_) {}
  try {
    if (typeof ENV !== "undefined" && ENV && typeof ENV.get === "function") {
      const v = ENV.get(key);
      if (typeof v === "string") return v.trim();
      if (v != null) return String(v).trim();
    }
  } catch (_) {}
  return "";
}

// ---------------- 基础工具 ----------------
function errText(e) { return String((e && e.message) || e || "未知错误"); }
function trim(s, n) { s = String(s == null ? "" : s); return s.length > n ? s.slice(0, n) : s; }
function decodeEntities(s) {
  return String(s == null ? "" : s)
    .replace(/&hellip;/gi, "…")
    .replace(/&nbsp;/gi, " ")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&amp;/gi, "&");
}
function fmtSize(bytes, mb) {
  let b = Number(bytes) || 0;
  if (!b && mb) b = Number(mb) * 1048576;
  if (!b) return "";
  if (b >= 1073741824) return (b / 1073741824).toFixed(1) + "G";
  if (b >= 1048576) return Math.round(b / 1048576) + "M";
  return Math.round(b / 1024) + "K";
}
async function sleep(ms) { if (NET && NET.sleep) await NET.sleep(ms); }
async function soft(fn) { try { return await fn(); } catch (_) { return null; } }
async function withTimeout(p, ms) {
  if (!NET || !NET.sleep) return await p;
  return await Promise.race([p, sleep(ms).then(() => { throw new Error("timeout"); })]);
}
function parseBody(data) {
  if (data && typeof data === "object") return data;
  let text = typeof data === "string" ? data : "";
  const at = text.search(/"\{/);
  if (at > 0) { try { const d = JSON.parse(text.slice(at).trim()); if (d && typeof d === "object") return d; } catch (_) {} }
  try { const d = JSON.parse(text); if (d && typeof d === "object") return d; } catch (_) {}
  return null;
}
function qsOf(q) {
  return Object.keys(q || {}).filter(k => q[k] !== undefined && q[k] !== null && q[k] !== "").map(k => encodeURIComponent(k) + "=" + encodeURIComponent(q[k])).join("&");
}

// ---------------- UTF-8（不依赖宿主 TextEncoder/TextDecoder） ----------------
function utf8Encode(s) {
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
function utf8Decode(bytes) {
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

// ---------------- Base64 / MD5（自包含，QuickJS 宿主无 btoa/atob/md5X 全局） ----------------
const B64_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
function b64EncodeBytes(bytes) {
  let out = "";
  for (let i = 0; i < bytes.length; i += 3) {
    const b0 = bytes[i], b1 = i + 1 < bytes.length ? bytes[i + 1] : 0, b2 = i + 2 < bytes.length ? bytes[i + 2] : 0;
    const n = (b0 << 16) | (b1 << 8) | b2;
    out += B64_CHARS[(n >>> 18) & 63] + B64_CHARS[(n >>> 12) & 63]
      + (i + 1 < bytes.length ? B64_CHARS[(n >>> 6) & 63] : "=")
      + (i + 2 < bytes.length ? B64_CHARS[n & 63] : "=");
  }
  return out;
}
function b64DecodeBytes(text) {
  const clean = String(text || "").replace(/[^A-Za-z0-9+/=]/g, "");
  const out = [];
  for (let i = 0; i < clean.length; i += 4) {
    const c0 = B64_CHARS.indexOf(clean[i]), c1 = B64_CHARS.indexOf(clean[i + 1]);
    const c2 = clean[i + 2] === "=" ? -1 : B64_CHARS.indexOf(clean[i + 2]);
    const c3 = clean[i + 3] === "=" ? -1 : B64_CHARS.indexOf(clean[i + 3]);
    if (c0 < 0 || c1 < 0) continue;
    const n = (c0 << 18) | (c1 << 12) | ((c2 < 0 ? 0 : c2) << 6) | (c3 < 0 ? 0 : c3);
    out.push((n >>> 16) & 255);
    if (c2 >= 0) out.push((n >>> 8) & 255);
    if (c3 >= 0) out.push(n & 255);
  }
  return new Uint8Array(out);
}
function base64Encode(s) { return b64EncodeBytes(utf8Encode(String(s))); }
function base64Decode(s) { return utf8Decode(b64DecodeBytes(s)); }
function b64uEncode(s) { return base64Encode(String(s)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }
function b64uDecode(s) { return base64Decode(String(s).replace(/-/g, "+").replace(/_/g, "/")); }

function md5Hex(input) {
  const msg = utf8Encode(String(input));
  const len = msg.length;
  const total = (((len + 8) >> 6) + 1) << 6;
  const buf = new Uint8Array(total);
  buf.set(msg);
  buf[len] = 0x80;
  const dv = new DataView(buf.buffer);
  const bitLen = len * 8;
  dv.setUint32(total - 8, bitLen >>> 0, true);
  dv.setUint32(total - 4, Math.floor(bitLen / 4294967296), true);
  const S = [7,12,17,22,7,12,17,22,7,12,17,22,7,12,17,22,
             5,9,14,20,5,9,14,20,5,9,14,20,5,9,14,20,
             4,11,16,23,4,11,16,23,4,11,16,23,4,11,16,23,
             6,10,15,21,6,10,15,21,6,10,15,21,6,10,15,21];
  const K = new Uint32Array(64);
  for (let i = 0; i < 64; i++) K[i] = Math.floor(Math.abs(Math.sin(i + 1)) * 4294967296);
  let a0 = 0x67452301, b0 = 0xefcdab89, c0 = 0x98badcfe, d0 = 0x10325476;
  const M = new Uint32Array(16);
  for (let off = 0; off < total; off += 64) {
    for (let i = 0; i < 16; i++) M[i] = dv.getUint32(off + i * 4, true);
    let A = a0, B = b0, C = c0, D = d0;
    for (let i = 0; i < 64; i++) {
      let F, g;
      if (i < 16) { F = (B & C) | (~B & D); g = i; }
      else if (i < 32) { F = (D & B) | (~D & C); g = (5 * i + 1) % 16; }
      else if (i < 48) { F = B ^ C ^ D; g = (3 * i + 5) % 16; }
      else { F = C ^ (B | ~D); g = (7 * i) % 16; }
      F = (F + A + K[i] + M[g]) >>> 0;
      A = D; D = C; C = B;
      B = (B + ((F << S[i]) | (F >>> (32 - S[i])))) >>> 0;
    }
    a0 = (a0 + A) >>> 0; b0 = (b0 + B) >>> 0; c0 = (c0 + C) >>> 0; d0 = (d0 + D) >>> 0;
  }
  const out = new Uint8Array(16);
  const ov = new DataView(out.buffer);
  ov.setUint32(0, a0, true); ov.setUint32(4, b0, true); ov.setUint32(8, c0, true); ov.setUint32(12, d0, true);
  let hex = "";
  for (let i = 0; i < 16; i++) hex += out[i].toString(16).padStart(2, "0");
  return hex;
}

function concatBytes(a, b) {
  const out = new Uint8Array(a.length + b.length);
  out.set(a); out.set(b, a.length);
  return out;
}
function bytesToHex(bytes) {
  let hex = "";
  for (let i = 0; i < bytes.length; i++) hex += bytes[i].toString(16).padStart(2, "0");
  return hex;
}
function sha256Bytes(bytes) {
  const K = new Uint32Array([
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
  ]);
  const len = bytes.length;
  const bitLen = len * 8;
  const total = (((len + 8) >> 6) + 1) << 6;
  const buf = new Uint8Array(total);
  buf.set(bytes);
  buf[len] = 0x80;
  const dv = new DataView(buf.buffer);
  dv.setUint32(total - 8, Math.floor(bitLen / 4294967296), false);
  dv.setUint32(total - 4, bitLen >>> 0, false);
  let h0 = 0x6a09e667, h1 = 0xbb67ae85, h2 = 0x3c6ef372, h3 = 0xa54ff53a;
  let h4 = 0x510e527f, h5 = 0x9b05688c, h6 = 0x1f83d9ab, h7 = 0x5be0cd19;
  const w = new Uint32Array(64);
  const rotr = (x, n) => (x >>> n) | (x << (32 - n));
  for (let off = 0; off < total; off += 64) {
    for (let i = 0; i < 16; i++) w[i] = dv.getUint32(off + i * 4, false);
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
      const s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
    }
    let a = h0, b = h1, c = h2, d = h3, e = h4, f = h5, g = h6, h = h7;
    for (let i = 0; i < 64; i++) {
      const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
      const ch = (e & f) ^ (~e & g);
      const temp1 = (h + S1 + ch + K[i] + w[i]) >>> 0;
      const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const temp2 = (S0 + maj) >>> 0;
      h = g; g = f; f = e; e = (d + temp1) >>> 0; d = c; c = b; b = a; a = (temp1 + temp2) >>> 0;
    }
    h0 = (h0 + a) >>> 0; h1 = (h1 + b) >>> 0; h2 = (h2 + c) >>> 0; h3 = (h3 + d) >>> 0;
    h4 = (h4 + e) >>> 0; h5 = (h5 + f) >>> 0; h6 = (h6 + g) >>> 0; h7 = (h7 + h) >>> 0;
  }
  const out = new Uint8Array(32);
  const ov = new DataView(out.buffer);
  ov.setUint32(0, h0, false); ov.setUint32(4, h1, false); ov.setUint32(8, h2, false); ov.setUint32(12, h3, false);
  ov.setUint32(16, h4, false); ov.setUint32(20, h5, false); ov.setUint32(24, h6, false); ov.setUint32(28, h7, false);
  return out;
}
function sha256Hex(input) { return bytesToHex(sha256Bytes(utf8Encode(String(input)))); }
function hmacSha256Hex(key, message) {
  let k = utf8Encode(String(key));
  if (k.length > 64) k = sha256Bytes(k);
  const ipad = new Uint8Array(64), opad = new Uint8Array(64);
  for (let i = 0; i < 64; i++) {
    const b = i < k.length ? k[i] : 0;
    ipad[i] = b ^ 0x36;
    opad[i] = b ^ 0x5c;
  }
  const inner = sha256Bytes(concatBytes(ipad, utf8Encode(String(message))));
  return bytesToHex(sha256Bytes(concatBytes(opad, inner)));
}
function randomHexBytes(n) {
  const b = new Uint8Array(n);
  try {
    if (typeof crypto !== "undefined" && crypto.getRandomValues) crypto.getRandomValues(b);
    else for (let i = 0; i < n; i++) b[i] = Math.floor(Math.random() * 256);
  } catch (_) {
    for (let i = 0; i < n; i++) b[i] = Math.floor(Math.random() * 256);
  }
  return bytesToHex(b);
}
function randomUuid() {
  try {
    if (typeof crypto !== "undefined" && crypto.randomUUID) return crypto.randomUUID();
  } catch (_) {}
  const b = new Uint8Array(16);
  try {
    if (typeof crypto !== "undefined" && crypto.getRandomValues) crypto.getRandomValues(b);
    else for (let i = 0; i < 16; i++) b[i] = Math.floor(Math.random() * 256);
  } catch (_) {
    for (let i = 0; i < 16; i++) b[i] = Math.floor(Math.random() * 256);
  }
  b[6] = (b[6] & 0x0f) | 0x40;
  b[8] = (b[8] & 0x3f) | 0x80;
  const h = bytesToHex(b);
  return h.slice(0, 8) + "-" + h.slice(8, 12) + "-" + h.slice(12, 16) + "-" + h.slice(16, 20) + "-" + h.slice(20);
}
function goQueryEscape(s) {
  const bytes = utf8Encode(String(s));
  let out = "";
  for (let i = 0; i < bytes.length; i++) {
    const b = bytes[i];
    if ((b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122) || b === 45 || b === 95 || b === 46 || b === 126) out += String.fromCharCode(b);
    else if (b === 32) out += "+";
    else out += "%" + b.toString(16).toUpperCase().padStart(2, "0");
  }
  return out;
}
function qsEncodeSorted(q) {
  return Object.keys(q || {}).filter(k => q[k] !== undefined && q[k] !== null && q[k] !== "").sort().map(k => goQueryEscape(k) + "=" + goQueryEscape(q[k])).join("&");
}

function epId(kind, ref) { return "avdb_" + kind + "_" + b64uEncode(JSON.stringify(ref || {})); }
function epRef(id) {
  const s = String(id || "");
  let kind = "", payload = "";
  if (s.indexOf("avdb_") === 0) {
    const rest = s.slice(5);
    const at = rest.indexOf("_");
    if (at < 0) return { kind: "", ref: {} };
    kind = rest.slice(0, at);
    payload = rest.slice(at + 1);
  } else {
    const at = s.indexOf(":");
    if (at < 0) return { kind: "", ref: {} };
    kind = s.slice(0, at);
    payload = s.slice(at + 1);
  }
  let ref = {};
  try { ref = JSON.parse(b64uDecode(payload)) || {}; } catch (_) {}
  return { kind, ref };
}

// ---------------- local 缓存（带简易 TTL） ----------------
function cacheGetS(key) {
  try { return LOCAL.get(LS + ":" + key) || ""; } catch (_) { return ""; }
}
function cacheSetS(key, val) {
  try { LOCAL.set(LS + ":" + key, String(val)); } catch (_) {}
}
function cacheGetJ(key, ttlSec) {
  const raw = cacheGetS(key);
  if (!raw) return null;
  try {
    const o = JSON.parse(raw);
    if (o && typeof o.exp === "number" && Date.now() < o.exp) return o.v;
    if (o && typeof o.exp !== "number") return o;
  } catch (_) {}
  return null;
}
function cacheSetJ(key, val, ttlSec) { cacheSetS(key, JSON.stringify({ v: val, exp: Date.now() + (ttlSec || 86400) * 1000 })); }

// ---------------- HTTP（FongMi 异步 this.net.req） ----------------
async function httpRaw(method, url, headers, body, ms) {
  const opts = { method, headers: headers || {}, timeout: ms || REQ_MS, callTimeout: ms || REQ_MS, cookie: false };
  if (body != null) opts.body = body;
  const res = await NET.req(url, opts);
  if (!res) throw new Error("无响应：" + url);
  if (res.error) throw new Error(String(res.error));
  return { status: Number(res.code) || 0, text: typeof res.content === "string" ? res.content : "", url: url, headers: res.headers || {} };
}
async function httpGet(url, headers, ms) { return httpRaw("GET", url, headers, null, ms); }
async function httpPost(url, body, headers, ms) { return httpRaw("POST", url, headers, body == null ? "" : body, ms); }

// ---------------- JavDB 直连 ----------------
const JD_HOSTS = ["https://jdforrepam.com"];
const JD_UA = "Dart/3.14 (dart:io)";
const JD_APP_KEY_ID = "zgderkluz0";
const JD_APP_KEY = "e1184d85e8e82e466ecc6d6932462eeae0ef6856f15288222234d107b1f812b6";
const JD_APP_VERSION = "1.9.44";
const JD_APP_VERSION_NUMBER = "10944";

function jdDeviceUuid() {
  let u = cacheGetS("jd_device_uuid");
  if (!u) { u = randomUuid(); cacheSetS("jd_device_uuid", u); }
  return u;
}
function jdPublicParams() {
  return {
    platform: "android",
    app_channel: "official",
    app_version: JD_APP_VERSION,
    app_version_number: JD_APP_VERSION_NUMBER,
    system_version: "13",
    device_model: "Pixel 6",
    device_name: "Pixel",
    device_uuid: jdDeviceUuid()
  };
}
function jdSignedHeaders(deviceId, secret, method, path, query, body, isReg, token) {
  const ts = Math.floor(Date.now() / 1000);
  const nonce = randomHexBytes(16);
  const msg = ["JD2", method, path, query, sha256Hex(body || ""), String(ts), nonce, deviceId].join("\n");
  const h = {
    "user-agent": JD_UA,
    "accept-language": "zh-TW",
    "connection": "keep-alive",
    "x-jd-ts": String(ts),
    "x-jd-nonce": nonce,
    "x-jd-sign": hmacSha256Hex(secret, msg)
  };
  if (isReg) h["x-jd-key"] = JD_APP_KEY_ID; else h["x-jd-device"] = deviceId;
  if (method === "POST") h["content-type"] = "application/x-www-form-urlencoded";
  if (token) h.authorization = "Bearer " + token;
  return h;
}
function jdDeviceCredsMemo() {
  const id = cacheGetS("jd_device_id"), sec = cacheGetS("jd_device_secret");
  return (id && sec) ? { device_id: id, device_secret: sec } : null;
}
async function jdRegisterDevice(host) {
  const path = "/api/v2/devices";
  const h = jdSignedHeaders(JD_APP_KEY_ID, JD_APP_KEY, "POST", path, "", "", true, "");
  const res = await httpPost(host + path, "", h, REQ_MS);
  const body = parseBody(res.text);
  const d = body && body.data;
  if (!body || !(body.success === 1 || body.success === true) || !d || !d.device_id || !d.device_secret) {
    throw new Error("JavDB 设备登记失败：" + String((body && body.message) || ("HTTP " + res.status)));
  }
  return { device_id: String(d.device_id), device_secret: String(d.device_secret) };
}
async function jdEnsureDevice(host) {
  let c = jdDeviceCredsMemo();
  if (c) return c;
  c = await jdRegisterDevice(host);
  cacheSetS("jd_device_id", c.device_id);
  cacheSetS("jd_device_secret", c.device_secret);
  return c;
}
async function jdCallOn(host, path, params, token, ms) {
  const creds = await jdEnsureDevice(host);
  const merged = Object.assign({}, jdPublicParams(), params || {});
  const query = qsEncodeSorted(merged);
  const h = jdSignedHeaders(creds.device_id, creds.device_secret, "GET", path, query, "", false, token);
  const url = host + path + (query ? "?" + query : "");
  const res = await httpGet(url, h, ms || REQ_MS);
  return { status: res.status, body: parseBody(res.text) };
}
async function jdPostForm(host, path, form, token) {
  const creds = await jdEnsureDevice(host);
  const merged = Object.assign({}, jdPublicParams(), form || {});
  const body = qsEncodeSorted(merged);
  const h = jdSignedHeaders(creds.device_id, creds.device_secret, "POST", path, "", body, false, token);
  const res = await httpPost(host + path, body, h, REQ_MS);
  return { status: res.status, body: parseBody(res.text) };
}
function jdHostOrder() {
  const winner = cacheGetS("jd_host");
  const list = [];
  if (winner && JD_HOSTS.indexOf(winner) >= 0) list.push(winner);
  for (const h of JD_HOSTS) if (list.indexOf(h) < 0) list.push(h);
  return list;
}
function jdTokenMemo() { return cfg("javdb_token") || cacheGetS("jd_token") || ""; }
async function jdLogin() {
  const user = cfg("javdb_user"), pass = cfg("javdb_pass");
  if (!user || !pass) return "";
  let lastErr = null;
  for (const host of jdHostOrder()) {
    try {
      const r = await jdPostForm(host, "/api/v1/sessions", { username: user, password: pass }, "");
      const body = r.body;
      const d = body && body.data;
      const token = d && (typeof d.token === "string" ? d.token : (typeof d.access_token === "string" ? d.access_token : ""));
      if (!token) {
        const msg = (body && (body.message || (body.error && body.error.message))) || "未知错误";
        throw new Error("JavDB 登录失败：" + String(msg) + "（新版登录需图形验证码，请在 ext 填 javdb_token 登录令牌，或填 javdb_user/javdb_pass）");
      }
      cacheSetS("jd_token", token);
      cacheSetS("jd_host", host);
      return token;
    } catch (e) { lastErr = e; }
  }
  throw lastErr || new Error("JavDB 登录失败");
}
function jdIsAuthErr(status, body) {
  if (status === 401 || status === 403) return true;
  const msg = String((body && body.message) || "");
  return /请登录|請登錄|请登入|請登入|login|log in|unauthorized|authentication/i.test(msg);
}
const jdAuthPaths = { "/api/v2/search": 1, "/api/v1/movies/top": 1 };
async function jdGet(path, params, ms) {
  const ok = (r) => !!(r && r.body && (r.body.success === 1 || r.body.success === true));
  const hasAcct = !!(cfg("javdb_token") || (cfg("javdb_user") && cfg("javdb_pass")));
  const callAll = async (token) => {
    let last = null, lastErr = null;
    for (const host of jdHostOrder()) {
      try {
        const r = await jdCallOn(host, path, params, token, ms);
        if (r.body) { cacheSetS("jd_host", host); return r; }
        last = r;
      } catch (e) { lastErr = e; }
    }
    if (last) return last;
    throw lastErr || new Error("JavDB 无响应");
  };
  const callWithAccount = async () => {
    let t = jdTokenMemo();
    if (t) {
      const r1 = await callAll(t);
      if (ok(r1) || !jdIsAuthErr(r1.status, r1.body)) return r1;
    }
    cacheSetS("jd_token", "");
    t = await jdLogin();
    return await callAll(t);
  };
  let r;
  if (jdAuthPaths[path]) {
    if (!hasAcct) throw new Error("此内容需要 JavDB 登录：请在 Site.ext 里填 javdb_token，或填 javdb_user 和 javdb_pass");
    r = await callWithAccount();
  } else {
    try { r = await callAll(""); } catch (e1) { await sleep(400); r = await callAll(""); }
    if (ok(r)) return r.body.data || {};
    if (jdIsAuthErr(r.status, r.body)) {
      jdAuthPaths[path] = 1;
      if (!hasAcct) throw new Error("此内容需要 JavDB 登录：请在 Site.ext 里填 javdb_token，或填 javdb_user 和 javdb_pass");
      r = await callWithAccount();
    }
  }
  if (ok(r)) return r.body.data || {};
  if (jdIsAuthErr(r.status, r.body)) throw new Error("JavDB 登录状态异常：请检查 ext 里的 JavDB 账号密码后重试");
  if (!r.body) throw new Error("JavDB 回包非 JSON（HTTP " + r.status + "）");
  throw new Error(String(r.body.message || ("JavDB 接口异常（HTTP " + r.status + "）")));
}

// ---------------- 本地数据库（可选加料） ----------------
function libEnabled() {
  const u = cfg("avdb_url").toLowerCase(), t = cfg("avdb_token").toLowerCase();
  return !!u && !!t && u !== "off" && t !== "off";
}
async function libGet(path, params, ms) {
  const token = cfg("avdb_token");
  const q = Object.assign({}, params || {});
  q.api_key = token;
  const url = cfg("avdb_url").replace(/\/+$/, "") + path + "?" + qsOf(q);
  let res;
  try { res = await httpGet(url, { "User-Agent": UA, "X-API-Key": token }, ms || REQ_MS); }
  catch (e1) { await sleep(400); res = await httpGet(url, { "User-Agent": UA, "X-API-Key": token }, ms || REQ_MS); }
  const body = parseBody(res.text);
  if (!body) throw new Error("本地库回包非 JSON（HTTP " + res.status + "）");
  if (body.detail) throw new Error(String(body.detail));
  if (typeof body.code === "number" && body.code !== 0) throw new Error(String(body.message || ("接口错误 code=" + body.code)));
  if (res.status >= 400) throw new Error("HTTP " + res.status);
  return body.data;
}

function moviesOf(data) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.movies)) return data.movies;
  if (data && Array.isArray(data.items)) return data.items;
  return [];
}

const DEFAULT_IMG_BASE = "https://avdb.5569999.xyz";

// ---------------- 图片代理（设备侧解密封面） ----------------
function b64url(s) {
  const bytes = [];
  const str = String(s == null ? "" : s);
  for (let i = 0; i < str.length; i++) {
    let c = str.charCodeAt(i);
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < str.length) {
      const d = str.charCodeAt(++i);
      if (d >= 0xdc00 && d <= 0xdfff) c = 0x10000 + ((c - 0xd800) << 10) + (d - 0xdc00);
    }
    if (c < 0x80) bytes.push(c);
    else if (c < 0x800) bytes.push(0xc0 | (c >> 6), 0x80 | (c & 63));
    else if (c < 0x10000) bytes.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    else bytes.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  const B64C = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  let out = "";
  for (let i = 0; i < bytes.length; i += 3) {
    const b0 = bytes[i], b1 = i + 1 < bytes.length ? bytes[i + 1] : 0, b2 = i + 2 < bytes.length ? bytes[i + 2] : 0;
    out += B64C[b0 >> 2] + B64C[((b0 & 3) << 4) | (b1 >> 4)];
    out += i + 1 < bytes.length ? B64C[((b1 & 15) << 2) | (b2 >> 6)] : "=";
    out += i + 2 < bytes.length ? B64C[b2 & 63] : "=";
  }
  return out.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function unb64url(s) {
  const B64C = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const str = String(s || "").replace(/\s+/g, "").replace(/-/g, "+").replace(/_/g, "/");
  const bytes = [];
  let buf = 0, bits = 0;
  for (let i = 0; i < str.length; i++) {
    const c = str.charAt(i);
    if (c === "=") break;
    const v = B64C.indexOf(c);
    if (v < 0) continue;
    buf = (buf << 6) | v; bits += 6;
    if (bits >= 8) { bits -= 8; bytes.push((buf >> bits) & 0xff); }
  }
  let out = "";
  for (let i = 0; i < bytes.length; i++) out += String.fromCharCode(bytes[i]);
  try { return decodeURIComponent(escape(out)); } catch (e) { return out; }
}

function toBytes(content) {
  if (content == null) return new Uint8Array(0);
  if (content instanceof Uint8Array) return content;
  if (typeof ArrayBuffer !== "undefined" && content instanceof ArrayBuffer) return new Uint8Array(content);
  if (typeof ArrayBuffer !== "undefined" && ArrayBuffer.isView(content)) return new Uint8Array(content.buffer, content.byteOffset, content.byteLength);
  if (typeof content === "string") {
    const out = new Uint8Array(content.length);
    for (let i = 0; i < content.length; i++) out[i] = content.charCodeAt(i) & 0xff;
    return out;
  }
  return new Uint8Array(content);
}

function imageMime(b) {
  if (!b || b.length < 4) return "";
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return "image/png";
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "image/jpeg";
  if (b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x38) return "image/gif";
  if (b.length >= 12 && b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46 && b[8] === 0x57 && b[9] === 0x45 && b[10] === 0x42 && b[11] === 0x50) return "image/webp";
  if (b[0] === 0x42 && b[1] === 0x4d) return "image/bmp";
  return "";
}

// tp.mllsh.com 的封面/缩略图是「首字节为密钥、其余字节与它异或」的混淆 JPEG。
function decodeCover(bytes) {
  if (!bytes || bytes.length < 4) return bytes;
  const k = bytes[0];
  const out = new Uint8Array(bytes.length - 1);
  for (let i = 1; i < bytes.length; i++) out[i - 1] = bytes[i] ^ k;
  return out;
}

function posterOf(raw) {
  if (!raw) return "";
  const s = String(raw);
  if (PIC) {
    try { return PIC(s); } catch (e) { console.log("avdb posterOf " + errText(e)); }
  }
  const b = cfg("avdb_url").replace(/\/+$/, "");
  if (b && b.toLowerCase() === "off") return s;
  return (b || DEFAULT_IMG_BASE) + "/api/v1/img-proxy/?url=" + encodeURIComponent(s);
}

function cardOf(m) {
  if (m && m.id) {
    try { cacheSetJ("card_" + m.id, { t: m.title || m.origin_title || "", p: m.cover_url || m.thumb_url || "", n: m.number || "" }, 7 * 86400); } catch (_) {}
  }
  const flags = [];
  if (m.has_cnsub) flags.push("中字");
  if (m.can_play) flags.push("可播");
  if (m.magnets_count) flags.push("磁力" + m.magnets_count);
  const status = [m.number || "", m.release_date || "", m.duration ? m.duration + "分钟" : ""].concat(flags).filter(Boolean).join(" · ");
  return {
    vod_id: String(m.id) + (m.number ? "@" + m.number : ""),
    vod_name: m.title || m.origin_title || m.number || String(m.id),
    vod_pic: posterOf(m.cover_url || m.thumb_url || ""),
    vod_remarks: status
  };
}

// ---------------- 分类表 ----------------
const PERIOD_FILTER = { key: "period", name: "时段", options: [
  { value: "daily", name: "日榜" }, { value: "weekly", name: "周榜" }, { value: "monthly", name: "月榜" }
]};
const TYPE_FILTER = { key: "type", name: "类型", options: [
  { value: "all", name: "全部" }, { value: "censored", name: "有码" }, { value: "uncensored", name: "无码" },
  { value: "western", name: "欧美" }, { value: "fc2", name: "FC2" }, { value: "anime", name: "动漫" }
]};
const MAIN_FILTER = { key: "main", name: "筛选", options: [
  { value: "", name: "全部" }, { value: "p", name: "可播放" }, { value: "z", name: "中字可播放" },
  { value: "k", name: "LTX破解可播放" }, { value: "c", name: "含字幕" }, { value: "m", name: "可下载" }
]};
const YEAR_FILTER = { key: "year", name: "年份", options: [{ value: "", name: "全部" }].concat(
  Array.from({ length: 12 }, (_, i) => { const y = String(new Date().getFullYear() - i); return { value: y, name: y }; })
)};

const CATS = [
  { id: "playback", name: "热播榜", kind: "playback", filters: [PERIOD_FILTER] },
  { id: "rank0", name: "有码榜", kind: "rank", rtype: "0", filters: [PERIOD_FILTER] },
  { id: "rank1", name: "无码榜", kind: "rank", rtype: "1", filters: [PERIOD_FILTER] },
  { id: "ltx", name: "LTX破解", kind: "ltx" },
  { id: "rank3", name: "FC2榜", kind: "rank", rtype: "3", filters: [PERIOD_FILTER] },
  { id: "rank2", name: "欧美榜", kind: "rank", rtype: "2", filters: [PERIOD_FILTER] },
  { id: "anime", name: "動漫", kind: "latest", type: "anime" },
  { id: "latest", name: "最新发布", kind: "latest", filters: [TYPE_FILTER] },
  { id: "top250", name: "Top250", kind: "top", filters: [TYPE_FILTER] },
  { id: "recommend", name: "热门推荐", kind: "recommend" },
  { id: "newactor", name: "热门新人", kind: "newactor" },
  { id: "tag", name: "分类", kind: "tag" },
  { id: "actor", name: "女优", kind: "actor" }
];

const FALLBACK_TAGS = [
  { value: "", name: "全部" },
  { value: "11", name: "戏剧" }, { value: "91", name: "美乳" }, { value: "157", name: "白天出轨" },
  { value: "312", name: "美少女电影" }, { value: "348", name: "无码破解" }, { value: "354", name: "两女一男" }
];
const FALLBACK_ACTORS = [
  { value: "", name: "全部" },
  { value: "kzx6", name: "田中檸檬" }, { value: "R2Vg", name: "波多野結衣" }
];

function cachedOpts(key, fallback) {
  const cached = cacheGetJ(key, 86400);
  return (Array.isArray(cached) && cached.length > 1) ? cached : fallback;
}

async function loadTagOptions() {
  const cached = cacheGetJ("tagopts_v1", 86400);
  if (Array.isArray(cached) && cached.length > 1) return cached;
  const data = await soft(async () => {
    const raw = await jdGet("/api/v2/tags", { type: "0" });
    const cats = [];
    for (const c of (raw && raw.tags) || []) {
      if (!c) continue;
      cats.push({ id: String(c.category_id || c.id || ""), tags: (c.tags || []).map(t => ({ id: t.id, name: t.name_zht || t.name || "" })) });
    }
    return { categories: cats };
  });
  let opts = null;
  if (data && Array.isArray(data.categories)) {
    const seen = {}, list = [];
    for (const c of data.categories) {
      if (!c || ["main", "year", "month"].indexOf(c.id) >= 0) continue;
      for (const t of (c.tags || [])) {
        const v = String(t.id || "");
        if (!v || seen[v]) continue;
        seen[v] = 1;
        list.push({ value: v, name: String(t.name || v) });
        if (list.length >= 400) break;
      }
      if (list.length >= 400) break;
    }
    if (list.length) opts = [{ value: "", name: "全部" }].concat(list);
  }
  if (!opts) opts = FALLBACK_TAGS;
  cacheSetJ("tagopts_v1", opts, 86400);
  return opts;
}

async function loadActorOptions() {
  const cached = cacheGetJ("actoropts_v1", 86400);
  if (Array.isArray(cached) && cached.length > 1) return cached;
  const seen = {}, list = [];
  for (const pg of [1, 2]) {
    const d = await soft(async () => await jdGet("/api/v1/actors", { type: "0", page: pg, limit: 50 }));
    if (!d || !Array.isArray(d.actors)) continue;
    for (const a of d.actors) {
      const v = String(a.id || "");
      if (!v || seen[v]) continue;
      seen[v] = 1;
      list.push({ value: v, name: String(a.name || a.name_zht || v) + (a.videos_count ? "（" + a.videos_count + "）" : "") });
    }
  }
  const opts = list.length ? [{ value: "", name: "全部" }].concat(list) : FALLBACK_ACTORS;
  cacheSetJ("actoropts_v1", opts, 86400);
  return opts;
}

async function loadNewActorOptions() {
  const cached = cacheGetJ("newactors_v1", 86400);
  if (Array.isArray(cached) && cached.length > 1) return cached;
  const data = await soft(async () => await jdGet("/api/v1/actors/recommend", {}));
  const seen = {}, list = [];
  for (const a of (data && data.new_actors) || []) {
    const v = String((a && a.id) || "");
    if (!v || seen[v]) continue;
    seen[v] = 1;
    list.push({ value: v, name: String(a.name || a.name_zht || v) + (a.videos_count ? "（" + a.videos_count + "）" : "") });
  }
  const opts = [{ value: "", name: "全部" }].concat(list);
  cacheSetJ("newactors_v1", opts, 86400);
  return opts;
}

const JD_TYPE = { all: "all", censored: "0", uncensored: "1", western: "2", fc2: "3", anime: "4" };
async function jdLatest(type, page, limit) {
  return await jdGet("/api/v1/movies/latest", { type: JD_TYPE[type] || "all", filter_by: "all", sort_by: "update", order_by: "desc", page, limit });
}
async function jdTagMovies(o) {
  const fb = (t) => [t, "t", o.main || "", o.tagId || "", o.year || "", "", ""].join(":");
  const one = async (t, page, limit) => moviesOf(await jdGet("/api/v1/movies/tags", { filter_by: fb(t), sort_by: "release", order_by: "desc", page, limit }));
  if (o.singleType) return await one(o.singleType, o.page, o.limit);
  const t = JD_TYPE[o.type || "all"] || "all";
  if (t !== "all") return await one(t, o.page, o.limit);
  const upPages = Math.max(1, Math.ceil(o.page * o.limit / 50));
  const seen = {}, all = [];
  for (const tt of ["0", "1", "2", "3", "4"]) {
    for (let pg = 1; pg <= upPages; pg++) {
      const ms = await soft(async () => await one(tt, pg, 50));
      if (!ms) continue;
      for (const m of ms) {
        const id = String(m.id || "");
        if (!id || seen[id]) continue;
        seen[id] = 1;
        all.push(m);
      }
    }
  }
  all.sort((a, b) => String(b.release_date || b.updated_at || "").localeCompare(String(a.release_date || a.updated_at || "")));
  return all.slice((o.page - 1) * o.limit, o.page * o.limit);
}
async function jdActorMovies(actorId, page, limit) {
  return moviesOf(await jdGet("/api/v1/movies/tags", { filter_by: "0:a:" + actorId, sort_by: "release", order_by: "desc", page, limit }));
}

async function listByCat(cat, filters, page) {
  const f = filters || {};
  switch (cat.kind) {
    case "playback": {
      if (page > 1) return [];
      return moviesOf(await jdGet("/api/v1/rankings/playback", { filter_by: "all", period: f.period || "daily" }));
    }
    case "rank": {
      if (page > 1) return [];
      return moviesOf(await jdGet("/api/v1/rankings", { type: cat.rtype, period: f.period || "daily" }));
    }
    case "ltx": {
      return await jdTagMovies({ tagId: "390", year: "", type: "all", singleType: "0", page, limit: PAGE_LIMIT });
    }
    case "latest": {
      return moviesOf(await jdLatest(f.type || cat.type || "all", page, PAGE_LIMIT));
    }
    case "top": {
      const t = JD_TYPE[f.type || "all"] || "all";
      const p = { start_rank: 1, ignore_watched: "false", page, limit: 30 };
      if (t === "all") { p.type = "all"; p.type_value = ""; }
      else { p.type = "video_type"; p.type_value = t; }
      return moviesOf(await jdGet("/api/v1/movies/top", p));
    }
    case "recommend": {
      if (page > 1) return [];
      return moviesOf(await jdGet("/api/v1/movies/recommend", { type: "0" }));
    }
    case "tag": {
      const tag = String(f.tag || ""), year = String(f.year || ""), type = String(f.type || "all"), main = String(f.main || "");
      if (!tag && !year && !main) return moviesOf(await jdLatest(type, page, PAGE_LIMIT));
      return await jdTagMovies({ tagId: tag, year, type, main, page, limit: PAGE_LIMIT });
    }
    case "actor": {
      const actor = String(f.actor || "");
      if (!actor) return moviesOf(await jdLatest("all", page, PAGE_LIMIT));
      return await jdActorMovies(actor, page, PAGE_LIMIT);
    }
    case "newactor": {
      const actor = String(f.actor || "");
      if (actor) return await jdActorMovies(actor, page, PAGE_LIMIT);
      if (page > 1) return [];
      const opts = await loadNewActorOptions();
      const ids = opts.map(o => o.value).filter(Boolean).slice(0, 9);
      if (!ids.length) return [];
      const seen = {}, all = [];
      for (const a of ids) {
        const ms = await soft(async () => await jdActorMovies(a, 1, 6));
        if (!Array.isArray(ms)) continue;
        for (const m of ms) {
          const id = String(m.id || "");
          if (!id || seen[id]) continue;
          seen[id] = 1;
          all.push(m);
        }
      }
      all.sort((a, b) => String(b.release_date || "").localeCompare(String(a.release_date || "")));
      return all.slice(0, PAGE_LIMIT);
    }
  }
  return [];
}

async function filtersFor(cat, cacheOnly) {
  let defs = null;
  if (cat.kind === "tag") defs = [
    { key: "tag", name: "题材", options: cacheOnly ? cachedOpts("tagopts_v1", FALLBACK_TAGS) : await loadTagOptions() }, MAIN_FILTER, YEAR_FILTER, TYPE_FILTER
  ];
  else if (cat.kind === "actor") defs = [{ key: "actor", name: "女优", options: cacheOnly ? cachedOpts("actoropts_v1", FALLBACK_ACTORS) : await loadActorOptions() }];
  else if (cat.kind === "newactor") defs = [{ key: "actor", name: "新人女优", options: cacheOnly ? cachedOpts("newactors_v1", FALLBACK_ACTORS) : await loadNewActorOptions() }];
  else if (cat.filters) defs = cat.filters;
  if (!defs) return null;
  return defs.map(d => ({
    key: d.key, name: d.name,
    value: d.options.map(o => ({ n: o.name, v: o.value }))
  }));
}

// ---------------- 115 加密栈 ----------------
function p115Utf8Encode(text) {
  const encoded = encodeURIComponent(text), bytes = [];
  for (let i = 0; i < encoded.length; i++) { if (encoded[i] === "%") { bytes.push(parseInt(encoded.slice(i + 1, i + 3), 16)); i += 2; } else bytes.push(encoded.charCodeAt(i)); }
  return new Uint8Array(bytes);
}
function p115Utf8Decode(bytes) { return decodeURIComponent(Array.from(bytes, b => "%" + b.toString(16).padStart(2, "0")).join("")); }
const P115_BASE64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
function p115Base64Encode(bytes) {
  let text = ""; for (let i = 0; i < bytes.length; i += 3) { const n = (bytes[i] << 16) | ((bytes[i + 1] || 0) << 8) | (bytes[i + 2] || 0);
    text += P115_BASE64[(n >>> 18) & 63] + P115_BASE64[(n >>> 12) & 63] + (i + 1 < bytes.length ? P115_BASE64[(n >>> 6) & 63] : "=") + (i + 2 < bytes.length ? P115_BASE64[n & 63] : "="); } return text;
}
function p115Base64Decode(text) {
  const clean = String(text).replace(/\s/g, ""); if (!/^[A-Za-z0-9+/]*={0,2}$/.test(clean) || clean.length % 4) throw new Error("115 加密响应 Base64 无效");
  const bytes = []; for (let i = 0; i < clean.length; i += 4) { const n = (P115_BASE64.indexOf(clean[i]) << 18) | (P115_BASE64.indexOf(clean[i + 1]) << 12) | ((P115_BASE64.indexOf(clean[i + 2]) & 63) << 6) | (P115_BASE64.indexOf(clean[i + 3]) & 63);
    bytes.push((n >>> 16) & 255); if (clean[i + 2] !== "=") bytes.push((n >>> 8) & 255); if (clean[i + 3] !== "=") bytes.push(n & 255); } return new Uint8Array(bytes);
}

const p115G_kts = new Uint8Array([
  0xf0, 0xe5, 0x69, 0xae, 0xbf, 0xdc, 0xbf, 0x8a,
  0x1a, 0x45, 0xe8, 0xbe, 0x7d, 0xa6, 0x73, 0xb8,
  0xde, 0x8f, 0xe7, 0xc4, 0x45, 0xda, 0x86, 0xc4,
  0x9b, 0x64, 0x8b, 0x14, 0x6a, 0xb4, 0xf1, 0xaa,
  0x38, 0x01, 0x35, 0x9e, 0x26, 0x69, 0x2c, 0x86,
  0x00, 0x6b, 0x4f, 0xa5, 0x36, 0x34, 0x62, 0xa6,
  0x2a, 0x96, 0x68, 0x18, 0xf2, 0x4a, 0xfd, 0xbd,
  0x6b, 0x97, 0x8f, 0x4d, 0x8f, 0x89, 0x13, 0xb7,
  0x6c, 0x8e, 0x93, 0xed, 0x0e, 0x0d, 0x48, 0x3e,
  0xd7, 0x2f, 0x88, 0xd8, 0xfe, 0xfe, 0x7e, 0x86,
  0x50, 0x95, 0x4f, 0xd1, 0xeb, 0x83, 0x26, 0x34,
  0xdb, 0x66, 0x7b, 0x9c, 0x7e, 0x9d, 0x7a, 0x81,
  0x32, 0xea, 0xb6, 0x33, 0xde, 0x3a, 0xa9, 0x59,
  0x34, 0x66, 0x3b, 0xaa, 0xba, 0x81, 0x60, 0x48,
  0xb9, 0xd5, 0x81, 0x9c, 0xf8, 0x6c, 0x84, 0x77,
  0xff, 0x54, 0x78, 0x26, 0x5f, 0xbe, 0xe8, 0x1e,
  0x36, 0x9f, 0x34, 0x80, 0x5c, 0x45, 0x2c, 0x9b,
  0x76, 0xd5, 0x1b, 0x8f, 0xcc, 0xc3, 0xb8, 0xf5
]);
const p115RSA_e = bnFromHex("8686980c0f5a24c4b9d43020cd2c22703ff3f450756529058b1cf88f09b8602136477198a6e2683149659bd122c33592fdb5ad47944ad1ea4d36c6b172aad6338c3bb6ac6227502d010993ac967d1aef00f0c8e038de2e4d3bc2ec368af2e9f10a6f1eda4f7262f136420c07c331b871bf139f74f3010e3c4fe57df3afb71683");
const p115RSA_n = bnFromHex("10001");

function bnTrim(a) {
  while (a.length > 1 && a[a.length - 1] === 0) a.pop();
  return a;
}
function bnFromHex(hex) {
  hex = String(hex).replace(/^0x/i, "");
  const limbs = [];
  for (let i = hex.length; i > 0; i -= 8) {
    limbs.push(parseInt(hex.slice(Math.max(0, i - 8), i), 16) >>> 0);
  }
  return bnTrim(limbs.length ? limbs : [0]);
}
function bnFromBytes(bytes) {
  const limbs = new Array(Math.ceil(bytes.length / 4) || 1).fill(0);
  for (let i = 0; i < bytes.length; i++) {
    const pos = bytes.length - 1 - i;
    limbs[pos >> 2] = (limbs[pos >> 2] | ((bytes[i] & 255) << ((pos & 3) * 8))) >>> 0;
  }
  return bnTrim(limbs);
}
function bnToBytes(value, length) {
  if (length == undefined) length = Math.max(1, Math.ceil(bnBitLength(value) / 8));
  const buffer = new Uint8Array(length);
  for (let i = 0; i < length; i++) {
    const bitPos = (length - 1 - i) * 8;
    const limb = value[bitPos >> 5] || 0;
    buffer[i] = (limb >>> (bitPos & 31)) & 255;
  }
  return buffer;
}
function bnCmp(a, b) {
  if (a.length !== b.length) return a.length > b.length ? 1 : -1;
  for (let i = a.length - 1; i >= 0; i--) {
    if (a[i] !== b[i]) return a[i] > b[i] ? 1 : -1;
  }
  return 0;
}
function bnAdd(a, b) {
  const n = Math.max(a.length, b.length);
  const out = new Array(n);
  let carry = 0;
  for (let i = 0; i < n; i++) {
    const sum = (a[i] || 0) + (b[i] || 0) + carry;
    out[i] = sum >>> 0;
    carry = sum > 0xFFFFFFFF ? 1 : 0;
  }
  if (carry) out.push(carry);
  return bnTrim(out);
}
function bnSub(a, b) {
  const out = new Array(a.length);
  let borrow = 0;
  for (let i = 0; i < a.length; i++) {
    let diff = (a[i] || 0) - (b[i] || 0) - borrow;
    if (diff < 0) {
      diff += 0x100000000;
      borrow = 1;
    } else {
      borrow = 0;
    }
    out[i] = diff >>> 0;
  }
  return bnTrim(out);
}
function bnBitLength(a) {
  if (a.length === 1 && a[0] === 0) return 0;
  return (a.length - 1) * 32 + (32 - Math.clz32(a[a.length - 1]));
}
function bnGetBit(a, i) {
  return (a[i >> 5] >>> (i & 31)) & 1;
}
function bnModAdd(a, b, m) {
  let sum = bnAdd(a, b);
  if (bnCmp(sum, m) >= 0) sum = bnSub(sum, m);
  return sum;
}
function bnModMul(a, b, m) {
  let res = [0];
  const bits = bnBitLength(b);
  for (let i = bits - 1; i >= 0; i--) {
    res = bnModAdd(res, res, m);
    if (bnGetBit(b, i)) res = bnModAdd(res, a, m);
  }
  return res;
}
function bnPow(base, exponent, modulus) {
  let result = [1];
  const bits = bnBitLength(exponent);
  for (let i = bits - 1; i >= 0; i--) {
    result = bnModMul(result, result, modulus);
    if (bnGetBit(exponent, i)) result = bnModMul(result, base, modulus);
  }
  return result;
}
function p115ToBytes(value, length) {
  return bnToBytes(value, length);
}
function p115FromBytes(bytes) {
  return bnFromBytes(bytes);
}
function* p115AccStep(start, stop, step = 1) {
  for (let i = start + step; i < stop; i += step) {
    yield [start, i, step];
    start = i;
  }
  if (start !== stop)
    yield [start, stop, stop - start];
}
function p115BytesXor(v1, v2) {
  const result = new Uint8Array(v1.length);
  for (let i = 0; i < v1.length; i++)
    result[i] = v1[i] ^ v2[i];
  return result;
}
function p115GenKey(randKey, skLen) {
  const xorKey = new Uint8Array(skLen);
  let length = skLen * (skLen - 1);
  let index = 0;
  for (let i = 0; i < skLen; i++) {
    const x = (randKey[i] + p115G_kts[index]) & 0xff;
    xorKey[i] = p115G_kts[length] ^ x;
    length -= skLen;
    index += skLen;
  }
  return xorKey;
}
function p115PadPkcs1V1_5(message) {
  const msg_len = message.length;
  const buffer = new Uint8Array(128);
  buffer.fill(0x02, 1, 127 - msg_len);
  buffer.set(message, 128 - msg_len);
  return p115FromBytes(buffer);
}
function p115Xor(src, key) {
  const buffer = new Uint8Array(src.length);
  const i = src.length & 0b11;
  if (i)
    buffer.set(p115BytesXor(src.subarray(0, i), key.subarray(0, i)));
  for (const [j, k] of p115AccStep(i, src.length, key.length))
    buffer.set(p115BytesXor(src.subarray(j, k), key), j);
  return buffer;
}
function p115Pow(base, exponent, modulus) {
  return bnPow(base, exponent, modulus);
}
function p115Encrypt(data) {
  if (typeof data === "string" || data instanceof String)
    data = p115Utf8Encode(data);
  const xorText = new Uint8Array(16 + data.length);
  xorText.set(p115Xor(
    p115Xor(data, new Uint8Array([0x8d, 0xa5, 0xa5, 0x8d])).reverse(),
    new Uint8Array([0x78, 0x06, 0xad, 0x4c, 0x33, 0x86, 0x5d, 0x18, 0x4c, 0x01, 0x3f, 0x46])
  ), 16);
  const cipherData = new Uint8Array(Math.ceil(xorText.length / 117) * 128);
  let start = 0;
  for (const [l, r] of p115AccStep(0, xorText.length, 117))
    cipherData.set(p115ToBytes(p115Pow(p115PadPkcs1V1_5(xorText.subarray(l, r)), p115RSA_n, p115RSA_e), 128), start, start += 128);
  return p115Base64Encode(cipherData);
}
function p115Decrypt(cipherData) {
  const cipher_data = p115Base64Decode(cipherData);
  let data = [];
  for (const [l, r] of p115AccStep(0, cipher_data.length, 128)) {
    const p = p115Pow(p115FromBytes(cipher_data.subarray(l, r)), p115RSA_n, p115RSA_e);
    const b = p115ToBytes(p);
    data.push(...b.subarray(b.indexOf(0) + 1));
  }
  data = new Uint8Array(data);
  const keyL = p115GenKey(data.subarray(0, 16), 12);
  const tmp = p115Xor(data.subarray(16), keyL).reverse();
  return p115Utf8Decode(p115Xor(tmp, new Uint8Array([0x8d, 0xa5, 0xa5, 0x8d])));
}

// ---------------- 115 网盘 ----------------
const P115_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 115Browser/36.0.0 Chromium/125.0";
const P115_MS = 15000;
const VIDEO_EXTS = ["mp4", "mkv", "avi", "mov", "ts", "m2ts", "webm", "wmv", "rmvb", "flv", "mpg", "mpeg"];
const CACHE_FOLDER_NAME = "AVDB-Streaming-Cache";

function p115Cookie() { return cfg("pan115_cookie"); }
function p115Headers() {
  const h = { "User-Agent": P115_UA, Referer: "https://115.com/" };
  const c = p115Cookie();
  if (c) h.Cookie = c;
  return h;
}
async function p115Get(url) {
  let res;
  try { res = await httpGet(url, p115Headers(), P115_MS); }
  catch (e1) { await sleep(500); res = await httpGet(url, p115Headers(), P115_MS); }
  const body = parseBody(res.text);
  if (!body) throw new Error("115 回包非 JSON");
  return body;
}
function normNum(s) { return String(s || "").toUpperCase().replace(/[^A-Z0-9]/g, ""); }
function isVideoFile(it) {
  if (!it || !it.fid) return false;
  const n = String(it.n || "");
  const dot = n.lastIndexOf(".");
  if (dot < 0) return false;
  return VIDEO_EXTS.indexOf(n.slice(dot + 1).toLowerCase()) >= 0;
}
function fileOf115(it) { return { fid: String(it.fid), pc: String(it.pc || ""), name: String(it.n || ""), size: Number(it.s) || 0 }; }

async function list115(cid, limit) {
  const url = "https://webapi.115.com/files?aid=1&cid=" + encodeURIComponent(cid) + "&o=user_ptime&asc=0&offset=0&limit=" + (limit || 60) + "&show_dir=1&format=json";
  const j = await p115Get(url);
  if (!j || j.state !== true || !Array.isArray(j.data)) throw new Error("115 目录读取失败");
  return j.data;
}
async function search115(kw, cid, limit) {
  const url = "https://webapi.115.com/files/search?search_value=" + encodeURIComponent(kw) + "&cid=" + encodeURIComponent(cid == null ? 0 : cid) + "&offset=0&limit=" + (limit || 100) + "&format=json&aid=1&show_dir=1&o=file_name&asc=1";
  const j = await p115Get(url);
  if (!j || j.state !== true || !Array.isArray(j.data)) throw new Error("115 搜索失败");
  return j.data;
}
async function findCacheCid() {
  const conf = cfg("offline_cid");
  if (conf) return conf;
  const c = cacheGetS("cachecid_v1");
  if (c) return c;
  if (!p115Cookie()) return "";
  const items = await soft(async () => await search115(CACHE_FOLDER_NAME, 0, 20));
  let cid = "";
  if (Array.isArray(items)) {
    for (const it of items) {
      if (it && it.cid && !it.fid && String(it.n || "") === CACHE_FOLDER_NAME) { cid = String(it.cid); break; }
    }
  }
  if (cid) cacheSetS("cachecid_v1", cid);
  return cid;
}
async function expand115Folder(cid) {
  const items = await soft(async () => await list115(cid, 80));
  if (!Array.isArray(items)) return [];
  let files = items.filter(isVideoFile).map(fileOf115);
  for (const it of items) {
    if (it && it.cid && !it.fid) {
      const sub = await soft(async () => await list115(String(it.cid), 80));
      if (Array.isArray(sub)) files = files.concat(sub.filter(isVideoFile).map(fileOf115));
    }
  }
  return files;
}
function rank115Files(files, number) {
  const nn = normNum(number);
  const big = files.filter(f => f.size >= 30 * 1048576);
  const pool = big.length ? big : files;
  const seen = {}, uniq = [];
  for (const f of pool) {
    if (!f.pc || seen[f.fid]) continue;
    seen[f.fid] = 1;
    uniq.push(f);
  }
  uniq.sort((a, b) => {
    const am = normNum(a.name).indexOf(nn) >= 0 ? 0 : 1, bm = normNum(b.name).indexOf(nn) >= 0 ? 0 : 1;
    if (am !== bm) return am - bm;
    return b.size - a.size;
  });
  return uniq.slice(0, 6);
}
async function match115(number) {
  if (!p115Cookie() || !number) return [];
  const nn = normNum(number);
  if (!nn) return [];
  const cid = await soft(async () => await findCacheCid());
  if (cid) {
    const items = await soft(async () => await list115(cid, 100));
    if (Array.isArray(items)) {
      let files = [];
      for (const it of items) {
        if (!it || normNum(it.n).indexOf(nn) < 0) continue;
        if (it.fid && isVideoFile(it)) files.push(fileOf115(it));
        else if (it.cid && !it.fid) files = files.concat(await expand115Folder(String(it.cid)));
      }
      const ranked = rank115Files(files, number);
      if (ranked.length) return ranked;
    }
  }
  const items = await soft(async () => await search115(number, 0, 100));
  if (!Array.isArray(items)) return [];
  let files = [], folders = 0;
  for (const it of items) {
    if (!it || normNum(it.n).indexOf(nn) < 0) continue;
    if (it.fid && isVideoFile(it)) files.push(fileOf115(it));
    else if (it.cid && !it.fid && folders < 3) { folders++; files = files.concat(await expand115Folder(String(it.cid))); }
  }
  return rank115Files(files, number);
}
async function submitOffline115(job) {
  if (!p115Cookie()) return { ok: false, why: "nocookie" };
  const cid = await findCacheCid();
  if (!cid) return { ok: false, why: "nocache" };
  const body = "url=" + encodeURIComponent(job.magnet) + "&wp_path_id=" + encodeURIComponent(cid) + "&cid=" + encodeURIComponent(cid);
  const res = await httpPost("https://115.com/web/lixian/?ct=lixian&ac=add_task_url", body,
    Object.assign(p115Headers(), { "Content-Type": "application/x-www-form-urlencoded" }), P115_MS);
  const j = parseBody(res.text);
  if (j && (j.state === true || j.status === 1 || j.status === "1" || j.status === true)) return { ok: true, why: "" };
  const msg = j && (j.error || j.message || j.msg || j.err_msg || j.error_msg || j.errmsg);
  if (j && (j.errcode === 10008 || j.errcode === "10008")) return { ok: false, why: "exists" };
  if (msg && String(msg).indexOf("任务已存在") >= 0) return { ok: false, why: "exists" };
  if (msg) return { ok: false, why: "fail", msg: String(msg) };
  return { ok: false, why: "fail", msg: "115 未返回确认结果，请稍后到 115 离线列表确认" };
}
async function downurl115(pc) {
  const encoded = p115Encrypt(JSON.stringify({ pickcode: pc }));
  const t = Math.floor(Date.now() / 1000);
  const res = await httpPost("https://proapi.115.com/app/chrome/downurl?t=" + t, "data=" + encodeURIComponent(encoded),
    Object.assign(p115Headers(), { "Content-Type": "application/x-www-form-urlencoded" }), P115_MS);
  const j = parseBody(res.text);
  if (!j || j.state !== true || typeof j.data !== "string") return null;
  const dec = JSON.parse(p115Decrypt(j.data));
  const keys = Object.keys(dec || {});
  const inner = keys.length ? dec[keys[0]] : null;
  if (!inner) return null;
  const u = typeof inner.url === "string" ? inner.url : (inner.url && inner.url.url) || "";
  if (!u) return null;
  const auth = inner.auth_cookie || (inner.url && inner.url.auth_cookie) || null;
  const headers = { "User-Agent": P115_UA };
  if (auth && auth.name && auth.value) headers.Cookie = auth.name + "=" + auth.value;
  return { url: u, headers };
}
async function video115(pc) {
  const j = await p115Get("https://webapi.115.com/files/video?pickcode=" + encodeURIComponent(pc));
  if (!j || j.state !== true || !j.video_url) return null;
  return { url: j.video_url };
}
async function play115(pc) {
  const d = await soft(async () => await downurl115(pc));
  if (d) return { url: d.url, headers: d.headers };
  const v = await soft(async () => await video115(pc));
  if (v) return { url: v.url, headers: p115Headers() };
  throw new Error("115 取链失败：直链与 HLS 均不可用，请检查 115 Cookie 是否有效");
}

// ---------------- 配合站 ----------------
const CLEAN_WORKER_B64 = "aHR0cHM6Ly9jbGVhbi41NTY4OTk5LmNjLmNk";
const CLEAN_HOSTS = {};
function maybeClean(url) {
  try {
    const host = (String(url).match(/^https?:\/\/([^\/]+)/i) || [])[1] || "";
    if (!CLEAN_HOSTS[host]) return url;
    return b64uDecode(CLEAN_WORKER_B64) + "/clean?k=860c99a9fe63f92c8c3c51c7332ffd6c&u=" + encodeURIComponent(url);
  } catch (_) { return url; }
}
async function siteGet(url, headers, ms) {
  const res = await httpGet(url, Object.assign({ "User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8" }, headers || {}), ms);
  return { status: res.status, text: typeof res.text === "string" ? res.text : "", finalUrl: res.url || url };
}
function escRe(s) { return String(s).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

// ---- GetAV ----
const GETAV_HOSTS = ["https://getav.net", "https://getav.me", "https://getav.live", "https://getav.co", "https://getav.top"];
function getavAbsStream(u) { u = decodeEntities(String(u || "").trim()); if (!u) return ""; if (u.indexOf("//") === 0) return "https:" + u; if (u.charAt(0) === "/") return "https://static.worldstatic.com" + u; return u; }
function getavQRank(s) { const v = String(s || "").toLowerCase(); if (v.indexOf("4k") >= 0 || v.indexOf("2160") >= 0) return 2160; const m = v.match(/(\d{3,4})p/); return m ? parseInt(m[1], 10) : 0; }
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
  for (const vs of (data.videoSources || [])) { const u = getavAbsStream(vs && vs.url); if (u) all.push({ rank: getavQRank(vs.type), ver: getavVer(vs.type), pri: Number((vs && vs.priority) || 0), url: u }); }
  if (data.localM3u8Path4k) all.push({ rank: 2160, ver: "", pri: -1, url: getavAbsStream(data.localM3u8Path4k) });
  if (data.localM3u8Path) all.push({ rank: 1080, ver: "", pri: -1, url: getavAbsStream(data.localM3u8Path) });
  if (data.localM3u8PathCn) all.push({ rank: 1080, ver: "中字", pri: -1, url: getavAbsStream(data.localM3u8PathCn) });
  if (data.localM3u8PathUc) all.push({ rank: 720, ver: "流出", pri: -1, url: getavAbsStream(data.localM3u8PathUc) });
  const byKey = {};
  for (const c of all) { if (!c.url) continue; const k = c.rank + "|" + c.ver; if (!byKey[k] || byKey[k].pri < c.pri) byKey[k] = c; }
  const tiers = Object.keys(byKey).map((k) => byKey[k]).sort((a, b) => (b.rank - a.rank) || (b.pri - a.pri));
  for (const t of tiers) t.label = getavLabel(t.rank, t.ver);
  return tiers;
}
async function getavApiOn(host, lower, ms) {
  const r = await siteGet(host + "/api/movies/" + encodeURIComponent(lower), { "Accept": "application/json", "Referer": host + "/zh" }, ms);
  if (r.status !== 200) return null;
  const body = parseBody(r.text);
  const data = body && body.data;
  if (!data || typeof data !== "object") return null;
  const tiers = getavTiers(data);
  return tiers.length ? { host, tiers } : null;
}
async function probeGetav(number) {
  const lower = String(number || "").toLowerCase();
  if (!lower) return null;
  const itemKey = "getav_item_" + lower;
  const cachedItem = cacheGetJ(itemKey, 120);
  if (cachedItem && cachedItem.tiers && cachedItem.tiers.length) return cachedItem;
  const cached = cacheGetS("getav_host");
  const hosts = [];
  if (cached) hosts.push(cached);
  for (const host of GETAV_HOSTS) if (hosts.indexOf(host) < 0) hosts.push(host);
  const tasks = hosts.map(async (host) => {
    const hit = await soft(async () => await getavApiOn(host, lower, 4000));
    return hit ? { host, hit } : null;
  });
  const first = await new Promise((resolve) => {
    let left = tasks.length;
    let done = false;
    if (!left) { resolve(null); return; }
    tasks.forEach((task) => {
      task.then((r) => {
        if (done) return;
        if (r && r.hit) { done = true; resolve(r); return; }
        if (--left === 0) resolve(null);
      }).catch(() => {
        if (done) return;
        if (--left === 0) resolve(null);
      });
    });
  });
  if (first && first.hit) {
    cacheSetS("getav_host", first.host);
    cacheSetJ(itemKey, first.hit, 120);
    return first.hit;
  }
  return null;
}
function getavM3u8Suffix(u) { u = String(u || ""); if (/\.m3u8(?:[?#]|$)/i.test(u)) return u; const i = u.search(/[?#]/); const p = i < 0 ? u : u.slice(0, i), rest = i < 0 ? "" : u.slice(i); return (/\.txt$/i.test(p) ? p.replace(/\.txt$/i, ".m3u8") : p + ".m3u8") + rest; }
async function playGetav(ref) {
  let url = String(ref.url || "");
  if (!url && ref.number) { const hit = await soft(async () => await probeGetav(ref.number)); if (hit && hit.tiers && hit.tiers.length) url = hit.tiers[0].url; }
  if (!url) throw new Error("GetAV 取链失败，请稍后重试");
  url = getavM3u8Suffix(url);
  return { parse: 0, url: maybeClean(url), header: { "User-Agent": UA } };
}

// ---- 123AV ----
const AV123_HOST = "https://123av.com";
async function probe123(number) {
  const lower = String(number || "").toLowerCase();
  if (!lower) return null;
  const r = await siteGet(AV123_HOST + "/cn/search?keyword=" + encodeURIComponent(number), { "Referer": AV123_HOST + "/" }, 6000);
  if (r.status !== 200 || !r.text) return null;
  const needle = "/cn/v/" + lower;
  let at = r.text.indexOf(needle);
  while (at !== -1) {
    const next = r.text.charAt(at + needle.length);
    if (next === "\"" || next === "'" || next === "?" || next === "#") return { slug: lower };
    at = r.text.indexOf(needle, at + 1);
  }
  return null;
}
async function play123(slug) {
  const pageUrl = AV123_HOST + "/cn/v/" + slug;
  const res = await siteGet(pageUrl, { "Referer": AV123_HOST + "/cn/" }, 12000);
  const html = res.text || "";
  if (!html) throw new Error("123AV 详情页拉取失败");
  let playUrl = "";
  const pjM = html.match(/x-data="player\(JSON\.parse\('([\s\S]*?)'\)/);
  if (pjM) {
    try {
      const clean = pjM[1].replace(/\\u([0-9a-fA-F]{4})/g, (mm, h) => String.fromCharCode(parseInt(h, 16))).replace(/\\\//g, "/").replace(/\\'/g, "'");
      const eps = JSON.parse(clean);
      if (Array.isArray(eps)) for (const ep of eps) { const u = String((ep && ep.url) || "").trim().replace(/\\\//g, "/").replace(/\\/g, ""); if (u) { playUrl = u; break; } }
    } catch (_) {}
  }
  if (!playUrl) {
    const urls = html.match(/["'](https?:\\?\/\\?\/[^"']*(?:javplayer|player|embed|\.m3u8)[^"']*)["']/g) || [];
    for (const raw of urls) { const u = raw.replace(/^["']|["']$/g, "").replace(/\\\//g, "/").replace(/\\/g, ""); if (u) { playUrl = u; break; } }
  }
  if (!playUrl) throw new Error("123AV 未找到播放地址");
  if (/\.(m3u8|mp4|flv|mpd)(\?|$)/i.test(playUrl) || playUrl.indexOf("index.png") >= 0) {
    return { parse: 0, url: maybeClean(playUrl), header: { "User-Agent": UA, "Referer": AV123_HOST + "/cn/" } };
  }
  const inner = await soft(async () => await siteGet(playUrl, { "Referer": pageUrl }, 12000));
  if (inner && inner.text) {
    const m3 = inner.text.match(/["'](https?:\/\/[^"']+\.m3u8[^"']*)["']/i);
    if (m3) return { parse: 0, url: maybeClean(m3[1].replace(/\\\//g, "/")), header: { "User-Agent": UA, "Referer": playUrl } };
    const mp4s = inner.text.match(/["'](https?:\/\/[^"']+\.mp4[^"']*)["']/gi) || [];
    for (const raw of mp4s) { const u = raw.replace(/^["']|["']$/g, ""); if (!/sample|preview|trailer/i.test(u)) return { parse: 0, url: u.replace(/\\\//g, "/"), header: { "User-Agent": UA, "Referer": playUrl } }; }
  }
  const em = playUrl.match(/^(https?:\/\/[^\/]+)\/e\/([a-zA-Z0-9_]+)/i);
  if (em) {
    const q = playUrl.indexOf("?") >= 0 ? playUrl.slice(playUrl.indexOf("?")) + "&" : "?";
    const apiRes = await soft(async () => await siteGet(em[1] + "/stream" + q + "id=" + em[2], { "Referer": playUrl }, 12000));
    const data = apiRes && parseBody(apiRes.text);
    const stream = data && data.media && data.media.stream;
    if (stream) return { parse: 0, url: maybeClean(String(stream).replace(/\\\//g, "/")), header: { "User-Agent": UA, "Referer": playUrl } };
  }
  throw new Error("123AV 取链失败，请稍后重试");
}
async function measureLabel(ckPrefix, playFn, arg, headers) {
  const ck = ckPrefix + arg;
  const cached = cacheGetJ(ck, 86400);
  if (cached !== null && cached !== undefined) return cached === "-" ? "" : String(cached);
  let label = "";
  try {
    const r = await playFn(arg);
    const u = r && r.url;
    if (u && u.indexOf(".m3u8") >= 0) {
      const pl = await siteGet(u, (r && r.header) || headers || {}, 3000);
      const text = (pl && pl.text) || "";
      let max = 0;
      const re = /RESOLUTION=\d+x(\d+)/g;
      let mm;
      while ((mm = re.exec(text)) !== null) { const h = parseInt(mm[1], 10); if (h > max) max = h; }
      label = max ? (max >= 2160 ? "4K" : max + "P") : "";
    }
  } catch (_) { label = ""; }
  cacheSetJ(ck, label || "-", label ? 86400 : 1800);
  return label || "";
}

// ---- MissAV ----
const MISSAV_SEARCH_HOST = "https://www.missav06.net";
async function probeMissav(number) {
  const lower = String(number || "").toLowerCase();
  if (!lower) return null;
  const r = await siteGet(MISSAV_SEARCH_HOST + "/dm247/cn/search/" + encodeURIComponent(number), { "Referer": MISSAV_SEARCH_HOST + "/" }, 10000);
  if (r.status !== 200 || !r.text || r.text.indexOf("Just a moment") >= 0) return null;
  const re = new RegExp("/(?:dm\\d+/)?cn/" + escRe(lower) + "[\"'?#]");
  return re.test(r.text) ? { slug: lower } : null;
}
function extractSurritUuid(html) {
  const src = String(html || "");
  const h = src.match(/hls\.loadSource\(["']https?:\/\/[^\/]+\/([a-f0-9-]{36})\/playlist\.m3u8["']\)/);
  if (h) return h[1];
  const ub = src.match(/urls:\s*\[\s*["']([^"']+)["']/);
  if (ub) {
    const link = ub[1];
    if (link.indexOf("sample") < 0 && link.indexOf("preview") < 0) { const u = link.match(/([a-f0-9-]{36})/); if (u) return u[1]; }
  }
  const scripts = [];
  const sRe = /<script[^>]*>([\s\S]*?)<\/script>/gi;
  let sm;
  while ((sm = sRe.exec(src)) !== null) scripts.push(sm[1]);
  for (const sc of scripts) {
    if ((sc.indexOf("surrit.com") >= 0 || sc.indexOf("sixyik.com") >= 0) && sc.indexOf("sample") < 0) {
      const uuids = sc.match(/[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}/g) || [];
      for (const u of uuids) {
        const pos = sc.indexOf(u);
        const around = sc.slice(Math.max(0, pos - 40), Math.min(sc.length, pos + 60));
        if (["user_uuid", "sample", "preview", "thumbnail", "recombee"].every((b) => around.indexOf(b) < 0)) return u;
      }
    }
  }
  const cands = src.match(/https?:\/\/(?:surrit\.com|sixyik\.com)\/([a-f0-9-]{36})\/(?:playlist\.m3u8)?/g) || [];
  for (const c of cands) {
    const u = c.match(/([a-f0-9-]{36})/)[1];
    const pos = src.indexOf(c);
    if (src.slice(Math.max(0, pos - 30), Math.min(src.length, pos + 60)).indexOf("sample") < 0) return u;
  }
  return "";
}
async function playMissav(slug) {
  const hosts = ["https://missav.ws", "https://www.missav06.net", "https://www.thisav.my"];
  let uuid = "";
  for (const h of hosts) {
    const r = await soft(async () => await siteGet(h + "/dm247/cn/" + slug, { "Referer": h + "/" }, 10000));
    if (r && r.status === 200 && (r.text || "").length > 3000) { uuid = extractSurritUuid(r.text); if (uuid) break; }
  }
  if (!uuid) throw new Error("MissAV 取链失败，请稍后重试");
  return { parse: 0, url: maybeClean("https://surrit.com/" + uuid + "/playlist.m3u8"), header: { "User-Agent": UA, "Referer": "https://missav.ws/", "Origin": "https://missav.ws" } };
}
const MISSAV_OFFICIAL_API = "https://tvboxsaber.dpdns.org/mmv/";
async function mmvFind(number) {
  const lower = String(number || "").toLowerCase();
  if (!lower) return null;
  const ck = "mmv_item_" + lower;
  const cached = cacheGetJ(ck, 86400);
  if (cached && typeof cached === "object") return cached;
  const api = async (params) => {
    const r = await siteGet(MISSAV_OFFICIAL_API + "?" + params, { "Accept": "application/json" }, 12000);
    return parseBody(r.text);
  };
  let item = null;
  let j = await soft(async () => await api("ac=detail&ids=" + encodeURIComponent(lower)));
  item = j && Array.isArray(j.list) && j.list[0];
  if (!item) {
    j = await soft(async () => await api("ac=list&wd=" + encodeURIComponent(number)));
    const list = (j && Array.isArray(j.list)) ? j.list : [];
    const hit = list.find((x) => String((x && x.vod_id) || "").toLowerCase() === lower)
      || list.find((x) => String((x && x.vod_name) || "").toUpperCase().indexOf(String(number).toUpperCase()) >= 0)
      || list[0];
    if (hit && hit.vod_id) {
      j = await soft(async () => await api("ac=detail&ids=" + encodeURIComponent(String(hit.vod_id))));
      item = j && Array.isArray(j.list) && j.list[0];
    }
  }
  if (item) cacheSetJ(ck, item, 86400);
  return item || null;
}
async function playMissavOfficial(number) {
  try {
    const item = await mmvFind(number);
    if (!item) throw new Error("MissAV官方 未找到该片");
    const parts = String(item.vod_play_url || "").split("#");
    const pick = (label) => {
      for (const part of parts) {
        const at = part.indexOf("$");
        if (at > 0 && part.slice(0, at).toUpperCase().indexOf(label) >= 0) return part.slice(at + 1);
      }
      return "";
    };
    const url = pick("1080") || pick("720");
    if (!url) throw new Error("MissAV官方 暂无可用播放地址");
    return { parse: 0, url: maybeClean(url), header: { "User-Agent": UA } };
  } catch (e) {
    const hit = await probeGetav(number);
    if (hit && hit.tiers && hit.tiers.length) return await playGetav({ number, url: hit.tiers[0].url });
    throw e;
  }
}

// ---- KanAV ----
const KANAV_HOSTS = ["https://kanav.info", "https://kanav.ad"];
function kanavFindHit(text, number) {
  const src = String(text || "");
  const re = new RegExp("<a[^>]+href=[\"'](/index\\.php/vod/play/[^\"']+)[\"'][^>]*>(?:\\s*<[^>]+>)*\\s*" + escRe(number) + "(?![A-Za-z0-9-])", "i");
  const m = src.match(re);
  if (!m) return null;
  const itemStart = src.lastIndexOf("video-item", m.index);
  const win = src.slice(itemStart >= 0 ? itemStart : Math.max(0, m.index - 1600), m.index + 200);
  const b = win.match(/<span class="model-view-left">([^<]{1,12})<\/span>/);
  return { playPath: m[1], badge: b ? b[1].trim() : "" };
}
async function kanavSearchOn(host, number, ms) {
  const r = await siteGet(host + "/index.php/vod/search.html?wd=" + encodeURIComponent(number), { "Referer": host + "/" }, ms);
  if (r.status !== 200 || !r.text || r.text.indexOf("Just a moment") >= 0) return null;
  const hit = kanavFindHit(r.text, number);
  return hit ? { host, playPath: hit.playPath, badge: hit.badge } : null;
}
async function probeKanav(number) {
  if (!number) return null;
  for (const h of KANAV_HOSTS) {
    const hit = await soft(async () => await kanavSearchOn(h, number, 5000));
    if (hit) return hit;
  }
  return null;
}
function kanavB64Decode(s) {
  let clean = String(s || "").replace(/-/g, "+").replace(/_/g, "/").replace(/\s/g, "");
  while (clean.length % 4) clean += "=";
  return p115Base64Decode(clean);
}
async function playKanav(ref) {
  const pref = [];
  for (const h of [KANAV_HOSTS[0], String(ref.host || "")].concat(KANAV_HOSTS)) { if (h && pref.indexOf(h) < 0) pref.push(h); }
  let r = null;
  for (const h of pref) {
    const rr = await soft(async () => await siteGet(h + ref.playPath, { "Referer": h + "/" }, 12000));
    if (rr && rr.status === 200 && rr.text) { r = rr; break; }
  }
  const html = (r && r.text) || "";
  const m = html.match(/player_aaaa=(\{[\s\S]*?\})\s*<\/script>/) || html.match(/player_aaaa=(\{[\s\S]*?\});/);
  if (!m) throw new Error("KanAV 播放页解析失败");
  let conf = null;
  try { conf = JSON.parse(m[1]); } catch (_) {}
  if (!conf) throw new Error("KanAV 播放页解析失败");
  let url = String(conf.url || "");
  if (!url) throw new Error("KanAV 未找到播放地址");
  try {
    const enc = Number(conf.encrypt || 0);
    if (enc === 2) url = decodeURIComponent(p115Utf8Decode(kanavB64Decode(decodeURIComponent(url))));
    else if (enc === 1) url = decodeURIComponent(url);
  } catch (_) { throw new Error("KanAV 播放地址解码失败"); }
  if (!/^https?:\/\//i.test(url)) throw new Error("KanAV 播放地址异常");
  return { parse: 0, url: maybeClean(url), header: { "User-Agent": UA, "Referer": "https://kanav.ad/" } };
}

// ---------------- 详情 ----------------
function magnetName(prefix, name, sizeStr, cnsub, hd, date) {
  const parts = [prefix + " " + (name || "磁力")];
  if (sizeStr) parts.push(sizeStr);
  if (cnsub) parts.push("中字");
  if (hd) parts.push("高清");
  if (date) parts.push(date);
  return trim(parts.join("｜"), 72);
}

const DETAIL_MS = 10000;

async function buildDetail(id, numberHint) {
  const number0 = String(numberHint || "");
  const detailP = soft(async () => await jdGet("/api/v4/movies/" + encodeURIComponent(id), {}, DETAIL_MS));
  const magP = soft(async () => await jdGet("/api/v1/movies/" + encodeURIComponent(id) + "/magnets", {}, DETAIL_MS));
  const revP = soft(async () => await jdGet("/api/v1/movies/" + encodeURIComponent(id) + "/reviews", { page: 1, limit: 5 }, DETAIL_MS));
  const officialP = number0 ? soft(async () => await mmvFind(number0)) : Promise.resolve(null);
  const [data, magData, revData, officialItem] = await Promise.all([detailP, magP, revP, officialP]);
  const m = (data && data.movie) || {};
  const detailDown = !m.id;
  if (detailDown) {
    m.id = id;
    const cc = cacheGetJ("card_" + id, 7 * 86400);
    if (cc) {
      if (!m.title && cc.t) m.title = cc.t;
      if (!m.cover_url && cc.p) m.cover_url = cc.p;
      if (!m.number && cc.n) m.number = cc.n;
    }
  }
  const number = m.number || number0 || "";

  const lines = [];
  if (detailDown) lines.push("（JavDB 详情暂不可用，已先列出匹配到的资源，稍后刷新可重试）");
  lines.push(["番号：" + (number || "-"), "发行：" + (m.release_date || "-"), "时长：" + (m.duration ? m.duration + "分钟" : "-"),
    "评分：" + (m.score || "-") + (m.reviews_count ? "（" + m.reviews_count + "人评）" : "")].join("｜"));
  const meta2 = [];
  if (m.maker_name) meta2.push("厂牌：" + m.maker_name);
  if (m.director_name) meta2.push("导演：" + m.director_name);
  if (m.series_name) meta2.push("系列：" + m.series_name);
  if (meta2.length) lines.push(meta2.join("｜"));
  const actorNames = (m.actors || []).map(a => a && a.name).filter(Boolean);
  if (actorNames.length) lines.push("演员：" + actorNames.join("、"));
  const tagNames = (m.tags || []).map(t => t && t.name).filter(Boolean);
  if (tagNames.length) lines.push("分类：" + tagNames.join("、"));
  let summary = decodeEntities(String(m.summary || "").trim());
  const emptySummary = !summary || /^(这里什么都没有|這裡什麼都沒有|暂无简介|暫無簡介|无简介|無簡介)/i.test(summary);
  if (emptySummary && officialItem) {
    const od = decodeEntities(String(officialItem.vod_content || "").trim());
    if (od) summary = od;
  }
  const stillEmpty = !summary || /^(这里什么都没有|這裡什麼都沒有|暂无简介|暫無簡介|无简介|無簡介)/i.test(summary);
  lines.push("简介：" + (stillEmpty ? "原站暂无简介" : summary));
  if (Array.isArray(m.preview_images) && m.preview_images.length) lines.push("预告图：" + m.preview_images.length + "张");
  lines.push("想看：" + (m.want_watch_count || 0) + "｜看过：" + (m.watched_count || 0) + "｜评论：" + (m.comments_count || 0) + "｜磁力：" + (m.magnets_count || 0));
  if (number) lines.push("播放顺序：MissAV 官方 1080P（无则 720P）→ 自制 GetAV 最高画质（4K 优先，无则 1080P/720P）；均无资源时只显示简介");
  const reviews = revData && Array.isArray(revData.reviews) ? revData.reviews : [];
  if (reviews.length) {
    lines.push("");
    for (const r of reviews.slice(0, 5)) {
      const content = decodeEntities(String((r && r.content) || "").replace(/\s+/g, " ").trim());
      if (!content) continue;
      lines.push((r.username || "匿名") + " ★" + (r.score || "-") + "（赞" + (r.likes_count || 0) + "）：" + trim(content, 120));
    }
  }

  const magEps = [];
  const magLinks = [];
  const magSeen = {};
  const magKeyOf = (link, hash) => {
    const h = String(hash || "").toLowerCase() || ((String(link || "").match(/btih:([a-z0-9]+)/i) || [])[1] || "").toLowerCase();
    return h || String(link || "");
  };
  const pushMag = (prefix, name, sizeStr, cnsub, hd, date, link, sizeBytes) => {
    const display = magnetName(prefix, name, sizeStr, cnsub, hd, date);
    magEps.push({
      name: display,
      id: epId("magnet", { id, number, magnet: link || "", magName: name || "", sizeMb: sizeBytes ? Math.round(sizeBytes / 1048576) : 0 })
    });
    if (link) magLinks.push({ name: display, link: String(link) });
  };
  if (magData) {
    (magData.magnets || []).slice(0, 30).forEach((g) => {
      const link = g.magnet_url || g.magnet || g.url || (g.hash ? "magnet:?xt=urn:btih:" + g.hash : "");
      if (!link) return;
      const sizeBytes = g.size_bytes || (g.size ? Math.round(Number(g.size) * 1048576) : 0);
      const k = magKeyOf(link, g.hash);
      if (magSeen[k]) return;
      magSeen[k] = 1;
      pushMag("[线上]", g.name, fmtSize(sizeBytes), g.cnsub, g.hd, g.created_at, link, sizeBytes);
    });
  }
  if (magLinks.length) {
    lines.push("");
    lines.push("磁力链接（" + magLinks.length + " 条）：");
    for (let i = 0; i < magLinks.length; i++) {
      lines.push((i + 1) + ". " + magLinks[i].name);
      lines.push(magLinks[i].link);
    }
  }

  const groups = [];
  if (number) {
    groups.push({ name: "MissAV", eps: [{ name: "正片 · 自动（1080P优先）", id: epId("missavoff", { id, number }) }] });
    groups.push({ name: "GetAV", eps: [{ name: "正片 · 自动（最高画质优先）", id: epId("getav", { id, number }) }] });
    groups.push({ name: "123AV", eps: [{ name: "正片", id: epId("av123", { id, number, slug: String(number).toLowerCase() }) }] });
    groups.push({ name: "KanAV", eps: [{ name: "正片", id: epId("kanav", { id, number }) }] });
  }
  if (magEps.length) groups.push({ name: "115离线", eps: magEps });
  if (magLinks.length) {
    groups.push({
      name: "磁力",
      eps: magLinks.map((m) => ({ name: m.name, id: epId("maglink", { id, number, magnet: m.link }) }))
    });
  }
  if (m.has_preview_video) groups.push({ name: "预告片", eps: [{ name: "预告片", id: epId("preview", { id }) }] });
  if (!groups.length) groups.push({ name: "简介", eps: [{ name: "仅简介", id: epId("info", { id, msg: "暂无可播放线路，仅显示简介" }) }] });

  return {
    vod_id: number ? id + "@" + number : id,
    vod_name: m.title || m.origin_title || number || id,
    vod_pic: posterOf(m.cover_url || m.thumb_url || ""),
    vod_year: m.release_date ? String(m.release_date).slice(0, 4) : "",
    vod_remarks: [number, m.release_date || "", m.duration ? m.duration + "分钟" : ""].filter(Boolean).join(" · "),
    vod_actor: actorNames.join(","),
    vod_director: m.director_name || m.maker_name || "",
    vod_content: lines.join("\n"),
    vod_play_from: groups.map(g => g.name).join("$$$"),
    vod_play_url: groups.map(g => g.eps.map(e => e.name + "$" + e.id).join("#")).join("$$$")
  };
}

async function submitMagnetWait(job) {
  const r = await soft(async () => await submitOffline115(job));
  if (r && (r.ok || r.why === "exists")) {
    if (job.number) {
      const t0 = Date.now();
      while (Date.now() - t0 < 15000) {
        const files = await soft(async () => await match115(job.number));
        if (files && files.length) return files[0].pc;
        if (Date.now() - t0 >= 12000) break;
        await sleep(3000);
      }
    }
    throw new Error("已提交 115 离线下载，完成后刷新详情即可播放");
  }
  if (r && r.why === "nocookie") throw new Error("115 离线提交需要 115 Cookie：请在 Site.ext 里添加 pan115_cookie");
  if (r && r.why === "nocache") throw new Error("未找到 AVDB-Streaming-Cache 目录：请在 115 里确认该目录存在，或在 Site.ext 里添加 offline_cid");
  if (r && r.why === "fail" && r.msg) throw new Error("115 离线提交失败：" + r.msg);
  throw new Error("115 离线提交失败，请稍后重试");
}

async function playRef(kind, ref) {
  const id = String(ref.id || "");
  switch (kind) {
    case "preview": {
      const d = await soft(async () => await jdGet("/api/v4/movies/" + encodeURIComponent(id), {}));
      const u = d && d.movie && d.movie.preview_video_url;
      if (u) return { parse: 0, url: u, header: { "User-Agent": UA } };
      throw new Error("预告片地址暂不可用，请稍后重试");
    }
    case "p115": {
      if (!p115Cookie()) throw new Error("请先在 Site.ext 里添加 pan115_cookie（115 Cookie）");
      const r = await play115(String(ref.pc));
      return { parse: 0, url: r.url, header: r.headers };
    }
    case "magnet": {
      const number = ref.number || "";
      if (number && p115Cookie()) {
        const files = await soft(async () => await match115(number));
        if (files && files.length) {
          const r = await play115(files[0].pc);
          return { parse: 0, url: r.url, header: r.headers };
        }
      }
      if (!ref.magnet) throw new Error("这条候选没有可提交的链接，换一条试试");
      const landedPc = await submitMagnetWait({ magnet: ref.magnet, number, magName: ref.magName || "", sizeMb: ref.sizeMb || 0 });
      if (landedPc) {
        const r = await play115(String(landedPc));
        return { parse: 0, url: r.url, header: r.headers };
      }
      throw new Error("115 离线提交失败，请稍后重试");
    }
    case "maglink": {
      if (!ref.magnet) throw new Error("这条候选没有可用的磁力链接，换一条试试");
      return { parse: 0, url: String(ref.magnet), header: { "User-Agent": UA } };
    }
    case "getav": return await playGetav(ref);
    case "missavoff": return await playMissavOfficial(ref.number || ref.slug);
    case "av123": return await play123(ref.slug || String(ref.number || "").toLowerCase());
    case "missav": return await playMissav(ref.slug);
    case "kanav": {
      if (ref.host && ref.playPath) return await playKanav(ref);
      const hit = await probeKanav(ref.number);
      if (!hit) throw new Error("KanAV 未找到该片");
      return await playKanav(hit);
    }
    case "info": throw new Error(ref.msg || "说明条，无播放内容");
  }
  throw new Error("未知播放类型：" + kind);
}

// ---------------- 蜘蛛主体 ----------------
function pageResult(page, movies, limit) {
  const list = movies.map(cardOf);
  return {
    page,
    pagecount: list.length >= (limit || PAGE_LIMIT) ? page + 1 : page,
    limit: limit || PAGE_LIMIT,
    list
  };
}

export default class AVDB extends Spider {
  async init(extend) {
    ensureHost(this);
    let obj = {};
    if (extend && typeof extend === "object") obj = extend;
    else if (typeof extend === "string" && extend.trim()) {
      try { obj = JSON.parse(extend); } catch (_) { obj = {}; }
    }
    CFG = Object.assign({}, DEFAULT_CFG, (obj && typeof obj === "object" && !Array.isArray(obj)) ? obj : {});
  }

  async proxy(params) {
    ensureHost(this);
    try {
      const p = params || {};
      const raw = p.url || p.u || "";
      if (!raw) return [400, "text/plain", "missing url", {}];
      const target = /^https?:\/\//i.test(raw) ? raw : unb64url(raw);
      if (!/^https?:\/\//i.test(target)) return [400, "text/plain", "bad url", {}];
      const host = (((/^https?:\/\/([^/?#]+)/i.exec(target) || [])[1]) || "").toLowerCase();
      if (!/(^|\.)mllsh\.com$/.test(host)) return [403, "text/plain", "host not allowed", {}];
      if (!NET || !NET.req) return [500, "text/plain", "net unavailable", {}];
      const r = await NET.req(target, {
        method: "GET",
        headers: { "User-Agent": UA, Accept: "image/avif,image/webp,image/apng,image/*,*/*;q=0.8" },
        timeout: 20000,
        callTimeout: 20000,
        buffer: 3
      });
      if (!r) throw new Error("no response");
      if (r.error) throw new Error(String(r.error));
      if (Number(r.code) !== 200) throw new Error("HTTP " + r.code);
      let bytes = toBytes(r.content);
      let mime = imageMime(bytes);
      if (!mime) {
        const plain = decodeCover(bytes);
        const m2 = imageMime(plain);
        if (m2) { bytes = plain; mime = m2; }
      }
      if (!mime) return [502, "text/plain", "not image", {}];
      return [200, mime, Array.from(bytes), { "Cache-Control": "public, max-age=86400" }];
    } catch (e) {
      console.log("avdb proxy " + errText(e));
      return [502, "text/plain", errText(e), {}];
    }
  }

  async homeContent(filter) {
    ensureHost(this);
    const hasAcct = !!(cfg("javdb_token") || (cfg("javdb_user") && cfg("javdb_pass")));
    const guestCats = { latest: 1, recommend: 1, tag: 1, actor: 1 };
    const visible = CATS.filter(c => hasAcct || guestCats[c.id]);
    const classes = visible.map(c => ({ type_id: c.id, type_name: c.name }));
    const filters = {};
    for (const c of visible) {
      const f = await soft(async () => await filtersFor(c, true));
      if (f && f.length) filters[c.id] = f;
    }
    return { class: classes, filters };
  }

  async homeVideoContent() {
    ensureHost(this);
    const data = await jdLatest("all", 1, PAGE_LIMIT);
    return { list: moviesOf(data).map(cardOf) };
  }

  async categoryContent(tid, pg, filter, extend) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    let cat = null;
    for (const c of CATS) if (c.id === String(tid)) { cat = c; break; }
    if (!cat) cat = CATS[6];
    const movies = await listByCat(cat, extend || filter || {}, page);
    const limit = cat.kind === "top" ? 30 : PAGE_LIMIT;
    const single = cat.kind === "playback" || cat.kind === "rank" || cat.kind === "recommend";
    const list = movies.map(cardOf);
    return { page, pagecount: single ? 1 : (list.length >= limit ? page + 1 : page), limit, list };
  }

  async searchContent(wd, _quick, pg) {
    ensureHost(this);
    const page = Math.max(1, parseInt(pg, 10) || 1);
    const keyword = String(wd == null ? "" : wd).trim();
    if (!keyword) return { page, pagecount: 0, list: [] };
    const data = await jdGet("/api/v2/search", { q: keyword, type: "movie", movie_type: "all", movie_sort_by: "relevance", page, limit: PAGE_LIMIT });
    return pageResult(page, moviesOf(data));
  }

  async detailContent(ids) {
    ensureHost(this);
    const raw = Array.isArray(ids) ? String(ids[0] || "") : String(ids == null ? "" : ids);
    const first = raw.split(",")[0].trim();
    const at = first.indexOf("@");
    const id = at >= 0 ? first.slice(0, at) : first;
    const numberHint = at >= 0 ? first.slice(at + 1) : "";
    if (!id) throw new Error("条目 id 缺失");
    return { list: [await buildDetail(id, numberHint)] };
  }

  async playerContent(flag, id, vipFlags) {
    ensureHost(this);
    const parsed = epRef(id);
    if (!parsed.kind) throw new Error("播放参数无效");
    return await playRef(parsed.kind, parsed.ref);
  }
}
