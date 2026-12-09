# 摸鱼源优化报告

- 原始站点数: 109
- 体检剔除站点数: 21
- 优化后站点数: 87
- 精简版站点数: 85
- 探测主机数: 69
- 探测无法连通主机数: 15
- 探测异常响应主机数: 3

## 资源本地化

| 本地文件 | 大小 (B) | md5 |
| --- | --- | --- |
| `moyu/assets/360.json` | 11332 | `b63b6328578f05a05ad1aa4e64c0014f` |
| `moyu/assets/bili_gequ.json` | 8484 | `fa9d3115c81ba6460736e215622e7b25` |
| `moyu/assets/bili_heji.json` | 47957 | `0cfef3d50340a7e109dff5e78478a242` |
| `moyu/assets/bili_junior.json` | 31796 | `1de2d3b28cd00c0137fb63964e42dcf1` |
| `moyu/assets/bili_kids_edu.json` | 3714 | `80d910d413964349ed0ae48c2661ed16` |
| `moyu/assets/bili_primary.json` | 9659 | `3c31407904d0cdc57deffeaaaf196f82` |
| `moyu/assets/bili_senior.json` | 32078 | `c38ce368c83e6a48f3b6880544463fae` |
| `moyu/assets/douban.json` | 17091 | `75b10675e85053e182eb34c106116389` |
| `moyu/assets/fishdrive.json` | 1537 | `9353fcbbe681360f7a45ab82d65d403a` |
| `moyu/assets/lyjszx.txt` | 25 | `b48a34ee8f44543f7c88e8685e3be5d8` |
| `moyu/assets/moli9.txt` | 26 | `ba79d9eaa53770dd9a93ed6fde45524a` |
| `moyu/assets/share.json` | 23953 | `0e6218f437e5489e262c13b17325fd56` |
| `moyu/assets/tmdb.json` | 27050 | `fa43617ec604110a5eeb225d097d11b7` |
| `moyu/assets/wogg.json` | 13956 | `06a32d3999e2489ce2e223d50115161f` |
| `moyu/jar/moyu-spider-2060e2de.zip` | 4047326 | `2060e2de432396fb0244d0f0f4f56702` |

## 线路探测

| 站点 key | 名称 | 线路 | 状态 | 耗时 (s) |
| --- | --- | --- | --- | --- |
| `HonHon` | 🍅┆红红┆短剧 | https://honhon.wya6.com | 404 | 0.22 |
| `Wogg` | 👽️┆玩偶┆4K | https://wogg.xxooo.cf | ConnectError | 0.08 |
| `Wogg` | 👽️┆玩偶┆4K | https://woggpan.888484.xyz | 200 | 0.38 |
| `Wogg` | 👽️┆玩偶┆4K | https://www.wogg.live | 200 | 2.14 |
| `Wogg` | 👽️┆玩偶┆4K | http://woggpan.xxooo.cf | ConnectError | 0.08 |
| `FishMuou` | 🪵┆木偶┆4K | https://www.muoua.top | 200 | 0.35 |
| `FishMuou` | 🪵┆木偶┆4K | https://333.333291.xyz | 200 | 0.38 |
| `FishMuou` | 🪵┆木偶┆4K | https://666.666291.xyz | 200 | 1.80 |
| `KanJu` | 🎬┆流映┆4K | https://kanju.ai | 200 | 0.64 |
| `Rebo` | 🍓┆热播┆APP | http://v.rbotv.cn | 200 | 0.06 |
| `Libvio` | 📺┆立播┆4K | https://libviofabu.com | 200 | 0.97 |
| `Libvio` | 📺┆立播┆4K | https://libvio.app | 200 | 2.53 |
| `Libvio` | 📺┆立播┆4K | https://libfabu.com | 200 | 1.37 |
| `Libvio` | 📺┆立播┆4K | https://libviogroup.github.io | 200 | 0.26 |
| `SeedHub` | 🌱┆Seed┆4K | https://sidhub.cc | 403 | 1.81 |
| `SeedHub` | 🌱┆Seed┆4K | https://seeduck.cc | 403 | 0.80 |
| `SeedHub` | 🌱┆Seed┆4K | https://hubdog.cc | 403 | 1.01 |
| `PanWebShare123` | 😎┆123┆4K | https://123panfx.com | 200 | 0.99 |
| `PanWebShare123` | 😎┆123┆4K | https://pan1.me | 200 | 1.44 |
| `PanWebShareGuangYa` | 😉┆光鸭┆4K | https://www.guangya.net | 200 | 0.57 |
| `WoNiu` | 🐌┆蜗牛┆4K | https://wn4k.com/ | 200 | 3.40 |
| `Qiwei` | 🌈┆七味┆4K | https://www.qwnull.com | 200 | 2.57 |
| `Qiwei` | 🌈┆七味┆4K | https://www.qwmkv.com | 200 | 2.16 |
| `Qiwei` | 🌈┆七味┆4K | https://www.qwfilm.com | 200 | 1.35 |
| `Qiwei` | 🌈┆七味┆4K | https://www.qnmp4.com | ConnectError | 0.71 |
| `Qiwei` | 🌈┆七味┆4K | https://www.qnnull.com | 200 | 2.20 |
| `Qiwei` | 🌈┆七味┆4K | https://www.qnhot.com | 200 | 1.17 |
| `Qiwei` | 🌈┆七味┆4K | https://www.qncool.com | 200 | 1.55 |
| `gying` | 👀┆观影┆4K | https://www.教父.com | INVALID_HOST | 0.00 |
| `gying` | 👀┆观影┆4K | https://www.星际穿越.com | INVALID_HOST | 0.00 |
| `gying` | 👀┆观影┆4K | https://www.楚门的世界.com | INVALID_HOST | 0.00 |
| `gying` | 👀┆观影┆4K | https://www.泰坦尼克号.com | INVALID_HOST | 0.00 |
| `gying` | 👀┆观影┆4K | https://www.盗梦空间.com | INVALID_HOST | 0.00 |
| `gying` | 👀┆观影┆4K | https://www.肖申克的救赎.com | INVALID_HOST | 0.00 |
| `gying` | 👀┆观影┆4K | https://www.阿甘正传.com | INVALID_HOST | 0.00 |
| `gying` | 👀┆观影┆4K | https://www.黑客帝国.com | INVALID_HOST | 0.00 |
| `FishDuoduo` | 🍀┆多多┆4K | https://tv.yydsys.top | 200 | 2.82 |
| `FishDuoduo` | 🍀┆多多┆4K | https://tv.yydsys.cc | 200 | 1.58 |
| `FishDuoduo` | 🍀┆多多┆4K | https://tv.214521.xyz | 200 | 1.28 |
| `Fishhuajuan` | 🌸┆花卷┆4K | https://www.hjzhencai.top | 200 | 0.37 |
| `Fishhuajuan` | 🌸┆花卷┆4K | https://www.huanjuanwp.shop | 200 | 0.64 |
| `FishHuban` | 🐅┆虎斑┆4K | http://xhban.xyz | 200 | 1.28 |
| `FishHuban` | 🐅┆虎斑┆4K | http://38.76.197.172:16969 | 200 | 1.23 |
| `Fishshayang` | 🤭┆傻样┆4K | http://xsayang.fun | 200 | 3.28 |
| `Fishshayang` | 🤭┆傻样┆4K | http://38.76.197.172:12521 | 200 | 1.26 |
| `Fishgege` | 💫┆八零┆4K | https://woog.nxog.eu.org | 200 | 1.14 |
| `Fishgege` | 💫┆八零┆4K | https://ogkk.nxog.eu.org | 200 | 0.88 |
| `Fishgege` | 💫┆八零┆4K | https://woog.430520.xyz | 200 | 3.33 |
| `Wwys` | 🍙┆糯米┆影视 | https://vip.wwgz.cn:5200 | 200 | 0.13 |
| `CZ` | 🏭┆厂长┆影视 | https://www.4kcz.com | 403 | 0.69 |
| `CZ` | 🏭┆厂长┆影视 | https://www.cz4k.com | 403 | 0.81 |
| `CZ` | 🏭┆厂长┆影视 | https://cz01.tv | 200 | 1.58 |
| `CZ` | 🏭┆厂长┆影视 | https://cz01.vip | 200 | 0.68 |
| `CZ` | 🏭┆厂长┆影视 | https://www.czzy.site | 200 | 0.68 |
| `CZ` | 🏭┆厂长┆影视 | https://czzy.top | 403 | 0.81 |
| `wencai` | ✏️┆文才┆影视 | https://www.tjrongze.com | 200 | 1.38 |
| `wencai` | ✏️┆文才┆影视 | https://y2s52n7.com | 200 | 1.58 |
| `wencai` | ✏️┆文才┆影视 | https://m.hkybqufgh.com | ConnectTimeout | 10.04 |
| `wencai` | ✏️┆文才┆影视 | https://m.sizhengxt.com | 200 | 1.53 |
| `wencai` | ✏️┆文才┆影视 | https://m.9zhoukj.com | ConnectError | 2.19 |
| `wencai` | ✏️┆文才┆影视 | https://m.jiabaide.cn | 200 | 1.47 |
| `SaoHuo` | 🌶️┆骚火┆影视 | https://shdy5.us | 522 | 0.66 |
| `JSo` | 🐾┆珈珈┆搜索 | https://j-so.com | ConnectError | 0.08 |
| `Tiu6` | 🍭┆Tiu6┆搜索 | https://www.tiu6.cn | ConnectError | 2.20 |
| `Kanqiu` | ⚽┆看球┆体育 | http://www.88kanqiu.one | 200 | 0.54 |
| `TingBook` | 📻┆六月┆有声 | https://app.365ting.com | 500 | 0.39 |
| `TingBookJinXia` | 🎙️┆堇夏┆有声 | https://m.ting15.com | 200 | 0.32 |
| `热播影视` | 热播 • APP | http://v.rbotv.cn | 200 | 0.06 |
| `马猴影视` | 马猴 • APP | https://skykb.com | 200 | 0.84 |
| `蓝鹰` | 蓝鹰 • APP | http://103.217.190.91:5566 | 500 | 0.08 |

## 全线路失效站点

- `gying` 👀┆观影┆4K
- `JSo` 🐾┆珈珈┆搜索
- `Tiu6` 🍭┆Tiu6┆搜索

## 站点体检

- 体检时间: 2026-12-09T05:20:18Z
- 剔除站点: 21
  - `919TY`
  - `CZ`
  - `Gugu`
  - `HonHon`
  - `HuangYou`
  - `JSo`
  - `KaiFan`
  - `Manbo`
  - `QiutongTY`
  - `SeedHub`
  - `SuiYuan`
  - `TangPing`
  - `TingYou`
  - `TvDy`
  - `VideoX`
  - `XieHui`
  - `YGP`
  - `bl`
  - `素笺`
  - `蓝鹰`
  - `马猴影视`
- 只保留有货分类: 0 站

## 优化动作

- spider jar 与全部 ext 资源镜像到本仓库: 原站失效不再影响使用
- 站点内多线路按存活状态与响应耗时重排: 失效线路置后、精简版直接剔除
- 按 `api + ext` 去重: 移除重复站点
- 全线路失效站点移到列表末尾: 精简版直接剔除
- `searchable: 0` 的站点移除 `quickSearch`; 工具类站点补 `searchable: 0`
- 精简版剔除 127.0.0.1 本地依赖: wallpaper / danmaku / lives
- 真实播放器体检（`uv run moyu-audit`）剔除不可用站点、修剪空分类
