# tvbox_config

自用 TVBox 线路配置。

## r18.json（主订阅 · 19 站 · 走自建中转）

采集站与网页站在境内直连一律失败（TLS 被 reset / CF 封 IP），所以这一份依赖自建 Cloudflare Worker
`tvboxsaber.dpdns.org`：站点 `api` 写成 `https://tvboxsaber.dpdns.org/<原始地址>` 的路径模式，
播放地址由 Worker 改写成 `https://tvboxsaber.dpdns.org/p/<base64url>/<文件名>` 再交给播放器。

- jsDelivr（推荐，国内直连）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/r18.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/r18.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json)
- GitHub 源: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json)

站点清单（18 个 `type:1` + 1 个 `type:3`）：

| 分类 | 站点 |
|---|---|
| 采集站（JSON/XML 接口） | 豆豆资源、乐播资源、奶子资源、爱坤资源、番号资源(XML)、成人站(XML)、滴滴资源、黑料API、火速资源 |
| 网页适配器（Worker 里解析 HTML） | 🔞 MissAV、🔞 MissAV2 |
| 网页适配器（Worker `/bf/` 路由） | 🔞 5x5x影院、🔞 Xanimu卡通、🔞 成人卡通、🔞 Ixxx、🔞 AV星球、🔞 七猫短剧、🔥 51黑料 |
| JS 蜘蛛（`type:3`） | 黄果短剧(自动寻活) |

> 这一份已经并入 `butterfly-maccms.json` 的 7 站与 `huangguo.json` 的黄果短剧，**只需导入一个地址**。
> 另外两份文件仍保留，内容与这里对应站点一致，便于单独排查。
> `spider` 统一指向 `fl/999.jar`（gh-proxy），仅 `type:3` 的黄果短剧会用到。

## 其它订阅

**huangguo.json（黄果短剧 · 自动寻活，单站）**

- jsDelivr: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/huangguo.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/huangguo.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/huangguo.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/huangguo.json)

**butterfly-maccms.json（7 站 MacCMS 版）**

- jsDelivr: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/butterfly-maccms.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/butterfly-maccms.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-maccms.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-maccms.json)

## 目录

| 路径 | 内容 |
|---|---|
| `r18.json` | 主订阅，19 站 |
| `butterfly-maccms.json` / `huangguo.json` | 7 站版 / 单站版（备用） |
| `huangguo_auto.js` | 黄果短剧 JS 蜘蛛（自动跟发布页找可用线路） |
| `py/` | 8 个 Python 蜘蛛脚本 + `spider.jar`（`butterfly-ok.json` 用） |
| `tools/tvbox_src/` | 加源工具：`bfpatch.py` + `blocks/` 补丁块 + 探针脚本 |

## 自建中转

`https://tvboxsaber.dpdns.org`（Cloudflare Worker），三条路由：

| 用途 | 形态 |
|---|---|
| 页面 / JSON | `/` + 完整原始 URL，例 `/https://www.91yhdm.com/vodshow/1.html` |
| 播放流 | `/p/<base64url(URL)>/<文件名>`，可传 `{"u":URL,"r":Referer}` 的 base64 载荷 |
| 图片 | `/?u=<base64url(图)>&ref=<base64url(Referer)>` |

Worker 源码见 `G:\code\tvbox\cf\worker.ref.js`（比 `worker.js` 多一个 `ref=` 自定义 Referer）。
端口白名单 `CF_PORTS`：`'' / 80 / 443 / 8080 / 8443 / 2052 / 2053 / 2082 / 2083 / 2086 / 2087 / 2095 / 2096 / 8880`，
**不在集合里的端口无法中转，必须给裸地址**。
