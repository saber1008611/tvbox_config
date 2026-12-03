# tvbox_config

自用 TVBox 线路配置生成工具


**huangguo.json（黄果短剧 · 自动寻活）**

- jsDelivr（推荐）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/huangguo.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/huangguo.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/huangguo.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/huangguo.json)

**r18.json（R18 · 走自建中转）**

R18 采集站本身在境内直连一律失败（TLS 被 reset），所以这一份依赖自建 Cloudflare Worker
`tvboxsaber.dpdns.org` 做中转：站点 `api` 写成 `https://tvboxsaber.dpdns.org/<原始API>` 的路径模式，
播放地址由 Worker 改写成 `https://tvboxsaber.dpdns.org/p/<base64>/<文件名>` 再交给播放器。

- jsDelivr（推荐，国内直连）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/r18.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/r18.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json)
- GitHub 源: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json)

> 这一份已并入 `butterfly-maccms.json` 的 7 个站（5x5x影院 / Xanimu卡通 / 成人卡通 / Ixxx /
> AV星球 / 七猫短剧 / 51黑料），合计 **18 站**，全部是 `type:1`、全部走同一个 Worker，
> 只需导入一个地址。`butterfly-maccms.json` 仍然保留，内容与这 7 站一致，便于单独排查。

**butterfly-ok.json（Python 蜘蛛版 · 走自建中转）**

这一份和上面两份不同：站点不是 `type:1` 采集接口，而是 `type:3` 的 Python 蜘蛛脚本，
脚本放在本仓库 `py/`，`spider` 引擎 jar 也放在本仓库 `py/spider.jar`（不依赖任何第三方脚本站）。

- jsDelivr（推荐，国内直连）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/butterfly-ok.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/butterfly-ok.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json)
- GitHub 源: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json)

> jsDelivr 对 `@main` 有缓存，改完脚本要等几分钟才生效；发布时会把 `spider` 与所有 `api`
> 一起钉到同一个 commit（`@<sha>`）再给地址，这样手机端能立刻拿到新脚本。
> **部署顺序也是固定的：先传 `py/*`，再传配置**，否则配置会指向还没上传的脚本。

## 目录

| 路径 | 内容 |
|---|---|
| `py/` | 8 个蜘蛛脚本 + `spider.jar` 引擎 |
| `butterfly-ok.json` / `r18.json` / `huangguo.json` | 三份订阅 |
| `tools/tvbox_src/` | 加源工具：`bfpatch.py` + `blocks/` 补丁块 + 探针脚本 |

## 自建中转

`https://tvboxsaber.dpdns.org`（Cloudflare Worker），三条路由：

| 用途 | 形态 |
|---|---|
| 页面 / JSON | `/` + 完整原始 URL，例 `/https://www.91yhdm.com/vodshow/1.html` |
| 播放流 | `/p/<base64url(URL)>/<文件名>`（必须带后缀） |
| 图片 | `/?u=<base64url(图)>&ref=<base64url(Referer)>` |

Worker 源码见 `G:\code\tvbox\cf\worker.ref.js`（比 `worker.js` 多一个 `ref=` 自定义 Referer）。
端口白名单 `CF_PORTS`：`'' / 80 / 443 / 8080 / 8443 / 2052 / 2053 / 2082 / 2083 / 2086 / 2087 / 2095 / 2096 / 8880`，
**不在集合里的端口无法中转，必须给裸地址**。


