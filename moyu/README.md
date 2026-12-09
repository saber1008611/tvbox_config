# 摸鱼源（moyu）

把上游「摸鱼 TVBox 接口」整体镜像到本仓库，并在生成时做线路择优、去重与本地化，上游域名挂了也不影响使用。

## 订阅地址

| 版本 | 地址 | 说明 |
| --- | --- | --- |
| 全量（GitHub） | `https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu.json` | 87 站点（含 2 个潇洒 APP 源），全部经过真实体检 |
| 全量（jsDelivr） | `https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/moyu/moyu-jsdelivr.json` | 资源走 jsDelivr CDN，国内可用 |
| 全量（gh-proxy） | `https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu-ghproxy.json` | 资源走 gh-proxy 加速 |
| 精简版 | `https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu-lite.json` | 剔除全线路失效站点与本地依赖 |

三个全量版本内容完全一致，区别只在 `spider` jar 和 ext 资源（豆瓣/腾讯/TMDB/网盘/B站课堂等）的下载地址，哪个快用哪个。

## 目录结构

```
moyu/
├── source/moyu.raw.json      # 上游原始接口快照（只增不改，作为唯一真源）
├── assets/                   # 上游 ext 外链资源本地化副本
│   ├── douban.json           # 豆瓣推荐
│   ├── tmdb.json             # TMDB 榜单
│   ├── share.json            # 网盘分享
│   ├── 360.json              # 360 影视
│   ├── wogg.json             # 玩偶 4K
│   ├── fishdrive.json        # 网盘驱动
│   ├── bili_*.json           # B站 课堂 / 合集 / 歌曲
│   ├── lyjszx.txt            # 蓝鸟 APP 配置（随潇洒源合并进来）
│   └── moli9.txt             # 茉莉 APP 配置（随潇洒源合并进来）
├── jar/moyu-spider-<md5>.jar # 摸鱼 spider（内容寻址命名）
├── probe.json                # 最近一次线路探测结果（构建时复用）
├── moyu.json                 # 全量（raw 镜像）
├── moyu-jsdelivr.json        # 全量（jsDelivr 镜像）
├── moyu-ghproxy.json         # 全量（gh-proxy 镜像）
├── moyu-lite.json            # 精简版
└── REPORT.md                 # 每次构建的探测与优化报告
```

`jar` 用内容 md5 命名，是为了避免 TVBox 端按旧文件名复用缓存里的死 jar——仓库历史上 `huangguo*.js` 就是踩过这个坑。

jsDelivr 的 `@main` 有约 12 小时缓存，重建后想立刻生效就对改过的文件打一次 purge：
`curl https://purge.jsdelivr.net/gh/saber1008611/tvbox_config@main/moyu/moyu-jsdelivr.json`（换掉末尾路径即可）。

文件后缀是 `.zip` 而不是 `.jar`：jsDelivr 对 `.jar` 直接返回 403，播放器下载后按 md5(URL) 存成 `<md5>.jar` 再 `DexClassLoader` 加载（takagen99/Box `ApiConfig.loadJar`），根本不看 URL 后缀，所以改名不影响加载。

## 优化内容

1. **资源本地化**：12 个 ext 外链资源（`tc-new.z.wiki` 6 个 + `nos.netease.com` 6 个）全部下载进 `moyu/assets/`，生成时改写成镜像地址，上游删除或换域名都不影响。
2. **spider 本地化**：jar 存进 `moyu/jar/`，`spider` 字段改写成 `镜像地址/jar/<name>;md5;<实际 md5>`，md5 在构建时现算，不会因为上游换包而对不上。
3. **线路择优**：对每个站点的 `ext.site` / `ext.host` 逐个探测，按「存活 → 被 WAF 拦(403) → 异常(5xx) → 连不上」排序，同档按响应耗时升序，失效线路永远排在可用线路后面；连接超时或抖动会重试一次再下结论。
4. **失效清理**：全线路连不上的站点移到 `sites` 末尾（精简版直接删除），播放器不会再把时间浪费在死域名上。
5. **去重**：`api + ext` 完全相同的站点只保留第一个（上游有重复的网盘/B站条目）。
6. **字段归一**：`searchable: 0` 的站点删掉无效的 `quickSearch`；工具类站点（设置/推送/网盘/壁纸/市场等）补 `searchable: 0`，避免搜索时被无意义条目占位；字符串型 `type` 转成整数。
7. **合并潇洒 APP 源**：把 [xiaosa](../xiaosa/README.md) 里 17 个 APP 站点中、**当前摸鱼 jar 真的带对应 `csp_` 类**的那些合并进来（类覆盖 4 个，体检后实际可用 2 个：蓝鸟 / 茉莉；马猴与蓝鹰的 ext 后端返回 500，已剔除），ext 外链资源一并本地化。判定靠扫描 jar 里 `com/github/catvod/spider/` 的实际类名，上游换包后自动重新判定，不写死名单。与摸鱼已有的 `🍓┆热播┆APP` 重复的热播按 `api + ext` 去重掉。
8. **本地依赖剔除**（仅精简版）：`wallpaper`、`danmaku`、`lives` 指向 `127.0.0.1:9978 / 5266`，这些是作者本地跑的辅助服务，普通用户装了只会报错，精简版直接去掉。
9. **真实播放器体检**：用修狗TV 的 `companion-service.jar` 逐站跑 `homeContent` + `categoryContent`（pg=1、2），把**真的点不出内容**的站点剔除（108 → 87），详见下一节。

每次构建的探测明细、资源 md5、失效站点清单都写在 [REPORT.md](REPORT.md)。

## 站点体检（108 → 87）

线路探测只能证明「域名通」，证明不了「点了有片」。所以另做一轮真机体检：`uv run moyu-audit` 连本机修狗TV 的爬虫服务（`http://127.0.0.1:55991`），对每个站点调 `homeContent` 拿分类、再逐分类调 `categoryContent`（第 1、2 页），按「有没有真条目」判定，结果写进 `source/site-audit.json`，`moyu-build` 构建时读它剔除/修剪。

体检剔除的 21 个站点：

| 原因 | 站点 |
| --- | --- |
| 接口 500 / 缺配置 | `bl`、`HuangYou`、`SuiYuan`、`TingYou`、`马猴影视`、`蓝鹰` |
| 首页有分类，所有分类 0 条 | `YGP`、`TvDy`、`KaiFan`、`素笺`、`Manbo`、`Gugu`、`VideoX`、`XieHui`、`TangPing`、`HonHon`、`CZ`、`SeedHub`、`QiutongTY`、`919TY`、`JSo` |

两个坑值得记下来：

- **`total: 2147483647` + `list: []`** 是爬虫后端挂掉时的占位返回（`XieHui` 就是这样），不是"分类为空"，别当成站点正常。
- **`设置` 这类配置伪分类会返回条目**。`CZ`、`SeedHub` 唯一"有货"的分类就是「设置」，如果不把 `配置/设置/登陆/config` 这类名字过滤掉，会把整站误判成可用、然后修剪成只剩一个设置页。过滤后它们的真实分类全空，正确结论是剔除。
- 体检只对**内容站**下结论：工具类站点（`tool_keys`：设置/推送/壁纸/市场/网盘）不参与剔除与修剪，它们本来就没有影视分类。

## 为什么只合并进来 2 个 APP 源

两个 jar 是同一份 CatVodSpider 源码在不同时间点的编译产物，播放器一次只加载一个（takagen99/Box 的 `ApiConfig.loadJar` 里 `spider.split(";md5;")` 只取第一个 jarUrl），所以只能「一个订阅挂一个 jar」。而摸鱼 jar 里没有潇洒需要的 `AppFox / AppYQK / Gulu / YunDuo / Hxq / AppV7 / App99 / AppDrama` 这 8 个类，也不能把两个 dex 拼起来——两者 `com/github/catvod/spider` 包内的混淆基础设施类名各自随机生成，交集只有 10%，拼完必然 `NoClassDefFoundError`。

要全部 17 个 APP 源，用 [潇洒订阅](../xiaosa/README.md)（它挂自己的 jar）；摸鱼订阅这边只保留能跑的那 2 个。

## 构建

```bash
# 重新探测线路后重建（默认行为，需要能直连国内站点，约 30 秒）
uv run moyu-build

# 复用 probe.json 里的探测结果直接重建（秒级，不联网探测）
uv run moyu-build --no-probe

# 上游更新后：重新下载 jar 与全部 ext 资源，再探测、重建
uv run moyu-build --refresh

# 调并发 / 超时
uv run moyu-build --workers 24 --timeout 15

# 站点体检（需要本机跑着修狗TV 的 companion-service，见上一节）
uv run moyu-audit --service http://127.0.0.1:55991
uv run moyu-audit --only CZ,SeedHub --merge   # 只复检几个站，与已有结果合并
```

`--refresh` 下载新的 jar 后会写入新的 `moyu-spider-<md5>.jar` 并删掉旧文件，`probe.json` 同步更新。

## 自动更新

`.github/workflows/moyu_update.yml` 每周一 04:00 UTC 跑一次 `uv run moyu-build --refresh --no-probe`：

- 重新拉取上游 jar 与 ext 资源（上游换包时自动跟上）
- 复用仓库里已提交的 `probe.json`（GitHub 机房在国内站点上探测结果不可信，所以不在 CI 里探测）
- 有变化才提交

线路排序想更新，在本机跑一次 `uv run moyu-build` 再提交即可。

## 来源

- 原始接口：摸鱼 TVBox 接口（`C:\Users\saber\Desktop\摸鱼.txt` 快照，已存档为 `moyu/source/moyu.raw.json`）
- spider jar：上游七牛地址，按 md5 校验后镜像
- ext 资源：上游 `tc-new.z.wiki` / `nos.netease.com` 原始 JSON，未做内容修改
