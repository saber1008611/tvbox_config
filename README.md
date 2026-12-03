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

**butterfly-ok.json（8 个 type:3 Python 蜘蛛 · 走自建中转）**

这一份和上面两份不同：站点不是 `type:1` 采集接口，而是 `type:3` 的 Python 蜘蛛脚本，
脚本放在本仓库 `py/`，`spider` 引擎 jar 也放在本仓库 `py/spider.jar`（不依赖任何第三方脚本站）。

- jsDelivr（推荐，国内直连）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/butterfly-ok.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/butterfly-ok.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json)
- GitHub 源: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/butterfly-ok.json)

> jsDelivr 对 `@main` 有缓存，改完脚本要等几分钟才生效；发布时会把 `spider` 与所有 `api`
> 一起钉到同一个 commit（`@<sha>`）再给地址，这样手机端能立刻拿到新脚本。
> **部署顺序也是固定的：先传 `py/*`，再传配置**，否则配置会指向还没上传的脚本。

## 加新源 / 修源：先读手册

所有 Python 源（type:3）的加法和修法都写在 **[docs/ADDING-SOURCE.md](docs/ADDING-SOURCE.md)**，
里面是 127 个站筛到 8 个、并在真机上全部跑通的全过程沉淀，包含：

- 四条铁律（引擎没有 `requests`、页面域名被墙要走中转、非标端口不能中转、播放地址必须保留后缀）
- 七步流程（取脚本 → 去埋点 → 裸跑 → `bfpatch.py` 注入 → 模拟引擎测试 → 写进订阅 → 发布校验）
- 每个补丁块的规格与已知坑对照表
- 现有 8 站档案（域名、取值方法、播放形态、封面图床）
- 判断一个站值不值得做的判据（避免在空壳站上浪费轮次）

注入补丁只需要一条命令（幂等，可反复跑）：

```powershell
cd tools\tvbox_src
& $py bfpatch.py --dir ../../py newsite.py     # 常规站
& $py bfpatch.py --dir ../../py --with mp4 xxx.py   # 播放地址是 video.php 会 302 的站
& $py bfpatch.py --dir ../../py --check            # 体检
```

## 目录

| 路径 | 内容 |
|---|---|
| `py/` | 8 个蜘蛛脚本 + `spider.jar` 引擎 |
| `butterfly-ok.json` / `r18.json` / `huangguo.json` | 三份订阅 |
| `tools/tvbox_src/` | 加源工具：`bfpatch.py` + `blocks/` + 探针 + 生成器 |
| `docs/ADDING-SOURCE.md` | **加源手册（先读这个）** |
| `docs/audit-127-sites.md` | 127 个源的逐个审计结果 |
| `docs/port-plan.md` | 起点的移植计划 |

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


