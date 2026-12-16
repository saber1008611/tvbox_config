import { Spider } from "catvod";

const API = "https://avdbapi.com/api.php/provide1/vod";
const UA = "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36";
const HEADERS = {
    "User-Agent": UA,
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://avdbapi.com/",
};
const PAGE_SIZE = 30;
const CATEGORIES = [
    ["1", "Censored"],
    ["2", "Uncensored"],
    ["3", "Uncensored Leaked"],
    ["4", "Amateur"],
    ["5", "Chinese AV"],
    ["6", "Hentai"],
    ["7", "English Subtitle"],
];

function str(v) {
    return v == null ? "" : String(v).trim();
}

function unique(list) {
    return Array.from(new Set(list));
}

function codeOk(data) {
    return data.code == null || Number(data.code) === 1;
}

function extractPlayUrls(v) {
    const result = [];
    let raw = str(v.vod_play_url);
    if (!raw && v.episodes && v.episodes.server_data) {
        const sd = v.episodes.server_data;
        for (const key of Object.keys(sd)) {
            const embed = sd[key] && sd[key].link_embed;
            if (embed) result.push("Full$" + embed);
        }
    }
    if (raw) {
        for (const line of raw.split("$$$")) {
            for (const part of line.split("#")) {
                const entry = part.trim();
                if (!entry) continue;
                const cut = entry.indexOf("$");
                const name = cut > 0 ? entry.slice(0, cut) : "Full";
                const url = cut > 0 ? entry.slice(cut + 1) : entry;
                if (/^https?:\/\//i.test(url)) result.push(name + "$" + url);
            }
        }
    }
    return unique(result);
}

function toCard(v) {
    return {
        vod_id: str(v.vod_id),
        vod_name: str(v.vod_name || v.vod_sub),
        vod_pic: str(v.vod_pic || v.vod_pic_thumb),
        vod_remarks: str(v.vod_remarks || v.vod_duration),
        type_name: str(v.type_name),
        vod_year: str(v.vod_year),
        vod_area: str(v.vod_area),
    };
}

function toDetail(v) {
    const item = toCard(v);
    const urls = extractPlayUrls(v);
    item.type_name = str(v.type_name);
    item.vod_actor = str(v.vod_actor);
    item.vod_director = str(v.vod_director);
    item.vod_content = str(v.vod_content || v.vod_blurb);
    item.vod_class = str(v.vod_class);
    item.vod_play_from = "AVDB";
    item.vod_play_url = urls.join("#");
    return item;
}

export default class AVDB extends Spider {
    async init(extend = "") {}

    async getJson(params) {
        let lastError = null;
        for (let i = 0; i < 2; i++) {
            try {
                const data = await this.net.json(API, {
                    params,
                    headers: HEADERS,
                    timeout: 20000,
                    callTimeout: 30000,
                });
                if (data && codeOk(data) && Array.isArray(data.list)) return data;
                lastError = new Error("AVDB 返回数据异常");
            } catch (e) {
                lastError = e;
            }
        }
        throw lastError || new Error("AVDB 请求失败");
    }

    async homeContent(filter) {
        return {
            class: CATEGORIES.map(([id, name]) => ({type_id: id, type_name: name})),
        };
    }

    async homeVideoContent() {
        const data = await this.getJson({ac: "detail", pg: "1", pagesize: "20"});
        return {list: data.list.map(toCard)};
    }

    async categoryContent(tid, pg, filter, extend) {
        const pageNo = Number(pg) || 1;
        const data = await this.getJson({
            ac: "detail",
            t: String(tid),
            pg: String(pageNo),
            pagesize: String(PAGE_SIZE),
        });
        return {
            list: data.list.map(toCard),
            page: Number(data.page) || pageNo,
            pagecount: Number(data.pagecount) || pageNo,
            limit: Number(data.limit) || PAGE_SIZE,
            total: Number(data.total) || data.list.length,
        };
    }

    async searchContent(key, quick, pg = "1") {
        const keyword = str(key);
        const pageNo = Number(pg) || 1;
        if (!keyword) return {list: [], page: pageNo, pagecount: pageNo, limit: PAGE_SIZE, total: 0};
        const data = await this.getJson({
            ac: "detail",
            wd: keyword,
            pg: String(pageNo),
            pagesize: String(PAGE_SIZE),
        });
        return {
            list: data.list.map(toCard),
            page: Number(data.page) || pageNo,
            pagecount: Number(data.pagecount) || pageNo,
            limit: Number(data.limit) || PAGE_SIZE,
            total: Number(data.total) || data.list.length,
        };
    }

    async detailContent(ids) {
        const id = str(Array.isArray(ids) ? ids[0] : ids);
        if (!id) return {list: []};
        const data = await this.getJson({ac: "detail", ids: id});
        return {list: data.list.map(toDetail)};
    }

    async playerContent(flag, id, vipFlags) {
        const url = str(id);
        if (!/^https?:\/\//i.test(url)) return {parse: 0, msg: "无效播放地址"};
        const header = {Referer: "https://avdbapi.com/", "User-Agent": UA};
        if (/\.(m3u8|mp4|mkv|flv)(\?|$)/i.test(url)) {
            return {parse: 0, jx: 0, url, header};
        }
        return {parse: 1, jx: 0, url, header};
    }
}