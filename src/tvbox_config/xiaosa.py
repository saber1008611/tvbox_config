from typing import Any

from . import mirror as engine
from .mirror import Mirror

UPSTREAM = "https://raw.githubusercontent.com/qist/tvbox/master/xiaosa"

APP_MARKER = "APP"
GLOBAL_KEYS: tuple[str, ...] = ("spider", "logo", "parses", "rules", "doh", "flags", "ads")


def app_only(payload: dict[str, Any]) -> dict[str, Any]:
    config: dict[str, Any] = {key: value for key, value in payload.items() if key in GLOBAL_KEYS}
    config["sites"] = [
        site for site in payload.get("sites", []) if APP_MARKER in str(site.get("name", ""))
    ]
    return config


XIAOSA = Mirror(
    slug="xiaosa",
    title="潇洒 APP 源",
    output_name="app",
    source_name="xiaosa-app",
    base_url=UPSTREAM,
    assets={
        "./json/ky4kbgq7b273.json": "ky4kbgq7b273.json",
        "https://dyttandroid04-1372779881.cos.ap-shanghai.myqcloud.com/app_dyttandroid.txt": (
            "dytt.txt"
        ),
        "https://1848463092.cdn.123clouddisk.com/1848463092/cct/az.txt": "juzhi.txt",
        "https://1851089669.cdn.123clouddisk.com/1851089669/44107727": "huayi.txt",
        "https://xpgandroid03-1372779881.cos.ap-beijing.myqcloud.com/app_xpg_android.txt": (
            "xpg.txt"
        ),
        "https://lanyingjisu.oss-cn-wuhan-lr.aliyuncs.com/lyjszx.txt": "lyjszx.txt",
        "https://allinadmin.oss-cn-hangzhou.aliyuncs.com/bk/9.txt": "moli9.txt",
        (
            "https://pic7.fukit.cn/autoupload/gE6Y0Af2tjXBCNig6CtNDI12_FRYNb81z6UPhMWD8iI"
            "/20251224/dJkT/1080X1080/logo.jpg/webp"
        ): "logo.webp",
    },
    mirrors={
        "raw": "https://raw.githubusercontent.com/saber1008611/tvbox_config/main/xiaosa",
        "jsdelivr": "https://cdn.jsdelivr.net/gh/saber1008611/tvbox_config@main/xiaosa",
        "ghproxy": (
            "https://gh-proxy.com/https://raw.githubusercontent.com/saber1008611/"
            "tvbox_config/main/xiaosa"
        ),
    },
    jar_url=f"{UPSTREAM}/spider.jar",
    jar_pattern="xiaosa-spider-*.zip",
    jar_suffix=".zip",
    api_url=f"{UPSTREAM}/api.json",
    snapshot_filter=app_only,
    probe_assets=True,
    extra_actions=(
        "- 只保留上游 `name` 标注 `APP` 的站点: csp_App* 系列, 其余站点不进本订阅",
        "- 丢弃 `wallpaper` / `danmaku` / `lives` 里的 127.0.0.1 本地依赖, 避免 TVBox 连本地端口",
        "- ext 配置文件里的真实后端域名一起探测: 后端不通的 APP 源在精简版直接剔除",
    ),
)


def main() -> None:
    engine.main(XIAOSA, prog="xiaosa-build")


if __name__ == "__main__":
    main()
