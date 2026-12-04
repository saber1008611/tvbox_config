// uu视频 QuickJS 爬虫（FongMi 影視TV type 3）
// 链路实测（2026-12-04）：
//   POST /api-user/v2/login/fingerprint {channel:'tz', fingerPrint:sha256('video-view:v1|'+uuid)}
//     -> accessToken (Bearer, 271B, ~31min)
//   GET  /api/v2/home/public/video/list?page=1&limit=14&type=cate&typeId=<tid>&videoType=long
//     -> {list:[{id,title,thumb,...}]}  响应 {code:200,data:<b64url>,key:<xor key>} 循环 XOR 解密
//   GET  /api/v2/home/public/video/long/detail?id=<id> -> {video:{title,thumb,content,...}}
//   GET  /api/v2/home/user/video/play/url?id=<id>&channel=tz (Bearer)
//     -> {masterUrl:'/api/.../_play?cdnId=2&variant=mas', p480Url, p720Url}
//   masterUrl 相对路径拼 UU_B；master/variant/key 强制 Referer（无 → 403），ts 分段不强制。
//   playerContent 用 header:{Referer, User-Agent} 设备直连，绕开 worker 中转。
// 封面 thumb=.enc 加密图（图床域未知）→ 留空。

import { Spider, md5X } from 'catvod';

const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36';
const B = 'https://qda.70ytw2w.com:51777';
const REF = 'https://t8k.t8ka4ax.com:51111/';

const CATES = [
  ['262', '长视频'], ['263', '短视频'],
];

function b64url(s) {
  s = String(s).replace(/-/g, '+').replace(/_/g, '/');
  while (s.length % 4) s += '=';
  return s;
}

// 循环 XOR + base64url（latin1 逐字节异或后，按 UTF-8 还原真实字符串）
function xorDec(data, key) {
  const bin = atob(b64url(data));
  const bytes = [];
  for (let i = 0; i < bin.length; i++) bytes.push((bin.charCodeAt(i) ^ key.charCodeAt(i % key.length)) & 0xff);
  // UTF-8 bytes -> string（QuickJS 环境用 TextDecoder；Node smoke 用 Buffer 兜底由测试侧保证）
  try { return new TextDecoder('utf-8').decode(new Uint8Array(bytes)); }
  catch (e) {
    // 退路：手工 UTF-8 解码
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

export default class UUSpider extends Spider {
  init(ext) {
    this.tok = '';
    this.tokAt = 0;
  }

  // 响应解包：{code:200, data:<enc>, key:<k>} -> 解密 JSON；否则原样返回
  unwrap(o, depth) {
    const d = depth || 0;
    if (d > 16) return o;
    if (o && typeof o === 'object' && !Array.isArray(o)) {
      if (o.code === 200 && typeof o.data === 'string' && typeof o.key === 'string') {
        try { return this.unwrap(JSON.parse(xorDec(o.data, o.key)), d + 1); } catch (e) {}
      }
      const out = {};
      for (const k in o) out[k] = this.unwrap(o[k], d + 1);
      return out;
    }
    if (Array.isArray(o)) return o.map((x) => this.unwrap(x, d + 1));
    return o;
  }

  async ensureTok() {
    if (this.tok && Date.now() - this.tokAt < 25 * 60 * 1000) return this.tok;
    const fp = md5X('video-view:v1|' + Date.now() + '-' + Math.random());
    const j = await this.net.json(B + '/api-user/v2/login/fingerprint', {
      method: 'POST',
      headers: { 'User-Agent': UA, Referer: REF, 'Content-Type': 'application/json' },
      body: JSON.stringify({ channel: 'tz', fingerPrint: fp }),
    });
    const u = this.unwrap(j);
    this.tok = String(u.accessToken || (u.data && u.data.accessToken) || (u.user && u.user.accessToken) || '');
    this.tokAt = Date.now();
    return this.tok;
  }

  async api(path) {
    const tok = await this.ensureTok();
    const j = await this.net.json(B + path, { headers: { 'User-Agent': UA, Referer: REF, Authorization: 'Bearer ' + tok } });
    return this.unwrap(j);
  }

  homeContent(filter) {
    const out = { class: CATES.map(([id, name]) => ({ type_id: id, type_name: name })) };
    console.log('[uu.js] homeContent ->', JSON.stringify(out).slice(0, 100));
    return out;
  }

  homeVideoContent() { return { list: [] }; }

  async categoryContent(tid, pg, filter, extend) {
    console.log('[uu.js] categoryContent tid=' + tid + ' pg=' + pg);
    const page = Math.max(1, parseInt(pg || '1', 10) || 1);
    let list = [];
    try {
      const j = await this.api('/api/v2/home/public/video/list?page=' + page + '&limit=20&type=cate&typeId=' + tid + '&videoType=long');
      const arr = j.list || (j.data && j.data.list) || [];
      list = arr.map((x) => ({
        vod_id: String(x.id),
        vod_name: String(x.title || '').trim(),
        vod_pic: '', // thumb 是 .enc 加密图，图床域未知，留空
        vod_remarks: '',
      }));
    } catch (e) { console.log('[uu.js] categoryContent ERR ' + (e && e.message || e)); }
    return { list, page, pagecount: 9999 };
  }

  async detailContent(ids) {
    const id = String((ids && ids[0]) || '');
    const out = [];
    try {
      const d = await this.api('/api/v2/home/public/video/long/detail?id=' + encodeURIComponent(id));
      const v = d.video || d.info || d;
      out.push({
        vod_id: id,
        vod_name: String(v.title || ('uu视频 ' + id)).trim(),
        vod_pic: '',
        vod_content: String(v.content || '').replace(/<[^>]+>/g, '').trim(),
        vod_play_from: 'uu视频',
        vod_play_url: '720p$' + id,
      });
    } catch (e) {
      out.push({ vod_id: id, vod_name: 'uu视频 ' + id, vod_pic: '', vod_play_from: 'uu视频', vod_play_url: '720p$' + id });
    }
    return { list: out };
  }

  async playerContent(flag, id, vipFlags) {
    const vid = String(id || '').trim();
    try {
      const tok = await this.ensureTok();
      const j = await this.net.json(B + '/api/v2/home/user/video/play/url?id=' + encodeURIComponent(vid) + '&channel=tz',
        { headers: { 'User-Agent': UA, Referer: REF, Authorization: 'Bearer ' + tok } });
      const p = this.unwrap(j);
      const mu = String(p.masterUrl || p.playUrl || (p.data && p.data.masterUrl) || '');
      if (!mu) return { parse: 0, url: '', msg: 'uu视频：play/url 无 masterUrl' };
      const url = /^https?:\/\//i.test(mu) ? mu : B + mu;
      // master/variant/key 强制 Referer（实测无 → 403 Forbidden），ts 分段不强制
      return {
        parse: 0,
        url,
        header: { 'User-Agent': UA, Referer: REF },
        format: 'application/x-mpegURL',
      };
    } catch (e) {
      return { parse: 0, url: '', msg: 'uu视频播放失败: ' + String(e && e.message || e).slice(0, 80) };
    }
  }

  async searchContent(key, quick) { return { list: [] }; }
  isVideoFormat(url) { return /\.(m3u8|mp4)(\?|$)/i.test(String(url)); }
  manualVideoCheck() { return false; }
}
