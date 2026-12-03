# 新增 / 修复一个 Python 源（type:3）的完整手册

> 适用对象：`butterfly-ok.json` 这一份订阅里的 8 个 `type:3` Python 蜘蛛。
> 这份文档是 2026-12-03 从 0 到 8 个站真机可用的全过程沉淀。**加新源之前请整篇读完**，
> 里面每一条坑都在真机上翻过车。

---

## 0. 一句话架构

```
手机 TVBox
  └─ 订阅 json（jsDelivr，钉死 commit）
       ├─ spider:  github raw 的 py/spider.jar（经 allproxy，jsDelivr 对 .jar 是 403）
       └─ api:     jsDelivr 上的 py/<name>.py
            ├─ 抓站点页面 ──→ 被墙就走 worker 页面中转  https://tvboxsaber.dpdns.org/<完整URL>
            ├─ vod_pic   ──→ worker 图床中转          https://tvboxsaber.dpdns.org/?u=<b64>&ref=<b64>
            └─ 播放地址   ──→ 探活：直连能通就直连；不通才 /p/<b64>/<文件名> 中转
                              （非标端口一律裸地址，Worker 连不上）
```

自建 Cloudflare Worker：`https://tvboxsaber.dpdns.org`
源码在本机 `G:\code\tvbox\cf\worker.ref.js`（部署版，比 `worker.js` 多一个 `ref=` 自定义 Referer）。
三条路由：

| 用途 | 形态 | 备注 |
|---|---|---|
| 页面 / JSON | `/` + 完整原始 URL | 例如 `/https://www.91yhdm.com/vodshow/1.html` |
| 播放流 | `/p/<base64url(URL)>/<文件名>` | **必须带后缀**，否则播放器当"需要外部解析" |
| 图片 | `/?u=<base64url(图)>&ref=<base64url(Referer)>` | 有些图床不带 Referer 会返回 143B 占位 |

Worker 的端口白名单（`CF_PORTS`）：`'' / 80 / 443 / 8080 / 8443 / 2052 / 2053 / 2082 / 2083 / 2086 / 2087 / 2095 / 2096 / 8880`。
**不在这个集合里的端口，Worker 的 fetch 直接 520（16 字节错误体），必须给裸地址。**

---

## 1. 四条铁律（违反必翻车）

1. **引擎里没有 `requests`。**
   `spider.jar` 的 dex 里只有零散 `requests` 字样，没有 `urllib`/`certifi`/`charset_normalizer`，
   说明引擎自带的 Python 运行时**不装 requests**。任何 `import requests` 的脚本到了真机就是
   `ModuleNotFoundError`，表现为「找不到数据」。必须注入 urllib 兜底（见 §4.1）。
2. **播放地址不能是 `?u=<base64>`。**
   真机结论：全部包成 `/?u=` 时，Android 播放器对每个站都报「播放地址解析失败」；
   改成 `/p/<base64>/<文件名>`（带 `.m3u8` / `.mp4` 后缀）后正常。`?u=` 只给图片用。
3. **非标端口不要塞中转。**
   `ttikkhdgtgsjuy.com:1443`、`:65`、`:52866` 这类端口 Worker 连不上，塞进去就是 520。
   直连反而是通的，所以给裸地址。
4. **`pdg` 之外的任何"清洗/加速服务"都不要用。**
   AV星球 原脚本把 m3u8 包成 `https://clean.5568999.cc.cd/clean?u=...`（别人的服务），
   该域名在境内 TLS 直接被 reset → 真机「播放地址加载失败」。这些第三方中转全部拆掉，改直连。

---

## 2. 新增一个源：七步

假设要加一个站，脚本 URL 是 `https://sub.lytvs.top/pydl/<key>.py`，站名叫 `newsite`。

### Step 1 取脚本

```powershell
$py = "C:\Users\saber\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$u  = "https://tvboxsaber.dpdns.org/https://sub.lytvs.top/pydl/<key>.py"
$py -c "import urllib.request as u;open(r'G:\code\tvbox\bf\newsite_raw.py','wb').write(u.urlopen(u.Request('$u',headers={'User-Agent':'okhttp/4.12.0'}),timeout=40).read())"
```

`sub.lytvs.top` 本身是能直连的，但统一走 worker 更省事。

### Step 2 去埋点

脚本末尾通常有两行要删：

```
# --- System Signature ---
# Source: https://sub.lytvs.top/trap?...
```

删不干净会把作者的水印带进 `vod_remarks`（用户明确要求「删掉蝴蝶影视/TG群/官方交流群」）。

### Step 3 先让它"裸跑"通

不要一上来就注入五个块。先用桩跑原始脚本，确认站点本身活着：

```powershell
$env:PYTHONPATH = "G:\code\tvbox\bf\stub"; $env:BF_NO_REQUESTS = "1"
& $py -u G:\code\tvbox\bf\probe_spiders.py newsite
```

判断标准（缺一个就先别往下走）：

- `home: N classes` —— 有分类；
- `list[<tid>]: M items` —— **第一个分类必须有条目**（TVBox 打开就显示第一个分类，空的 = 「找不到数据」）；
- `detail: ... play=正片$http...` —— 详情里有播放地址；
- `player: parse=0 url=https://...` —— 能解析出可播地址。

### Step 4 注入补丁块（一条命令）

所有补丁块已经抽成模板放在 `tools/tvbox_src/blocks/`，用一个入口统一注入：

```powershell
cd G:\code\tvbox\myrepo\repo\tools\tvbox_src

# 常规站（页面用 _fetch/_get/_fetch_text/_http 都自动识别）
& $py bfpatch.py --dir ../../py newsite.py

# 播放地址是 video.php?video=xxx 会 302 到真实 mp4 的站，再加 mp4 块
& $py bfpatch.py --dir ../../py --with mp4 newsite.py

# 只看现在注入了哪些块，不改文件
& $py bfpatch.py --dir ../../py --check
```

注入顺序固定为 `shim → relay → pic → brand → (mp4) → media`，后面的块依赖前面的变量，**不要手工调换**。

`bfpatch.py` 是幂等的：
1. 先找出文件里已有的已知块（按各自的首尾标记成对删除），块外你自己写的代码（例如 `# --- bf net shim ---`、改过的 `_wash_url`）**原样保留**；
2. 再按固定顺序把 `blocks/*.py` 追加到文件末尾。

所以调完 bug 直接重跑一次即可，不会出现两份块、也不会吃掉自定义代码。实测：跑两遍字节完全一致；对 8 个线上站重跑后除"relay 尾部通用包装"外与线上脚本语义相同。

> 页面取值方法名不需要改任何东西——`blocks/relay.py` 末尾是
> `for _bf_name in ('_fetch','_get','_fetch_text','_http','_fetch_page'): if hasattr(Spider,_bf_name): _bf_wrap(_bf_name)`，
> 站点用哪个都能被包住。

### Step 5 真机模拟测试（关键，必须做）

```powershell
$env:PYTHONPATH = "G:\code\tvbox\bf\stub"; $env:BF_NO_REQUESTS = "1"
& $py -u G:\code\tvbox\bf\probe_spiders.py newsite
```

`BF_NO_REQUESTS=1` 会屏蔽 `requests`，模拟引擎环境。**这一步跑不通，真机一定不通。**
再做一次全链路（分类→列表→详情→播放→封面）：

```powershell
& $py -u -c @'
import os, probe_spiders as P
m = P.load(r"G:\code\tvbox\myrepo\repo\py\newsite.py", "t")
sp = m.Spider(); sp.init("")
cls = (sp.homeContent(False) or {}).get("class") or []
v = (sp.categoryContent(cls[0]["type_id"], "1", False, {}) or {}).get("list") or []
d = sp.detailContent([v[0]["vod_id"]]) or {}
it = d["list"][0]
fl = (it["vod_play_from"] or "").split("$$$"); gr = (it["vod_play_url"] or "").split("$$$")
print("pic:", v[0]["vod_pic"])
print("play:", sp.playerContent(fl[0], [e for e in gr[0].split("#") if "$" in e][0].split("$",1)[1], []))
'@
```

播放地址要**真的能拉下来**才算过（m3u8 看有没有 `#EXTM3U`、mp4 看有没有 `ftyp`）：

```powershell
& $py -c "import ssl,urllib.request as u;c=ssl.create_default_context();c.check_hostname=False;c.verify_mode=ssl.CERT_NONE;r=u.urlopen(u.Request('<播放地址>',headers={'User-Agent':'Mozilla/5.0'}),timeout=30,context=c);b=r.read(4096);print(r.status,r.headers.get('content-type'),b[:16])"
```

### Step 6 写进订阅

`butterfly-ok.json` 加一条：

```json
{
  "key": "newsite",
  "name": "站名",
  "type": 3,
  "api": "https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@<COMMIT>/py/newsite.py",
  "searchable": 1,
  "quickSearch": 1,
  "filterable": 1,
  "ext": "",
  "category": "福利"
}
```

`ext` 只在脚本真的读它时才填。**已知只有 `5x5x18` 需要** `{"domain":"https://www.8lk5cso.vip"}`
（它走 `self.defaultDomains` + `_check_drift_domain()`，不钉就会漂到死镜像）。
其它脚本用的是模块级 `DEFAULT_HOST` / `HOST` / `SITE` / `siteUrl` / `SEED_HOSTS`，
**不读 ext**；给它们塞 JSON 反而可能把 host 当成 `{"domain":...}` 字符串用坏。

### Step 7 发布（顺序不能反）

```powershell
cd G:\code\tvbox\myrepo\repo
git add py/newsite.py
git -c user.name="saber1008611" -c user.email="saber1008611@users.noreply.github.com" commit -m "py: 新增 newsite"
git -c http.proxy=http://127.0.0.1:7897 push origin main      # 直连 GitHub 常被 reset，7897 是本机 Clash
```

拿到新 commit 短 hash（`git log --oneline -1`），把 `butterfly-ok.json` 里**所有**
`@<旧hash>`（`spider` 和每条 `api`）替换成新 hash，再提交一次、再推一次。
**先推脚本，再推配置**——配置里钉的是脚本的 commit，反了就是 404。

**jsDelivr 对 `@main` 有长缓存（几小时不刷新），必须钉 commit。** 钉了 commit 的内容是不可变的、立刻生效。

---

## 3. 发布后的线上校验（必做）

```powershell
$py -c @'
import json, ssl, urllib.request as ur
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def get(u):
    return ur.urlopen(ur.Request(u, headers={"User-Agent":"Mozilla/5.0"}), timeout=60, context=ctx).read()
cfg = json.loads(get("https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@<COMMIT>/butterfly-ok.json"))
print("sites", len(cfg["sites"]), "| spider", cfg["spider"][-30:])
for s in cfg["sites"]:
    b = get(s["api"]); print(s["key"], len(b), b"_bf_media_url" in b)
'@
```

三条硬指标：

1. 配置能解析、站数对；
2. 每个 `api` 返回 200，且字节数和本地一致（差 1~2 字节是 CRLF/LF，正常）；
3. **线上那份脚本要真的 `compile()` 得动**（下载下来 `compile(b, name, "exec")`），
   别只比字节数。

---

## 4. 补丁块规格（模板在 `tools/tvbox_src/blocks/`）

所有块都以 `# --- bf xxx ---` 开头、`# --- end bf xxx ---` 或对应 end 行结尾，
以便幂等重写。块之间共享的变量：`_BF_RELAY`、`_BF_PROBE_UA`、`_bf_usable`、
`_bf_max_host`、`_BF_HOST_MODE`、`_bf_b64url`、`_bf_site_ref`。

### 4.1 `# --- bf urllib shim ---`（`blocks/shim.py`）

**作用**：把 `import requests` 换成 try/except，失败时用 urllib 实现
`get/post` + `status_code/text/content/url/headers/json`。

要点：

- 失败分支**不要**返回异常字符串，要返回 `b""` 并附 `.error`；
  否则 `_bf_usable()` 会把错误页当成功，中转不触发。
- `post` 也要实现（lubo 用 POST 拿播放地址）。
- 注入位置在文件第一个 import 之后、`Spider` 类之前。

### 4.2 `# --- bf relay fallback ---`（`blocks/relay.py`）

**作用**：页面请求被墙时自动走 worker。

```python
_BF_ALWAYS_RELAY = ("grko8wh.vip", "uqhf6f3.vip", "91yhdm.com")   # 实测被墙，直接中转，不探活

def _bf_relay_first(url):        # 该不该先走中转
def _bf_wrap(name):              # 包住 Spider 的取页面方法
```

顺序是「**先探活，再决定**」而不是「先直连，失败再回退」：
回退方案会让手机在直连上白等 5~10 秒，TVBox 直接报「连接超时」。
探活用 1.5s 超时、按 host 缓存（`_BF_HOST_MODE`）。

只对 `GET` 生效；`POST` 一律直连。

### 4.3 `# --- bf pic relay ---`（`blocks/pic.py`）

**作用**：`vod_pic` 包成 `https://tvboxsaber.dpdns.org/?u=<b64>&ref=<b64(站点 origin)>`。

- 先剥掉图片 URL 上的 `@Referer=` / `&User-Agent=` 尾巴；
- Referer 取站点自己的 origin（`home_url` / `site_url` / `siteUrl` / `base_url` / `HOST` / `host` / `site` / `DOMAIN` / `domain` 之一）；
- 包住 `homeContent` / `categoryContent` / `searchContent` / `detailContent`。

**为什么必须带 ref**：`*.vcwinford.cc` 这类图床不带 Referer 时返回 143 字节
`application/vnd.apple.mpegurl` 占位（TVBox 里表现为「没封面」，不报错）。带上站点 Referer 才是 `image/jpeg`。

### 4.4 `# --- bf brand strip ---`（`blocks/brand.py`）

**作用**：用户要求「删掉蝴蝶影视 / TG群 / 官方交流群 等字样，简介也删掉」。

- `_BF_BRAND_WORDS` 里的词**写成 `\uXXXX` 转义**，避免仓库里出现字面量（也避免被当敏感词）；
- `vod_content` 直接清空；
- `vod_remarks` / `vod_actor` / `vod_director` / `vod_play_from` 洗掉品牌词并去重编号；
- 包住四个 content 方法。

### 4.5 `# --- bf media relay ---`（`blocks/media.py`）

**作用**：决定播放地址走直连还是 `/p/` 中转，并补 header。

```python
_BF_CF_PORTS = {"", "80", "443", "8080", "8443", "2052", "2053",
                "2082", "2083", "2086", "2087", "2095", "2096", "8880"}
_BF_BLOCKED_HOSTS = (...实测连不上的媒体域名...)

def _bf_media_proxy_url(u):   # → https://tvboxsaber.dpdns.org/p/<b64>/<文件名>
def _bf_url_reachable(u):     # 用真实 URL 探活（1.6s，GET，读 1 字节）
def _bf_media_url(u):         # 命中黑名单→中转；否则探活后决定，结果按 host 缓存
def _bf_media_wrap(cls):      # 包 playerContent：URL 规整 + Referer/UA + parse=0
```

三条注意：

- 探活必须**用真实播放 URL**，不能只探 `https://host/`：同一台机器 443 被 reset、80 通，
  只探 host 会误判成「直连可用」，真机就黑屏。
- 探活**不要带 `Range` 头**：有些 m3u8 服务器对 Range 直接 `IncompleteRead`，会误判成不可用。
- Host 缓存键是 hostname，签名参数变化不需要重新探。

---

## 5. 已知坑对照表

| 真机现象 | 根因 | 对策 |
|---|---|---|
| 打开站就「找不到数据」 | 引擎没 `requests`，脚本 import 失败 | §4.1 urllib shim |
| 打开站就「找不到数据」 | 第一个分类为空（脚本适配器挑错了锚点） | 改源码正则；或整站删掉（套路影视就是这样） |
| 整屏「连接超时」 | 页面域名被墙，直连等超时后才回退 | §4.2 先探活、被墙域名直进 `_BF_ALWAYS_RELAY` |
| 「播放地址加载失败」 | m3u8 被包成 `?u=` | §4.5 改 `/p/<b64>/<名>` |
| 「播放地址加载失败」 | 走了第三方清洗服务（`clean.xxx.cc.cd`） | 直接 `return url` |
| 「播放地址加载失败」 | 播放页是 302 到 mp4，脚本在 HTML 里找 `<source>` 找不到 | 拦截 302 拿 `Location`，再 `_bf_media_url(loc)`（ixxx） |
| 「播放地址加载失败」 | CDN 要 Referer | §4.5 补 `header.Referer` |
| 有列表没封面 | 图片是 `?u=` 没带 ref，图床返回 143B 占位 | §4.3 带 `ref=` |
| 有列表没封面 | 图床本身返回 `binary/octet-stream` 乱码（JS 解密） | **无解**，如实告诉用户（51黑料 `pic.mmgbaa.cn`） |
| 播放卡/慢 | 能直连的 CDN 被硬塞进 CF 中转 | §4.5 探活后优先直连 |
| 播放到一半断 | 给视频流设了超时 | Worker 里分片/视频流不设超时，只有 playlist / API 设 |
| 配置改了不生效 | jsDelivr 缓存了 `@main` | 钉 commit |
| `spider.jar` 404 / 403 | jsDelivr 对 `.jar` 返回 403 | 走 `https://github.allproxy.dpdns.org/https://raw.githubusercontent.com/...` |
| `push` 卡住 | 直连 GitHub 被 reset | `git -c http.proxy=http://127.0.0.1:7897 push origin main` |
| 脚本在仓库里变大 | Windows 写文件把 LF 变 CRLF | 无害；要干净就 `write_text(..., newline="")` |

---

## 6. 现有 8 站档案（2026-12-03）

| key | 名称 | 站点域名 | 播放 | 已知残缺 |
|---|---|---|---|---|
| 5x5x18 | 5x5x影院 | `www.8lk5cso.vip`（默认 5 个镜像，2 个被墙） | `ttikkhdgtgsjuy.com:1443` m3u8，**非标端口只能直连** | 封面在 `jhfduadgiyhas.com:1443`，必须中转 |
| 51heiliao | 51黑料 | `jetyz1.wqbxlomb.cc` | `hls.ohjzmm.cn` m3u8（AES-128） | **封面图床加密，无解**；`self.net` 需要 shim（§7） |
| cartoon18 | 成人卡通 | `www.cartoonporno.cc` | `*.vcjuligi.com` mp4 | 图床要 Referer |
| qimao | 七猫短剧 | `7maoduanju.com` | `7cat-media.bedpk.cn` m3u8 | 无 |
| yinghua | 樱花动漫 | `www.91yhdm.com`（**被墙**） | `v9.ppqrrs.com` m3u8 | 页面必须中转 |
| avxingqiu | AV星球 | `xqxq1.cc` | `m3u8.cdn202608.com` m3u8 | 原脚本的 `clean.5568999.cc.cd` 必须拆 |
| ixxx | Ixxx | `ixxx-xnx.click` | `video.php` 302 → `mp4-cdn77.xvideos-cdn.com` mp4 | 播放页要拦 302，mp4 走 `/p/` |
| xanimu | Xanimu卡通 | `xanimu.one` | `xcdn1.nosofiles.com` mp4 | 无 |

已下线的站：`taolu`（套路影视，详情/播放全返回首页，站点空壳）、`dushe`（用户要求删）、
`lubo`（直播录屏，用户要求删；它还有 `rel:vip@` 前缀和 POST 两个特殊处理，别再捡回来）。

---

## 7. 特殊脚本的两处补丁（不在五个块里）

### `self.net` shim（51heiliao）

原脚本 `_fetch` 里调 `self.net.req(url, {"headers":..., "timeout": ms})`，但**全文件从未给 `self.net` 赋值**
（指望引擎注入，实际没有）。表现为所有分类 0 条。修法是追加一个 `_BfNet`（urllib 实现 `req()`
返回 `{code, content, headers, error}`），并包裹 `Spider.init` 把 `self.net` 插进去。

⚠️ 这个块**不属于** `blocks/` 里任何一个模板，是手写的、追加在 relay 块区间内的。
`bfpatch.py` 靠 `PROTECTED` 名单保住它——**如果你手写了新的自定义块，把它加进 `PROTECTED`**，
否则下次重跑 `bfpatch.py` 会被当垃圾切掉。

### 播放 id 前缀（lubo，已下线）

播放 id 形如 `rel:vip@<m3u8>@@<path>`，`_resolve` 不认 `rel:` 前缀 → 播放空。
修法：`_resolve` 开头 `if ep.startswith("rel:"): ep = ep[4:]`。

---

## 8. 怎么判断一个站值得做

从 127 个里筛出 11 个的经验：**先看有没有真列表**，别被分类骗了。

1. 用 worker 抓首页 HTML，数详情链接（`/vd/\d+/`、`/archives/\d+`、`/voddetail/\d+` 之类）：
   **≥5 个才算活**。
2. 首页只有 `<div id="app">` + JS、`/enter` 年龄门、停放域名停靠页（几十个广告链接）、
   520/530 响应 —— 一律放弃（那 116 个里绝大多数是这几种）。
3. 抓到列表后**立刻测详情页**：如果详情、播放、ajax 返回的都是同一个首页（字节数完全相同），
   站点已经空壳，删掉。别在适配器正则上反复调（套路影视浪费了很多轮）。
4. 详情页里找真播放地址：`<source src>`、`data-m3u8`、`<video data-src>`、
   `.m3u8|.mp4` 正则。拿到之后**本地真的拉一次**，看有没有 `#EXTM3U` / `ftyp`。

---

## 9. 工具清单（都在 `tools/tvbox_src/`）

| 文件 | 作用 |
|---|---|
| **`bfpatch.py`** | **唯一注入入口**：`--dir` / `--with mp4` / `--check`，幂等，只删已知块、保留自定义代码 |
| **`blocks/`** | 补丁块模板：`shim.py` `relay.py` `pic.py` `brand.py` `mp4.py` `media.py`——改块只改这里 |
| `probe_spiders.py` | 本地真跑蜘蛛，报告分类/列表/详情/播放；`BF_NO_REQUESTS=1` 模拟引擎 |
| `stub/base/spider.py` | 引擎的 `base.spider.Spider` 桩（所有脚本都 `from base.spider import Spider`） |
| `trace_http.py` | 打印脚本发出的每个请求与响应状态，定位"到底哪个 URL 挂了" |
| `dig.py` | 抓一个页面并用正则找详情链接，判断站点是否活 |
| `mirror_py.py` | 批量取脚本 + 去埋点 |
| `gen_butterfly.py` | 生成 `butterfly-ok.json` |
| `patch_requests.py` `patch_relay.py` `patch_covers.py` `patch_brand.py` `patch_media.py` | **历史脚本**，写死文件列表、不接受 argv，已被 `bfpatch.py` 取代；留作对照与块来源，不要再用来注入 |

### 9.1 `bfpatch.py` 的行为（一定要看懂，否则会踩坑）

1. **shim 特殊处理**：`blocks/shim.py` 不是追加的，而是把整行 `import requests` 替换掉（已有 shim 则跳过）。
2. **只删已知块**：按 `BLOCK_START` / `BLOCK_END` 成对删除；`pic` 块没有 end 标记，就删到下一个 marker。
3. **保护名单**：`PROTECTED = [("# --- bf net shim", "# --- end bf net shim ---")]`。
   51heiliao 的 net shim 物理位置落在 relay 块区间里，没有这层保护就会被一起删掉
   （早期版本正是这么把它删成 43200B 的）。
4. 删完再按 `APPEND_ORDER = ["relay", "pic", "brand", "mp4", "media"]` 追加，块间空两行。
5. 保留原文件的 CRLF/LF 风格。

验证过的事实：对 8 个线上脚本跑两遍，字节完全一致（STABLE）；与线上版本对比，除 relay 尾部
"通用方法名包装"这一段外语义完全相同；`py_compile` 全绿。

通用前置：

```powershell
$py = "C:\Users\saber\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = "G:\code\tvbox\bf\stub"
$env:BF_NO_REQUESTS = "1"
```

（`stub` 目录在仓库里的路径是 `tools\tvbox_src\stub`，用时把它加进 `PYTHONPATH`。）

---

## 10. 交付前的自检清单

- [ ] `BF_NO_REQUESTS=1` 下，`homeContent` / 第一个分类 / 详情 / `playerContent` 全通
- [ ] 第一个分类**非空**
- [ ] 播放地址真的能拉到字节（`#EXTM3U` 或 `ftyp`）
- [ ] 播放地址没有 `?u=`、没有第三方清洗域名、非标端口是裸地址
- [ ] `vod_pic` 全是 `tvboxsaber.dpdns.org/?u=` 且带 `ref=`
- [ ] 脚本里搜不到「蝴蝶」「TG」「交流群」等品牌字样（`Select-String` 双查一遍转义前后）
- [ ] 配置里 `spider` 和所有 `api` 都钉在**同一个新 commit**
- [ ] 线上 `compile()` 通过，字节数与本地一致
- [ ] 顺手把 `docs/audit-127-sites.md` 更新（哪个站死了、哪个站能出列表）
