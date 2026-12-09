# TVBox Config — 项目指引

## 概述

TVBox 数据源检测与 JSON 生成工具。获取 TVBox 源 URL，解密加密源（AES-CBC / base64），验证内容，并生成 `tvbox.json` / `my.json` 输出文件。通过 GitHub Actions 每日自动运行。

## 技术栈

| 类别           | 选型                           |
| -------------- | ------------------------------ |
| Python         | 3.12+                          |
| 包管理器       | `uv`（不使用 pip/poetry/conda）|
| 检查 + 格式化  | `ruff`                         |
| 类型检查       | `ty`                           |
| 测试           | `pytest` + `pytest-cov`        |
| HTTP 模拟      | `respx`                        |
| 构建           | `hatchling`                    |

## 项目结构

```
tvbox_config/
├── src/tvbox_config/          # 源码包
│   ├── __init__.py            # 公开 API 导出
│   ├── app.py                 # 主 App 类，CLI 入口
│   ├── _check.py              # `uv run check` 入口（ruff + ty）
│   ├── decrypt.py             # AES-CBC / base64 解密函数
│   ├── http_client.py         # httpx 封装，okhttp UA
│   ├── json_builder.py        # JSON 输出模块级函数
│   ├── logger.py              # 日志输出到 stderr
│   ├── models.py              # Source / AvailableSource 数据类
│   └── source_manager.py      # YAML 配置加载/保存
├── config/
│   ├── sources.yaml           # 源定义
│   └── history.yaml           # 上次成功状态
├── dist/                      # 生成的 JSON 输出
├── moyu/                      # 摸鱼源：source 快照 / assets 资源 / jar / 生成结果
├── xiaosa/                    # 潇洒 APP 源：source 快照 / assets 配置 / jar / 生成结果
├── tests/                     # pytest 测试
├── .github/workflows/         # CI：daily_update.yml
├── pyproject.toml
└── AGENTS.md
```

## 命令

```bash
uv sync                  # 安装/同步依赖
uv run tvbox-config      # 主程序：检测源，生成 JSON
uv run moyu-build        # 摸鱼源：探测线路、镜像资源、生成 moyu/*.json
uv run xiaosa-build      # 潇洒 APP 源：拉上游快照、探测后端、生成 xiaosa/*.json
uv run check             # 运行 ruff check + ruff format --check + ty check
uv run ruff check .      # 仅检查格式
uv run ruff format .     # 仅格式化
uv run ty check          # 仅类型检查
uv run pytest            # 运行测试（含覆盖率）
uv add <package>         # 添加生产依赖
uv add --dev <package>   # 添加开发依赖
```

## 代码规范

### 结构
- **src-layout** 位于 `src/tvbox_config/`
- 无状态转换 → 模块级函数（`decrypt.py`, `json_builder.py`, `logger.py`, `_check.py`）
- 有状态/生命周期对象 → 类（`HttpClient`, `SourceManager`, `App`）
- 数据容器 → `@dataclass` 配合 `to_dict()` / `from_dict()`（`models.py`）

### 风格（ruff 强制）
- 目标 Python 3.12，行宽 100
- 字符串使用双引号
- 缩进使用空格
- 导入顺序：标准库 → 第三方 → 本地（空行分隔）
- 所有函数需标注返回类型
- 类级常量使用 `ClassVar`
- `@classmethod` 返回类型使用 `Self`
- 代码中不写注释（`pyproject.toml` 配置中的文档字符串除外）

### 格式化（ruff）
```bash
ruff format . && ruff check . --fix
```

### 日志
- 通过 `logger.py` 的 `get_logger()` 使用 `logging`
- 格式：`[HH:MM:SS] [LEVEL] message`
- 输出到 stderr
- `logger.info()` 用于里程碑
- `logger.debug()` 用于每个 URL 的进度
- `logger.error()` 用于失败
- 数据源日志模板：
  - 加密：以 `⏳ 解密数据源: {name} - {url}` 开头
  - 非加密：以 `⏳ 检查数据源: {name} - {url}` 开头
  - 成功：`✅ 可用数据源: {name} - {url}`
  - 所有 URL 用尽：`🚫 不可用数据源: {name}`

### HTTP 客户端
- UA：`okhttp/4.12.0`
- `follow_redirects=True`
- 连接超时：5s，读取超时：30s
- 任何 `httpx.HTTPError` → 返回 `None`

### 解密（source.encrypted == true）
- 优先本地 Python 解密：
  1. 获取源 URL 的原始内容
  2. 如果已是 JSON（包含 `spider` + `sites` 键的 dict）→ 跳过解密
  3. 如果包含 `xxxxxxxx**` 模式 → 尝试 base64 解码
  4. 如果以 `2423` 开头 → 尝试 AES-CBC 解密
- 回退：尝试远程解密 API 端点（`DECRYPT_URLS`）

### 解密 API URL（定义在 `App.DECRYPT_URLS`）
1. `https://feiyangdigital.v1.mk/api/jiemi.php?url=`
2. `https://www.饭太硬.net/jm/jiemi.php?url=`

## 依赖

### 生产依赖
- `dirtyjson` — 宽松 JSON 解析器
- `httpx` — HTTP 客户端
- `pyyaml` — YAML 配置解析器
- `pycryptodome` — AES-CBC 解密

### 开发依赖
- `ruff` — 检查器 + 格式化工具
- `ty` — 类型检查器
- `pytest` + `pytest-cov` — 测试 + 覆盖率
- `respx` — HTTP 模拟测试

## GitHub Actions

通过 `.github/workflows/daily_update.yml` 每天 03:00 UTC 运行：

1. 检出代码 + 安装 uv + Python 3.12
2. `uv sync`
3. `uv run tvbox-config`
4. 如果 `dist/` 或 `config/` 有变化 → 提交并推送

## 内容验证（JSON）

使用 `dirtyjson` 解析后得到包含 **同时存在** 且非空的 `"spider"` 和 `"sites"` 键的 dict，则该源有效。

## 摸鱼源（moyu）

- 真源是 `moyu/source/moyu.raw.json`（上游接口快照，不手改），`moyu.py` 只负责把它渲染成订阅。
- 生成物：`moyu/moyu.json`（raw 镜像，87 站）、`moyu-jsdelivr.json`、`moyu-ghproxy.json`、`moyu-lite.json`、`REPORT.md`。
- 合并：`MOYU.merge_sources` 指向 `xiaosa/source/xiaosa-app.raw.json`，`merge_sites()` 只并入「`csp_` 类名确实在摸鱼 jar 里」的站点（类覆盖 4 个，体检后可用 2 个），判定靠 `jar_classes()` 扫 dex，不写死名单。
- 站点体检：`uv run moyu-audit --service http://127.0.0.1:55991 --only KEY1,KEY2` 用修狗TV 的
  `companion-service.jar` 逐站真跑 `homeContent` + `categoryContent`（pg=1,2），写
  `moyu/source/site-audit.json`（`drop` 剔除名单 + `categories` 空分类修剪名单）。`build_config`
  读这份结果：`drop` 里的站不进订阅，`categories` 里的站只保留有货分类。工具类站点
  （`tool_keys`）不参与剔除/修剪；没有体检文件时行为与以前完全一致。
- `spider` 与 ext 资源地址一律改写成本仓库镜像，jar 用内容 md5 命名（`moyu-spider-<md5>.zip`），避免 TVBox 复用旧缓存。
- jar 存成 `.zip` 后缀：jsDelivr 对 `.jar` 返 403，而播放器按 `md5(URL)` 落盘成 `.jar` 后加载，不看后缀。
- jsDelivr 的 `@main` 有约 12 小时缓存；改完订阅后要 `curl https://purge.jsdelivr.net/gh/saber1008611/tvbox_config@main/<path>` 让它立刻生效。
- 线路排序依据 `probe.json`：`ALIVE(0) < PROTECTED(1) < DEGRADED(2) < DEAD(3)`，同档按耗时升序。
- `--refresh` 重下 jar 与 14 个 ext 资源；`--no-probe` 复用 `probe.json`；都不加则重新探测。
- CI 用 `moyu_update.yml`（每周一）跑 `--refresh --no-probe`，不在 Actions 里探测（机房对国内站点结果不可信）。

## 潇洒 APP 源（xiaosa）

- 上游是 `qist/tvbox` 的 `xiaosa/api.json`（113 站），只保留 `name` 标注 `APP` 的 17 个（`csp_App*` 等直连影视 App 的 spider）。
- 真源是 `xiaosa/source/xiaosa-app.raw.json`（`--refresh` 时用 `api.json` 过滤生成），`xiaosa.py` 只负责渲染。
- 生成物：`xiaosa/app.json`（raw 镜像）、`app-jsdelivr.json`、`app-ghproxy.json`、`app-lite.json`、`REPORT.md`。
- 上游 `spider` 是相对路径 `./spider.jar;md5;...`，必须改写成镜像绝对地址，否则播放器解析不了。
- 镜像 jar 同样存成 `.zip` 后缀（原因同摸鱼源）。
- ext 是外链配置（cos / 123clouddisk / oss），内容里才是真实后端域名；`probe_assets=True` 会把后端域名解析出来一起探测，后端不通的源在精简版剔除。
- 通用逻辑在 `mirror.py` 的 `Mirror` 数据类里，`moyu.py` / `xiaosa.py` 各自只声明一份配置；新增同类订阅照抄 `xiaosa.py`。
- 播放器一次只加载一个 jar（`spider.split(";md5;")` 取第一个），且两个 jar 的混淆类交集仅 10%，所以「合并」只能合并站点、不能合并 jar。
- CI 用 `xiaosa_update.yml`（每周一 04:30 UTC）跑 `--refresh --no-probe`。

## 测试

测试文件放在 `tests/`，目录结构与源码对应：

```bash
uv run pytest -v -s    # 详细模式，不截断输出
uv run pytest          # 默认模式（含覆盖率）
```

对测试网络相关代码时，使用 `respx` 模拟 HTTP。
