# 潇洒 APP 源优化报告

- 原始站点数: 18
- 体检剔除站点数: 0
- 优化后站点数: 18
- 精简版站点数: 17
- 探测主机数: 13
- 探测无法连通主机数: 2
- 探测异常响应主机数: 2

## 资源本地化

| 本地文件 | 大小 (B) | md5 |
| --- | --- | --- |
| `xiaosa/assets/dytt.txt` | 65 | `cf2c8a433d078580f5a6048051618c8d` |
| `xiaosa/assets/huayi.txt` | 66 | `19d71e23d751477fdcffbf5a242d8250` |
| `xiaosa/assets/juzhi.txt` | 56 | `c653a9f493920c1b99a2d7d3b31f45a5` |
| `xiaosa/assets/ky4kbgq7b273.json` | 49 | `d5774008375bdedc2dadfe7d066a6921` |
| `xiaosa/assets/logo.webp` | 11504 | `60772f11534dd34e18835cc5c0aadd5f` |
| `xiaosa/assets/lyjszx.txt` | 25 | `b48a34ee8f44543f7c88e8685e3be5d8` |
| `xiaosa/assets/moli9.txt` | 26 | `ba79d9eaa53770dd9a93ed6fde45524a` |
| `xiaosa/assets/xpg.txt` | 65 | `cf2c8a433d078580f5a6048051618c8d` |
| `xiaosa/jar/xiaosa-spider-ac635ea1.zip` | 1769748 | `ac635ea1564b1ca2d5ab6b65b0c4c3b9` |

## 线路探测

| 站点 key | 名称 | 线路 | 状态 | 耗时 (s) |
| --- | --- | --- | --- | --- |
| `热播影视` | 热播 • APP | http://v.rbotv.cn | 200 | 0.04 |
| `多多` | 多多 • APP | https://dduotv.com | - | - |
| `师兄` | 师兄 • APP | http://appp.dsx.ac/ndsx.php | - | - |
| `剧圈99` | 剧圈 • APP | http://124.221.3.182:19987/app/bn | 200 | 0.08 |
| `半日99` | 半日 • APP | http://103.217.190.91:19987/app/bn | ConnectTimeout | 10.02 |
| `天堂` | 天堂 • APP | http://122.228.193.199:30399 | 200 | 0.08 |
| `橘汁` | 橘汁 • APP | https://juziappcc.hzhcbkj.cn | - | - |
| `华谊` | 华谊 • APP | http://43.241.18.119:18004 | 200 | 0.09 |
| `苹果` | 苹果 • APP | http://122.228.193.199:30399 | 200 | 0.08 |
| `蓝鹰` | 蓝鹰 • APP | https://xinlanyinghb.oss-cn-wuhan-lr.aliyuncs.com/lysjzx.txt | - | - |
| `蓝鸟` | 蓝鸟 • APP | http://43.248.117.94:7788 | 500 | 0.12 |
| `星缘` | 星梦 • APP | https://ys.vidz.asia/yz.txt | - | - |
| `茉莉Get` | 茉莉 • APP | http://103.236.72.182:3688 | 200 | 0.09 |

## 全线路失效站点

- `半日99` 半日 • APP

## 优化动作

- spider jar 与全部 ext 资源镜像到本仓库: 原站失效不再影响使用
- 站点内多线路按存活状态与响应耗时重排: 失效线路置后、精简版直接剔除
- 按 `api + ext` 去重: 移除重复站点
- 全线路失效站点移到列表末尾: 精简版直接剔除
- `searchable: 0` 的站点移除 `quickSearch`; 工具类站点补 `searchable: 0`
- 精简版剔除 127.0.0.1 本地依赖: wallpaper / danmaku / lives
- 真实播放器体检（`uv run moyu-audit`）剔除不可用站点、修剪空分类
- 只保留上游 `name` 标注 `APP` 的站点: csp_App* 系列, 其余站点不进本订阅
- 丢弃 `wallpaper` / `danmaku` / `lives` 里的 127.0.0.1 本地依赖, 避免 TVBox 连本地端口
- ext 配置文件里的真实后端域名一起探测: 后端不通的 APP 源在精简版直接剔除
