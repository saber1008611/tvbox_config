# 潇洒 APP 源（xiaosa）

从上游「潇洒 TVBox 接口」（`qist/tvbox` 的 `xiaosa/api.json`）里挑出**所有标注为 APP 的源**，单独做成一份订阅，jar 与 ext 配置全部镜像到本仓库，并做线路择优与后端可用性探测。

## 订阅地址

| 版本 | 地址 | 说明 |
| --- | --- | --- |
| 全量（GitHub） | `https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app.json` | 17 个 APP 源，含失效线路（排在最后） |
| 全量（jsDelivr） | `https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/xiaosa/app-jsdelivr.json` | 资源走 jsDelivr CDN，国内可用 |
| 全量（gh-proxy） | `https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app-ghproxy.json` | 资源走 gh-proxy 加速 |
| 精简版 | `https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app-lite.json` | 剔除后端不通的源（当前 15 个） |

三个全量版本内容一致，区别只在 `spider` jar、ext 配置与 logo 的下载地址，哪个快用哪个。

> 这 17 个里，蓝鸟 / 茉莉 也合并进了[摸鱼订阅](../moyu/README.md)（那 2 个类摸鱼 jar 里有；马猴 / 蓝鹰 后端 500，体检时已从摸鱼订阅剔除）。剩下 13 个必须在**这份**订阅里用，因为播放器一次只加载一个 jar，摸鱼 jar 缺 `AppFox / AppYQK / Gulu / YunDuo / Hxq / AppV7 / App99 / AppDrama` 这 8 个类，两个 jar 的混淆基础设施类又拼不起来。

## 收录范围

上游 `api.json` 共 113 个站点，本订阅只保留 `name` 里标注 `APP` 的 17 个（都是 `csp_App*` / `csp_Gulu` / `csp_Hxq` / `csp_YunDuo` / `csp_AppQi` / `csp_AppGet` 这类直连影视 App 接口的 spider）：

热播、快映、一起、咕噜、布布、马猴、韩圈、师兄、剧圈、半日、天堂、橘汁、华谊、苹果、蓝鹰、蓝鸟、茉莉。

`戏曲多多`（`csp_AppLY`）虽然也是 App 型 spider，但上游没标 `APP`，按「标明为 APP 源」的口径未收录；要收只需在 `src/tvbox_config/xiaosa.py` 的过滤里加一条。

## 目录结构

```
xiaosa/
├── source/xiaosa-app.raw.json   # 上游 api.json 中 APP 站点的快照（含 parses/rules/doh/ads）
├── assets/                      # ext 外链配置本地化副本
│   ├── ky4kbgq7b273.json        # 快映 fox 的 apiDomain
│   ├── dytt.txt                 # 天堂后端
│   ├── xpg.txt                  # 苹果后端
│   ├── juzhi.txt                # 橘汁后端
│   ├── huayi.txt                # 华谊后端
│   ├── lyjszx.txt               # 蓝鸟后端
│   ├── moli9.txt                # 茉莉后端
│   └── logo.webp                # 接口 logo
├── jar/xiaosa-spider-<md5>.jar  # 潇洒 spider（内容寻址命名）
├── probe.json                   # 最近一次线路探测结果（构建时复用）
├── app.json                     # 全量（raw 镜像）
├── app-jsdelivr.json            # 全量（jsDelivr 镜像）
├── app-ghproxy.json             # 全量（gh-proxy 镜像）
├── app-lite.json                # 精简版
└── REPORT.md                    # 每次构建的探测与优化报告
```

## 优化内容

1. **APP 源筛选**：只留 `name` 标注 `APP` 的站点，去掉磁力、网盘、B站、听书、直播等无关条目，订阅体积从 113 站降到 17 站，加载和搜索都快。
2. **spider 本地化**：上游 `spider` 是相对路径 `./spider.jar;md5;eed946...`，直接搬用任何播放器都解析不了；这里把 jar 存进 `xiaosa/jar/`，改写成 `镜像地址/jar/<name>;md5;<现算 md5>`。
3. **ext 配置本地化**：6 个 APP 源的后端地址写在 `cos.myqcloud.com`、`cdn.123clouddisk.com`、`oss-cn-*.aliyuncs.com` 的外链配置文件里（`app_dyttandroid.txt`、`az.txt`、`44107727`、`app_xpg_android.txt`、`lyjszx.txt`、`bk/9.txt`），这些链接是最容易失效的一环；全部下载进 `xiaosa/assets/` 并改写引用，上游删文件也不影响。
4. **后端域名探测**：把本地化后的 ext 配置里真正的后端域名（如 `122.228.193.199:30399`、`vip1.hzhcbkj.cn`、`43.248.117.94:7788`）解析出来一起探测，而不只探测 `ext.host`。后端连不上 ⇒ 整个 APP 源不可用，精简版直接剔除。
5. **线路择优**：`ext.host` / `ext.url` 多线路按「存活 → 403 → 5xx → 连不上」排序，同档按耗时升序；超时会重试一次再下结论。
6. **失效清理**：全线路失效的站点（当前 `师兄`、`半日99`）移到末尾，精简版删除。
7. **本地依赖剔除**：上游 `wallpaper` / `danmaku` 指向 `127.0.0.1:9978`，`lives` 是空对象 `[{}]`，全部丢弃，播放器不会再去连本机端口。
8. **字段归一**：字符串型 `type` 转整数；`searchable: 0` 的站点删掉无效的 `quickSearch`；按 `api + ext` 去重。

后端返回 500 不代表源坏了——这些 App 接口的根路径本来就不接受裸请求，`蓝鹰`（`:5566`）、`蓝鸟`（`:7788`）就是 500，仍按可用保留，只是排序靠后。

每次构建的探测明细、资源 md5、失效站点清单都写在 [REPORT.md](REPORT.md)。

## 构建

```bash
# 重新探测线路后重建（默认行为，约 20 秒）
uv run xiaosa-build

# 复用 probe.json 里的探测结果直接重建（秒级，不联网探测）
uv run xiaosa-build --no-probe

# 上游更新后：重拉 api.json 快照、jar 与全部 ext 配置，再探测、重建
uv run xiaosa-build --refresh

# 调并发 / 超时
uv run xiaosa-build --workers 24 --timeout 15
```

`--refresh` 会先用上游 `api.json` 重新生成 `xiaosa/source/xiaosa-app.raw.json`（只保留 APP 站点与 `spider/logo/parses/rules/doh/flags/ads`），再下载资源，写入新的 `xiaosa-spider-<md5>.jar` 并删掉旧文件。

## 自动更新

`.github/workflows/xiaosa_update.yml` 每周一 04:30 UTC 跑一次 `uv run xiaosa-build --refresh --no-probe`：

- 重新拉取上游 `api.json`、jar 与 ext 配置（上游换包/换域名时自动跟上）
- 复用仓库里已提交的 `probe.json`（GitHub 机房对国内 APP 后端探测结果不可信，所以不在 CI 里探测）
- 有变化才提交

线路排序想更新，在本机跑一次 `uv run xiaosa-build` 再提交即可。

## 来源

- 上游接口：`https://raw.githubusercontent.com/qist/tvbox/master/xiaosa/api.json`（`qist/tvbox`，`master` 分支）
- spider jar：`xiaosa/spider.jar`，md5 `eed94600331e52c853b7d62f621967c8`，构建时校验并镜像
- ext 配置与 logo：上游原始文件，未做内容修改
