# 美股研究观察站

由原 AI Stock Intelligence Agent 的 Python 分析、CPU 模型和监控名单派生。GitHub Actions 在无访客时生成研究结果，GitHub Pages 只托管 dist/。采用标准公开仓库 runner，无专用服务器、域名、推送、云数据库或计费 API。请保持本仓库公开。

## 首次发布与维护

1. 仓库管理员在 Settings → Pages → Source 选择 GitHub Actions，确保 Actions 已启用。工作流需要对快照文件的写入权限和 Pages 部署权限。分支保护策略须允许该仓库工作流更新快照。
2. 在 Actions 中选择 Update research and publish Pages → Run workflow。发布链接以成功的 deploy 作业与 Settings → Pages 为准。
3. 每小时第 7、22、37、52 分钟安排一次采集；GitHub 可能排队、延迟或跳过定时任务。公共仓库长时间无活动时 GitHub 可停用定时工作流，管理员可在 Actions 中恢复。访客量不会触发采集。网页显示快照时间和逐源最近成功时间。标准 runner 和公开 Pages 仍受平台使用条款、带宽及公平使用限制。保留额外计费预算为零，不启用大型 runner。
4. 每轮更新 SEC 申报索引和美联储新闻，BLS 两项指标每六小时最多各请求一次。遇到 429/403 按供应商退避，缓存上次成功值。日报以 UTC 日期归档，写入仓库；读取和推理相互隔离。快照增长时可按年拆分归档。
5. 本地复核可运行 python -m pip install -r requirements.txt、python setup_models.py、python scripts/update.py dist/data 和 python -m unittest discover -s tests -v。模型准备失败时保留英文标题和上次译文。中文内容基于标题，不构成阅读全文的摘要。

## 行情数据授权边界

原私人版 Yahoo 日线、受限制新闻、私人报告和派生预测数据未导出。默认点击各标的按钮后加载 TradingView 官方带署名的嵌入图表，覆盖和延迟以组件为准。本站不抓取组件的价格用于统计。行情图无法加载时可直接访问官方行情页。[组件](https://www.tradingview.com/widget-docs/widgets/charts/advanced-chart/) · [条款](https://www.tradingview.com/policies/)

如获得免费且明确允许公共镜像、缓存、衍生分析的日线数据，管理员可设置仓库变量 APPROVED_OHLC_URL 和 OHLC_LICENSE_URL。前者须是公开 HTTPS JSON，结构为每个代码对应升序记录列表，每条含 day、open、high、low、close、adjusted。两个 URL 均不得携带账号、密钥或鉴权参数。由管理员先核实所有权和授权；程序仅验证数据格式。启用后每小时最多采集一次，前端显示本地 K 线、复权 5/21/126 日变动、波动告警和五日方向历史回测。未配置时显示缺项原因，不显示私人价格或虚构命中率。该方向统计是回测，未衡量交易成本。

## 公共信息来源

* SEC 只展示 CIK、表格类型、日期、由本站生成的中文分类和官方索引链接，不复制公司文件正文。串行访问、限速及退避。[SEC API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) · [公平访问](https://www.sec.gov/about/developer-resources)
* 美联储新闻稿的标题、日期和链接，注明来源。只使用理事会公告范围内的材料，排除第三方图片及作品。[美联储使用声明](https://www.federalreserve.gov/disclaimer.htm)
* BLS CPI 和失业率，列明原始统计月份。BLS 公共领域数据可再使用并应注明出处。[BLS 使用说明](https://www.bls.gov/bls/linksite.htm)
* 此架构省去跨平台写入令牌、数据库与构建配额协调。Cloudflare Pages 免费方案的构建额度不适合每次高频更新都重新构建；若以后独立拆分静态资源与数据，再评估 Workers/D1。[Pages 限额](https://developers.cloudflare.com/pages/platform/limits/) · [GitHub Pages 限额](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)

## 弱网络访问

Pages 工件将快照、样式与交互脚本一起写入首页，首屏只需一次 HTTPS 请求。第三方图表仅在点击时加载。可在浏览器将页面另存为 HTML；离线文件显示生成时的数据和时间。大陆各运营商可达性以正式域名的独立实测为准。

## 第六阶段运行与数据说明

- GitHub 的工作流按 UTC 分钟 07、22、37、52 请求执行。验收应看 Actions API 的事件类型，schedule 为定时、push 为推送、workflow_dispatch 为手动。手动成功只能证明采集与部署链路。成功发布后匿名回读快照哈希。GitHub 托管运行不依赖 Codex、手机、个人电脑或个人 Token。
- 网络超时及暂态服务端错误最多尝试三次，429、403 及 Retry-After 使用跨任务冷却。SEC 当轮遇到访问限制即暂缓同源请求。公开 JSON 保存上次可用记录、逐源成功时间、重试时点、触发方式及运行 ID。页面显示快照时间、最近完整采集时间、快照延迟和数据观测期。
- 美联储新闻按发布时间统计滚动 24 小时。OPUS-MT 翻译标题，FinBERT 标注标题正面、负面或中性，不能据此断言个股利好、利空，也没有读取全文生成摘要。重大 8-K 提示只反映披露存在。SEC XBRL 提供适用公司的年度营收、净利润和资产，按财年截至日期及实际申报日期展示。ETF 以基金文件为准。
- 经核实允许公开再分发的日线接入后，1、5、21 个交易日的推测使用对应历史复权收益，超过 +0.5% 为上涨，低于 −0.5% 为下跌，其间为震荡。按原生成时点保留方向，待相应交易日到期后对比实际结果，迟于下一交易日开市的记录作废。这是规则情景，不生成预测概率。未配置获准数据时，继续提供 TradingView 官方入口，显示无法判断。
- WTI 使用 EIA 的现货观测，美元兑人民币及 10 年美债使用美联储 H.10/H.15，政策利率使用联邦基金目标上下限。VIX 使用 Cboe 经 FRED 发布的带出处日收盘。上述数据按六小时批量刷新，观测日期可能因节假日和发行节奏落后。FRED 指标只做带出处展示，不输入模型。CPI 与失业率按月发布，BLS 每六小时检查。国际现货黄金当前保留第三方报价入口，未镜像价格。[FRED 使用政策](https://fred.stlouisfed.org/legal/) · [Cboe VIX 来源](https://fred.stlouisfed.org/series/VIXCLS) · [EIA 数据复用](https://www.eia.gov/about/copyrights_reuse.php)

## 第七阶段第一批

标的身份通过 Nasdaq Trader 合并目录核验。页面显示目录时间、上市交易所和证券类型。每六小时最多成功刷新一次，访问受限时保留并标识缓存。目录缺失、身份冲突或超过七日未更新时，暂停对应标的新行情计算。[Nasdaq Trader 字段说明](https://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs)

OHLC 接口沿用本仓库既有的 APPROVED_OHLC_URL 和 OHLC_LICENSE_URL。必须用发布方明确授权可免费公开展示、缓存和做派生分析的数据。入口校验已完成的纽约交易日、数值类型、日期顺序、OHLC 关系和可选整数 volume。缺失成交量保存为 null，快照保留至多 252 根日线，图表仍显示最近 126 根。当前生产未配置该授权数据，控制台不会生成技术指标。TradingView 提供独立显示。

Actions 仍采用 UTC 07、22、37、52 的计划以及内置 GITHUB_TOKEN。以事件类型 schedule 与部署后的快照运行 ID 为定时验收依据。基础依赖动作已迁移至 Node 24 版本。
