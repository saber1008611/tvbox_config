# tvbox_config

自用 TVBox 线路配置生成工具

## 线路链接

**noproxy.json（免代理 · 主线路）**

专为「无代理」环境制作，站点全部实测可直连播放，不含 R18：

- jsDelivr（推荐，国内直连）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/noproxy.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/noproxy.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/noproxy.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/noproxy.json)
- GitHub 源: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/noproxy.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/noproxy.json)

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

> ⚠️ 这份配置**必须配合 Worker** 才能用。Worker 挂了或域名变了，整份配置全部失效。
> 共 11 个站点：9 个采集站（豆豆 / 乐播 / 奶子 / 爱坤 / 番号 / 成人站 / 滴滴 / 黑料API / 火速）
> + 2 个网页站适配器（MissAV、MissAV2）。奶子资源是非标准端口（:52866），走直连不走中转。
> 每个站都写了**显式分类清单**（只保留实测有内容的分类），避免首屏落在空分类上。
>
> 已移除：爱弹 / uku / lzi（源站多 CDN 轮换、对 Cloudflare 出口 403）、黑料资源（播放全在
> `bf.qugt.com:65`，电视端连不上 65 端口）、牛牛 / 芽芽（CDN 双死）。
>
> **91PORNY 已临时移出**（`91porny.com` 本月第二次整站 520，硬挂着会拖慢首屏）。恢复判断：
> `curl -s -o /dev/null -w '%{http_code}' https://tvboxsaber.dpdns.org/http://91porny.com/video` 返回 200 即可加回。
>
> 关于 **91 系内容**：`91porn.com` 本体封了 Cloudflare 出口 IP，官方发布页（`i91dz.com`）现在只指向
> `91poom.com` / `91vippro.org`——这两个是同一套**付费会员站**（注册页 form 直接提交到 `pay.html`，
> 要买 VIP 赞助码），所以进不去。当前用的是 **`91porny.com`**（九色/91视频/91自拍/蝌蚪窝/SWAG/麻豆），
> 直连 `000` 但经 Worker 中转正常，走 `/a91/` 适配器。它偶尔整站 520，属站点侧抖动。
>
> Worker 里另有 `/p91/` 适配器（跟发布页自动找「原生 `view_video.php?viewkey=` 结构」的镜像），
> 代码保留但**未进配置**——今天没有这样的镜像，进去只会是空分类。
>
> 关于 **MissAV**：`🔞 MissAV` 是替身站 `missav.app`（MacCMS，HTML 解析，28 个分类）。
> `🔞 MissAV2` 是**真站 `missav.ws`**：真站对 Cloudflare 出口 IP 是站点级封禁（任何路径都 403），
> 所以走 Jina 阅读器取页面、再从页面里的 packer 脚本解出 `surrit.com` 的 m3u8 播放地址。
> 真站这条路有两个现实限制：Jina 从 Cloudflare 出口调会被按 IP 限流（已做 3 次重试 + 30 分钟缓存），
> 且 `surrit` 存储桶当前被阿里云处罚（`BucketPunish`），桶恢复后播放自动可用。

**自动生成线路（每日刷新，含 R18）**


- GitHub: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/dist/tvbox.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/dist/tvbox.json)
- 代理: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/tvbox.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/tvbox.json)
- my.json（含 R18）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/my.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/my.json)

## noproxy.json 说明

原配置里的采集站绝大多数在无代理环境下已无法连接（域名解析失败或被重置）。本线路只保留**实测可直连**的资源站，逐个验证到「能取到 m3u8 且能播」为止：

| 站点 | API | 可用分类 |
| --- | --- | --- |
| 🍿 无尽资源 | `api.wujinapi.me` | 55 个（含电影/剧集/综艺/动漫/短剧/伦理） |
| 🎬 非凡资源 | `api.ffzyapi.com` | 27 个 |
| 🎞️ 百度资源 | `api.apibdzy.com` | 26 个 |

- **分类已剔除空分类**：这些采集站的「电影/电视剧/综艺/动漫」顶层分类返回空列表，只保留叶子分类，首次进入不会遇到空白页。
- **直播**：只留实测可直连的 `live.txt` 与 `hsck` 两个源。
- **spider**：指向 `fl/999.jar`（经 GitHub 代理分发），用于需要爬虫的站点；上面三个站为 `type:1` 标准采集接口，不依赖 spider。

## 项目结构

```
tvbox_config/
├── config/                 # 配置文件
│   ├── sources.yaml        # 源列表配置
│   └── history.yaml        # 历史记录（自动生成）
├── dist/                   # 生成的 JSON 文件
│   ├── tvbox.json          # 不含 R18
│   └── my.json             # 含 R18
├── src/tvbox_config/       # 源代码包
│   ├── __init__.py         # 公开 API
│   ├── app.py              # 主程序入口
│   ├── _check.py           # `uv run check` 入口
│   ├── decrypt.py          # AES-CBC / base64 解密
│   ├── http_client.py      # HTTP 客户端 (httpx)
│   ├── json_builder.py     # JSON 输出生成
│   ├── logger.py           # 日志模块
│   ├── models.py           # 数据模型
│   └── source_manager.py   # YAML 配置管理
├── tests/                  # 测试
├── pyproject.toml
├── uv.lock
└── AGENTS.md               # opencode 项目指引
```

## 本地运行

```bash
# 安装依赖
uv sync

# 运行程序
uv run tvbox-config

# 跑测试
uv run pytest
```

## 开发

```bash
# 一键检查（lint + format + type check）
uv run check

# 或分别执行
uv run ruff check src/tvbox_config/
uv run ruff format src/tvbox_config/
uv run ty check src/tvbox_config
```

## 自动更新

项目配置了 GitHub Actions，每天 03:00 UTC（11:00 北京时间）自动检测并更新可用的 TVBox 线路。

## 配置文件说明

编辑 `config/sources.yaml` 添加或修改数据源：

```yaml
sources:
  - name: "源名称"
    urls:
      - "https://example.com/1.json"
      - "https://example.com/2.json"
    encrypted: false  # 是否为加密源
    r18: false       # 是否为 R18 源
```

- `name`: 数据源名称
- `urls`: URL 列表（按顺序检查，第一个可用的将被使用）
- `encrypted`: 是否为加密源（优先本地 Python 解密，失败后回退到解密 API）
- `r18`: 是否为 R18 源（R18 源只会出现在 my.json 中）
