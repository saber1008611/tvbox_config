# tvbox_config

自用 TVBox 线路配置生成工具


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


**自动生成线路（每日刷新，含 R18）**


- GitHub: [https://raw.githubusercontent.com/saber1008611/tvbox_config/main/dist/tvbox.json](https://raw.githubusercontent.com/saber1008611/tvbox_config/main/dist/tvbox.json)
- 代理: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/tvbox.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/tvbox.json)
- my.json（含 R18）: [https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/my.json](https://fastly.jsdelivr.net/gh/saber1008611/tvbox_config@main/dist/my.json)

