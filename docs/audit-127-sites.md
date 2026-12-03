# TVBOX.txt 127 站全量盘点（2026-12-03）

判定口径：`OK` = 该域名直连能返回页面且不是停放页；`500/403` = 域名活着但被门页拦（`/enter`、`/rk.php` 这类可过）；`parked` = 被停放成导航站；`fail` = 连接层失败（DNS 或 TLS 被拦）。
全部数据来自 `parts/p1..p12.json`（子代理用 web_fetch 实测，非推测）。

## 一、结论先说

- **127 个站点，只有 1 个（`5x5x18`）的脚本会读 `ext.domain`**，其余把域名写死在 `DEFAULT_HOST` / `HOST` / `SITE` / `siteUrl` 里 → 只能运行时改写，见 `bf.py`。
- **约 40 个站至少有一个域名可达**，其中真正像正常站的约 20 个；其余是停放页 / 门页 / 500。
- 播放 CDN 与站点 HTML 域名是两套域名。HTML 被墙、CDN 通——所以只要把 HTML 域名套中转，播放不用动。

## 二、逐站表

| # | key | 域名（取一个可用的） | 状态 |
|---|---|---|---|
| 1 | 毒舌影视 | m.xnhrsb.com | OK |
| 2 | 5x5x18 | www.8lk5cso.vip / uqhf6f3.vip | OK（另 3 个 fail） |
| 3 | 8X8X18 | 448128.c5g38w.com | OK |
| 4 | 9G8XX18 | www.9g88x.com | OK |
| 5 | 18AV | mjv011.com | OK |
| 6 | 51吃瓜18 | 51cg1.com | fail |
| 7 | 51黑料18 | jgecz1.yboouwcj.cc | OK |
| 8 | 57吃瓜18 | 57duanju.org | fail |
| 9 | 66在线18 | 442855.66sp025.top | 403 |
| 10 | 91吃瓜18 | www.91cg1.com | fail |
| 11 | 91大赛18 | alone.emmkaawz.cc | fail |
| 12 | 91热爆18 | rb.jnyk08.icu / api.vuecloudrb.com | OK |
| 13 | 91Porn18 | 91porn.com | fail |
| 14 | 91porna18 | 91porna.com | fail |
| 15 | 123AV18 | 123av.com | fail |
| 16 | 591AV18 | 591av.ws | 500→/enter OK |
| 17 | 718吃瓜18 | www.718yule.com | fail |
| 18 | 911爆料18 | blw66.com | fail |
| 19 | 1024吃瓜18 | 1024cg.com | fail |
| 20 | 2048成人短剧18 | mdcmai4.xyz | fail |
| 21 | 2048核基地18 | s7t8u9v0.luanlunba15.cc | OK |
| 22 | 爱果短剧18 | aigo.me | OK |
| 23 | 爱黑料18 | aiheiliao1.com | fail |
| 24 | 暗夜蜜桃18 | mitaoline.com | OK |
| 25 | 百年直播18 | api.vipmisss.com:81 | fail |
| 26 | 半糖直播18 | x.7kv5kqq7k77g.hebeisaixin.com | 403 |
| 27 | 成人卡通18 | www.cartoonporno.cc | OK |
| 28 | 橙果短剧18 | chengguodj.com | fail |
| 29 | 吃瓜全家桶18 | （9 个候选） | 全 fail |
| 30 | 吃瓜网18 | cgw666.com | fail |
| 31 | 大哥视频18 | dage.one | 500 引导页 |
| 32 | 抖音吃瓜18 | dychigua.com | fail |
| 33 | 疯猫AV18 | n-20261020.fmav786.icu | fail |
| 34 | 浮生影院18 | tv.fushengr.cc | fail |
| 35 | 高考模拟18 | ldngksapi.cc 等 9 个 API | OK×9 |
| 36 | 海角乱伦18 | www.haijiao.com | fail |
| 37 | 海角情18 | www.haijiaolove.xyz | fail |
| 38 | 海角社区18 | hjsqn.com | fail |
| 39 | 韩国Pandalive | 5721004.xyz | fail |
| 40 | 好色tv18 | x99dh.lat | 302→99dh.ws |
| 41 | 河马AV18 | 8.hmav8661.cc:8888 | 302（非标端口，中转包不了） |
| 42 | 黑料不打烊18 | hl365.com | fail |
| 43 | 黑料帝18 | heiliaodi.com | fail |
| 44 | 黑料网18 | heiliao.com | fail |
| 45 | 红果黄剧18 | huangju.net | fail |
| 46 | 蝴蝶影院18 | ptt01.com | 500 |
| 47 | 花都影视18 | hd28.huadutx.com | OK |
| 48 | 花街影院18 | jx2huajy55.a6.yachts | OK |
| 49 | 黄果短剧18 | huangguoai.io | fail |
| 50 | 黄果短剧场18 | huangguo.video | fail |
| 51 | 黄果漫剧18 | huangguoac.com | fail |
| 52 | 黄色仓库18 | www.hsck01.net | 500 |
| 53 | 今日看料18 | kanliao19.one | fail |
| 54 | 禁果短剧18 | jinguoduanju.app | OK |
| 55 | 经典老片18 | allclassic.porn | fail |
| 56 | 九合一18 | 6182094.xyz 等 9 个 | OK×9 |
| 57 | 久久网18 | www.jiujiu.live | fail |
| 58 | 聚合短剧18 | butterfly.tv | parked |
| 59 | 快感研究所18 | www.kuaigan47.top | OK（302→kuaigan55） |
| 60 | 狂飙短剧18 | ai.dramarush.tv | fail |
| 61 | 绿果短剧18 | www.lvguodj.com | OK |
| 62 | 乱伦伊甸园18 | yan.llydy53.cc | 403，入口 /rk.php |
| 63 | 萝莉岛18 | dag29jmgma1g.site | OK（面板默认页，存疑） |
| 64 | 萝莉社18 | app-1.xx16x.shop | fail |
| 65 | 麻豆社18 | madou.club | fail |
| 66 | 萌妻涩涩18 | ow63.com | fail |
| 67 | 觅番社动漫18 | aniget.org | fail |
| 68 | 蘑菇视频18 | moguds.cc | fail |
| 69 | 七猫短剧18 | 7maoduanju.com | OK |
| 70 | 妻社18 | h51.qisheh526222.org | OK×4 |
| 71 | 肉视频18 | rou66.net | 500（/enter 200） |
| 72 | 色直播聚合18 | api.hclyz.com:81/mf | json.txt OK |
| 73 | 汤头条18 | www.ttt5.best | parked |
| 74 | 套路影视18 | www.taoluyingshi.vip | OK（301） |
| 75 | 午夜剧场18 | due.wyjc9.xyz | parked/301 |
| 76 | 午夜影院18 | leaves-fall-gracefully.777hub129.xyz | fail |
| 77 | 稀饭动漫18 | next.xifanacg.com | OK |
| 78 | 小处女18 | ukqfm.myacetweay.buzz | OK |
| 79 | 星空中文影院18 | wbpe0dni.tiankongxkxk1.sbs | OK（需 token 门页） |
| 80 | 野果短剧18 | www.yeguodj.com | fail |
| 81 | 夜社短剧18 | xn--n7j2a4vqep8k-*.dongsengames.net | OK×2 |
| 82 | 樱花动漫18 | www.91yhdm.com | OK |
| 83 | 尤物百科18 | big.zkdmig.com | fail |
| 84 | 欲火聚合直播18 | api.maiyoux.com:81/mf | fail |
| 85 | 直播录屏18 | www.lubosp.com | OK |
| 86 | 主播视频18 | xx9.com | fail |
| 87 | AdultAV18 | www.adultporna-av107.com | OK |
| 88 | AirAV18 | airavingg6.work | OK |
| 89 | AV星球18 | xqxq1.cc | OK |
| 90 | AVJB18 | avjb.com | fail |
| 91 | B里B里18 | bli.nbpss.cfd | fail |
| 92 | BB影速播18 | evs.bbysb.pics | fail |
| 93 | Beeg18 | beeg.com | fail |
| 94 | Cam4直播18 | zh.cam4.com | fail |
| 95 | Chaturbate2直播18 | chaturbate.com | fail |
| 96 | Chaturbate直播18 | chaturbate.com | fail |
| 97 | CHX站18 | chinaxmovie.com | fail |
| 98 | DJHOLE18 | avgc9.store | fail |
| 99 | Eporner18 | www.eporner.com | fail |
| 100 | FCJAV18 | fcjav.com | fail（DNS 通、TLS 断） |
| 101 | getav18 | getav.me | fail |
| 102 | hanime18 | hanime101.com | 500 中转页 |
| 103 | ipornbase18 | ipornbase.com | fail（同上） |
| 104 | ixxx18 | ixxx-xnx.click | OK |
| 105 | Jable18 | 91jable.sbs | OK |
| 106 | lissavcn18 | x99dh.lat / x99dh.one | OK |
| 107 | lissavjp18 | x99dh.lat / x99dh.one | OK |
| 108 | MissAV18 | missav.ws | fail（已有 `/msv/` 适配器） |
| 109 | MissAVCN18 | x99dh.lat / x99dh.one | OK |
| 110 | Myfreecams直播18 | app.myfreecams.com | OK |
| 111 | ONE18 | api.2b37894.com 等 9 个 | OK×9 |
| 112 | onejp18 | onejapanese.com | fail |
| 113 | Pornhub18 | www.pornhub.com | fail |
| 114 | RedTube18 | www.redtube.com | fail |
| 115 | rouAV18 | x99dh.lat | OK |
| 116 | Stripchat直播18 | stripchat.com | fail |
| 117 | superporn18 | cn.superporn.ws | fail |
| 118 | SweetPorn18 | se.sweetpornos.com | fail |
| 119 | ThisAV18 | jable01.com | 500 |
| 120 | TikTok18 | porntok.io | fail |
| 121 | Twitter精选18 | pektino.com | fail |
| 122 | UU黄站18 | www.uuhz1.buzz | fail |
| 123 | Xanimu卡通18 | xanimu.one / xanimu.ws | OK |
| 124 | xhamster18 | zh.xhamster01.net | 500 |
| 125 | Xnxx18 | www.xnxx.com | fail |
| 126 | XVideos18 | www.xvideos.com | fail |
| 127 | zxctube18 | www.zxctube.com | fail |

## 二·补 中转实测复核（2026-12-03 12:19）

对 34 个「域名可达」的站逐个抓 `https://tvboxsaber.dpdns.org/<站点URL>`，判定「页面里有没有 ≥5 个详情链接」。
结果：**只有 11 个真的出列表**，其余是空壳（SPA 骨架 / 只有标题 / 空响应体）、门页（`/enter`、年龄确认、安全验证）或 520。

| 站点 | 可用域名 | 列表页特征 |
|---|---|---|
| 毒舌影视 | m.xnhrsb.com | `/dsshiyidt/301397.html` |
| 5x5x18 | www.8lk5cso.vip | `/vd/24420/` |
| 51黑料18 | jgecz1.yboouwcj.cc | `/archives/96419/` |
| 成人卡通18 | www.cartoonporno.cc | 根页只挂分类，`/videos` 才是列表，详情 `/v/124261/` |
| 七猫短剧18 | 7maoduanju.com | `/drama/822956c9-.../` |
| 套路影视18 | www.taoluyingshi.vip | `/index.php/vod/detail/id/13022.html`（详情会 301 到 2025sm.gougou.mom） |
| 樱花动漫18 | www.91yhdm.com | `/vodhtml/31677.html` |
| 直播录屏18 | www.lubosp.com | `/type01/column12/19791.html` |
| AV星球18 | xqxq1.cc | `/index.php/vod/play/id/592066.html` |
| ixxx18 | ixxx-xnx.click | `/video/chinese-cam-7/` |
| Xanimu卡通18 | xanimu.one | slug 型详情页 |

被证伪的典型：
- `448128.c5g38w.com`、`s7t8u9v0.luanlunba15.cc`、`jx2huajy55.a6.yachts`、`dongsengames.net` → 200 但**空响应体**
- `www.9g88x.com`、`rb.jnyk08.icu`、`aigo.me`、`jinguoduanju.app`、`myfreecams.com` → 只有标题/导航，**SPA 骨架**
- `mjv011.com`、`kuaigan47.top`、`lvguodj.com`、`adultporna-av107.com`、`591av.ws`、`rou66.net`、`91jable.sbs` → **门页**
- `x99dh.lat` → 导航页「共 0 个站点」
- `hd28.huadutx.com` 520、`airawingg6.work` 530、`ukqfm...buzz` 520

中转本身没问题：`?page=2` 查询串正常透传，中文搜索路径 `/search/%E4%B8%AD%E6%96%87/` 返回的是站点自己的 404 页（说明路径没被中转层吞掉）。

成品：`butterfly-ok.json`（只含这 11 站）。

## 三、接下来怎么用

配置里每个站点：

```json
{
  "key": "5x5x18",
  "name": "🦋 5x5x影院｜🔞",
  "type": 3,
  "api": "https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/py/bf.py",
  "ext": "{\"s\":\"5x5x18\",\"h\":[\"https://www.8lk5cso.vip\"]}",
  "searchable": 0, "quickSearch": 0, "filterable": 1, "category": "福利"
}
```

`bf.py` 会在 init 时抓原脚本、把 `h` 里的域名换成
`https://tvboxsaber.dpdns.org/<原域名>`，再 exec。
表里 `fail` 的站直接不放进去（放进去只是空分类），或者放进去并标注。
