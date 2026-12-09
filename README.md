# tvbox_config
- jsDelivr（推荐，国内直连）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/r18.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/r18.json)
- GitHub 代理: [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json)
- GitHub 源: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/r18.json)

## 摸鱼源

上游「摸鱼 TVBox 接口」已镜像到本仓库，jar 与 ext 资源全部本地化，并做了线路择优、去重与字段归一；潇洒源里摸鱼 jar 能跑的那几个 APP 站点（类覆盖 4 个，体检后真能出片的是蓝鸟 / 茉莉）也合并进了这份订阅（共 87 站点）。

| 版本 | 地址 |
| --- | --- |
| 全量（GitHub） | [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu.json) |
| 全量（jsDelivr） | [https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/moyu/moyu-jsdelivr.json](https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/moyu/moyu-jsdelivr.json) |
| 全量（gh-proxy） | [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu-ghproxy.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu-ghproxy.json) |
| 精简版 | [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu-lite.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/moyu/moyu-lite.json) |

三个全量版本内容一致，只是资源下载地址不同，哪个快用哪个。构建方式、优化项、合并口径与探测报告见 [moyu/README.md](moyu/README.md)。

```bash
uv run moyu-build              # 重新探测线路并重建
uv run moyu-build --no-probe   # 复用 probe.json 快速重建
uv run moyu-build --refresh    # 上游更新后重新下载 jar 与资源
```

## 潇洒 APP 源

从上游「潇洒 TVBox 接口」里挑出所有标注为 APP 的源（17 个直连影视 App 的 spider），单独做成一份订阅，jar 与 ext 配置全部镜像到本仓库，并对 `ext.host` 与配置里的真实后端域名一起探测。

| 版本 | 地址 |
| --- | --- |
| 全量（GitHub） | [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app.json) |
| 全量（jsDelivr） | [https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/xiaosa/app-jsdelivr.json](https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/xiaosa/app-jsdelivr.json) |
| 全量（gh-proxy） | [https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app-ghproxy.json](https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app-ghproxy.json) |
| 精简版 | [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app-lite.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa/app-lite.json) |

这 17 个里蓝鸟 / 茉莉也并进了摸鱼订阅（马猴 / 蓝鹰 后端返回 500，体检时已剔除）；剩下 13 个必须用这份订阅，因为播放器一次只加载一个 jar，摸鱼 jar 里没有它们要的 `AppFox / AppYQK / Gulu / YunDuo / Hxq / AppV7 / App99 / AppDrama` 这 8 个类。收录范围、优化项与探测报告见 [xiaosa/README.md](xiaosa/README.md)。

```bash
uv run xiaosa-build              # 重新探测线路并重建
uv run xiaosa-build --no-probe   # 复用 probe.json 快速重建
uv run xiaosa-build --refresh    # 重拉上游 api.json、jar 与 ext 配置
```

## 镜像引擎

`src/tvbox_config/mirror.py` 是两份订阅共用的引擎：快照加载、jar 与 ext 资源本地化、线路探测与排序、去重、字段归一、报告生成。`moyu.py` / `xiaosa.py` 各自只声明一份 `Mirror` 配置，新增同类订阅照抄即可。

```
moyu/                       # 摸鱼源
├── source/moyu.raw.json    # 上游接口快照（唯一真源，不手改）
├── assets/                 # ext 外链资源本地化副本（14 个）
├── jar/                    # 摸鱼 spider（内容 md5 命名，.zip 后缀以避开 jsDelivr 的 jar 拦截）
├── moyu.json               # 全量（raw 镜像）
├── moyu-jsdelivr.json      # 全量（jsDelivr 镜像）
├── moyu-ghproxy.json       # 全量（gh-proxy 镜像）
├── moyu-lite.json          # 精简版
├── probe.json              # 线路探测缓存
└── REPORT.md               # 探测与优化报告

xiaosa/                     # 潇洒 APP 源
├── source/xiaosa-app.raw.json  # 上游 api.json 中 APP 站点快照
├── assets/                 # ext 配置本地化副本
├── jar/                    # 潇洒 spider（内容 md5 命名）
├── app.json                # 全量（raw 镜像）
├── app-jsdelivr.json       # 全量（jsDelivr 镜像）
├── app-ghproxy.json        # 全量（gh-proxy 镜像）
├── app-lite.json           # 精简版
├── probe.json              # 线路探测缓存
└── REPORT.md               # 探测与优化报告
```

## 自动更新

| 工作流 | 频率 | 作用 |
| --- | --- | --- |
| `daily_update.yml` | 每天 03:00 UTC | 检测 `config/sources.yaml` 里的源，重建 `dist/tvbox.json` / `dist/my.json` |
| `moyu_update.yml` | 每周一 04:00 UTC | 同步摸鱼上游 jar 与 ext 资源，重建 `moyu/` |
| `xiaosa_update.yml` | 每周一 04:30 UTC | 同步潇洒上游快照、jar 与 ext 配置，重建 `xiaosa/` |

两个镜像工作流都跑 `--refresh --no-probe`：资源重新拉，线路探测复用仓库里的 `probe.json`（GitHub 机房探测国内站点结果不可信）。想更新线路排序，在本机跑一次 `uv run moyu-build` / `uv run xiaosa-build` 再提交。

## 本地运行

```bash
uv sync                  # 安装依赖
uv run tvbox-config      # 检测源并生成 dist/*.json
uv run pytest            # 跑测试
uv run check             # ruff check + ruff format --check + ty check
```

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
