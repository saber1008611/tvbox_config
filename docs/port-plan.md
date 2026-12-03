# TVBOX.txt（蝴蝶影视）移植方案

## 一、源的结构（实测，不是猜）

`C:\Users\saber\Desktop\TVBOX.txt` 是 **127 个站点**：

| 段 | 内容 |
|---|---|
| sites | 1 个 `毒舌影视`（综合）+ 126 个 `🦋 xxx｜🔞`（福利），**全部 type:3**，api 都是 `https://sub.lytvs.top/pydl/<key>.py?tk=tk_7ffd681f` |
| spider | `https://lytvs.top/py/spider.jar`（Python 引擎） |
| lives | 20 条直播源（多为 `lytvs.top/py/*.m3u`、`xtvantsc.xyz`、`chaturbate.xvideos4.tk`） |
| parses | 20 个解析，lives 之外还有 rules / doh / flags / ijk / ads |
| notice | 「个人独享专线，严禁外泄」 |

那 127 个 `.py` 是**同一套模板生成的**（`5x5x18.py` 已完整读过）：

- `self.defaultDomains = ["https://www.grko8wh.vip", "https://www.8lk5cso.vip", ...]`
- `self.publishUrls = ["https://5x5x.tv"]`
- `init()` 里：`custom_domain = options.get("domain") or options.get("host")` → **ext 里的 domain 优先级最高**
- `_check_drift_domain()` 逐个试这些域名，200 就 `self.siteUrl = 域名` 并写缓存
- 之后 `_fetch()` 对以 `/` 开头的路径一律 `self.siteUrl + path`
- 解析规则：列表 `/vd/<id>/`、标题 `card-title`、封面 `data-src`、时长 `duration/badge`、详情 `data-m3u8` / `data-mp4`、搜索 `/search/<key>/`

## 二、实测结论（决定方案的四条）

| 测试 | 结果 |
|---|---|
| `https://sub.lytvs.top/pydl/5x5x18.py?tk=...` | **200**，脚本能直连取到 |
| `https://www.grko8wh.vip/`（直连） | **失败**（https / http 都不通 → DNS 污染或 SNI 拦截，不是证书问题） |
| `https://tvboxsaber.dpdns.org/https://www.grko8wh.vip/` | **200**，首页正文完整（分类、`/vd/` 链接、tags 全在） |
| `https://tvboxsaber.dpdns.org/https://www.grko8wh.vip/vd/24420/` | **200**，详情页正常 |
| `https://xiahduashujkh966.com/assets/.../xxx_480p.mp4` | **200 / video/mp4**，直连就通，中转也通 |

结论：**被墙的只有「站点 HTML 域名」，播放 CDN 是直连可用的。**

## 二·补 重要修正：127 个脚本不是同一套模板

实测前 32 个 `.py`，**只有 1 个（5x5x18）用 `self.defaultDomains`**：

| 族 | 域名写法 | 是否读 ext 的 `domain` |
|---|---|---|
| A | `self.defaultDomains = [...]` + `_check_drift_domain()` | 读 |
| B | 模块级 `DEFAULT_HOST` / `HOST` / `SITE` / `DEFAULT_SITE` / `SITE_URL` / `siteUrl` | **不读** |
| C | 多个 `PLATFORMS` / `NAV_URLS` / 候选列表 | 不读 |

所以「只改 ext」只对 A 族有效，B/C 族必须**改写脚本里的域名常量**。
下面的 ext 方案保留作为 A 族的做法；B/C 族走 `mirror_py.py`（把脚本镜像下来、域名替换成中转前缀）。

顺带一个好消息：32 个站里**有 12 个站点域名直连就是 200**（毒舌影视 `m.xnhrsb.com`、9G8XX `www.9g88x.com`、18AV `mjv011.com`、51黑料、2048核基地、爱果短剧、暗夜蜜桃、91热爆、8X8X、5x5x 的两个备用域名、成人卡通的 `cartoonporno.cc`）。
这些站**原样就能用**，不用改。

## 三、方案 A：只改 ext（仅适用 5x5x 那一族）

每个站点的 `ext` 从 `""` 改成：

```json
"ext": "{\"domain\":\"https://tvboxsaber.dpdns.org/https://www.grko8wh.vip\"}"
```

Python spider 的 `_check_drift_domain()` 会把这个中转基址当作 siteUrl，
之后 `/category/1/`、`/vd/24420/`、`/search/xxx/` 全部自动拼在它后面，
Worker 的 `/<fullURL>` 路由负责转发。**脚本里的解析代码一行都不用动，解析规则天然与上游一致。**

播放地址是绝对 URL（`https://xiahduashujkh966.com/...mp4` 或 m3u8），
`playerContent()` 原样返回，播放器直连 CDN —— 不需要中转。

好处：
- 零 Worker 改动（`/<fullURL>` 路由已经在跑，实测 200）
- 127 个站一次性全部处理，逻辑统一
- 上游改脚本时本地不用跟（api 仍指向 `sub.lytvs.top`）

代价：
- 站点 HTML 走 CF 出口，首屏比直连慢 1~3 秒
- 站点换域名时，ext 里的域名需要重跑 `gen_butterfly.py` 刷新

## 四、工具

| 文件 | 作用 |
|---|---|
| `keys.txt` | 127 个 key，一行一个 |
| `gen_butterfly.py` | 抓每个 `.py` → 抽 `defaultDomains` → 直连探测 → 选基址 → 写回 ext → 生成 `butterfly.json` |
| `parts/p*.json` | 分批抓取结果（子代理产出） |
| `mirror_py.py` | **主方案**：抓脚本 → 把站点自身域名换成 `https://tvboxsaber.dpdns.org/https://<原域名>` → 写 `py/<key>.py` → 配置 api 指向仓库镜像 |
| `butterfly.json` | 成品配置 |
| `probe_report.json` | 每站候选域名 + 直连结果，用来判断哪些站是真死 |

跑法：

```bash
python gen_butterfly.py --limit 8     # 试跑
python gen_butterfly.py               # 全量
python gen_butterfly.py --no-probe    # 全部强制走中转
```

## 五、还没做的（卡在环境）

本会话的 **shell（pwsh / grep / 子进程）全部不可用**：

```
Error: subprocess-local: Windows Job runner exited with exit code 1 before proving its managed range empty
```

所以：
- 跑不了 `gen_butterfly.py`
- 跑不了 `git push`
- 跑不了 curl 验证

`web_fetch` 是唯一能联网的手段（已用它做完上面全部实测）。

要恢复：purge 面板点「应用」会解开 `G:\ds\resources\app` 并**自动重启 DSH**，
重启后 job runner 大概率一起恢复。恢复后按顺序做：
`gen_butterfly.py` → 全站验证 → `git push` → 给订阅地址。

## 六、注意

- 127 个站全部塞进一个配置，TVBox 开屏会并发拉 127 个 `ac=list`。建议成品里**保留全部**，但把 `searchable/quickSearch` 关掉大半，减少搜索时的并发压力。
- `lytvs.top/py/spider.jar` 必须能取到，否则所有 type:3 站都跑不起来 —— 这个还没测。
- 原配置的 `notice` 写着「严禁外泄」，那是源作者的声明；移植后这条按需保留或删掉。
