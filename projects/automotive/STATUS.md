# 汽车 App 研究

**2026-12-27 · 鸿蒙智行与五款汽车 App**　[研究与七份报告](comparisons/20261227_hima-por-mi-nio-xp-li_purchase-ownership/README.md) · [六款知识库](竞品知识库/README.md) · [19 项建议](comparisons/20261227_hima-por-mi-nio-xp-li_purchase-ownership/建议与验证.csv) · [下载全部原图与离线知识库](atlas/20261227-six-apps/README.md)

**建议先核对试算车型，再处理手选门店被替换和价格解释。** 20 组具体车型入口中，7 组首次试算出现另一款车，分别复查仍能再现。享界 V8 和问界新 M7 互换时，原先手选的店先保留，随后被替换。新 M7 参数页与 2026 款试算页还需对齐版本编号，才能判断八组近似配置的差额。实测仅说明这批入口和样本的表现，未测用户发生率、成交价和转化效果。

本轮 213/768 项共同任务直接核验，按身份验收的完整旅程 0/54。历史批次分开统计。

本批含经用户明确授权在此公开仓库发布的实机原图和记录，可能涉及账号、车辆、位置及会话。再次传播前请核对权限。

## 2026-12-24 · 按任务选择模型与用量对照

- **入口与条件。** [通用 Skill 提交](https://github.com/wuji3925/android-app-competitive-analysis/commit/9595e3e3f4a1120dcf23b359315b8b135844b9a0) · [分工与降级说明](../../references/model-routing.md)。单一执行者维护设备和文件，`dispatch` 仅读清单与台账，`usage` 统计已记录实耗。macOS 下 Python 3.9.6、3.12.16 各通过 98 项测试。纯标准库运行通过 96 项，两项可选用例跳过。49 个文件的独立包复测通过。在同机的独立临时目录另行核验 4 个合成包、15 个调度情形和 2 个模拟账本。
- **[交互演练](https://github.com/wuji3925/android-app-competitive-analysis/commit/c7f24c7c8b6b948f3403ad6a0b9e731fff65459b)。** 在 Skill 根目录运行 `python3 -B scripts/study.py demo 新目录`，打开新目录中的 `routing/index.html`。10 项任务、9 种情形、7 档输入共 630 个结果均与调度器核对。在桌面和窄屏检查限流时仅出草稿、预留额度和缺证停止，验证模拟知识库及领导简报的跳转。
- **历史查询。** HIMA-20261219/r05 回放按 190 个页面 ID、184 个业务索引 ID、15 条旅程查询，另加 13 个合成待办检查点。业务索引含历史及扩展项，不能替代 128 个行业候选。402 次命令的文本返回量按两种分词器比旧版减少 39.92% 至 42.22%，若先去掉空白，另省 11.38% 至 12.17%。路线、计数、受阻项和有效检索字段通过对照。核验分母和业务结论未变。
- **小模型实测。** 离线 Qwen3.5 4B 仅处理合成材料。7 个页面的字段提取完整与精简两组均通过 7/7，接口记录的输入加输出从 3,507 降到 1,982，单去空白为 2,004。6 组图文预检关闭推理并约束结构后，5 组文字与安全题全对，1 组图文均对。保留可核对的提取草稿，未通过独立视觉与安全判断验收。
- **未覆盖。** 未接手机，未取得新业务证据，未改历史资料包和报告。未用真实厂商组合比较全程质量、费用或真机召回率。宿主须自行执行选模和限额。

## 2026-12-24 · 工具验证与历史样本回放

- **运行入口与环境。** [两阶段 Skill](../../SKILL.md) 的 `scripts/study.py`，macOS，Python 3.9.6 与 3.12.16，各通过 75 项测试。纯标准库模式通过 73 项，两项可选图像处理用例跳过。用浏览器检查页面与业务切换、查图、窄屏和简报打印。ADB 可用，本轮无已接入设备。
- **输入完整性。** 本地 `audit-archive` 只读校验 2 份导入、3 份现场、2 份分层图库清单，1,948 条登记对应 992 种文件内容。跨修订可重复引用。下述 r05 回放另按快照和原图摘要校验。两种统计不能相加。
- **A 的回放。** [HIMA-20261219/r05](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/README.md) 使用 r03 和 r04 共 1,078 帧，真机 1,072 帧与模拟器 6 帧分开。还原 190 个页面、1,074 条转移记录和 15 条登记旅程。11 条可计步，4 条动作不清，步数留空。等待不计操作。53 项处置中直接查看 9 项，5 项仅见规则，39 项待补。75 项沿用旧来源，历史累计直接查看仍为 84/128。没有从旧图补造控件或新增核验。
- **跨环境复算。** 从 [归档工具提交](https://github.com/wuji3925/android-app-competitive-analysis/commit/029b4d920d76b80fe9a5ec3d32a71e761c9fd321) 导出 44 个 Skill 文件，独立解压后重跑测试、合成演练和旧库查询。15 条历史旅程的浏览器与命令行结果一致。另验证系统遮挡重截、人工核图关联及演练和正式材料分库。跨厂商模型和第二台机器仍待验证。
- **B 的演练。** 两个虚构品牌以试驾报告找回为例，验证领导简报、证据明细、矩阵、主 App 建议及补测清单。演练没有产生真实品牌判断。本轮未采集新图、发布研究原件、生成正式 PPTX 或实测不同厂商模型的完成率。

## 鸿蒙智行 · 2026-12-20

[复核报告](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/README.md) · [逐项查图](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/查图.md) · [39 项缺口](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/gaps.csv) · [简报](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/复核简报.pdf)

53 项已逐项复核。新增 9 项直接查看，累计 **84/128**。另有 5 项查到规则，39 项待补。两轮独立复查已完成，在线工作台 v14 保留历史样本。

Android 12 · PAL-AL00 · 3.0.4.260 · 绑定一辆、获授权两辆。以 r02 缺口为输入，按五栏走查。现场最后一帧为 E1078，随后 ADB 断开。三辆车均离线，未付款、未下单或执行车控。两轮复查基于同一 1,078 帧清单，结果仅为阶段快照。此前的本机留存说明已由 r03 和 r04 公开归档更新。

## 2026-12-19 · 真机绑车复查与模拟器启动复测

[报告](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r02/README.md) · [逐项结果](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r02/review.csv) · [证据路径](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r01/routes.csv) · [复访及模拟器](竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r02/routes.csv)

PAL-AL00，3.0.4.260，入口覆盖五栏，输入为 HIMA-20261215/r06 的 62 项。本日核对 62 项，新增 9 项达到查看目标，累计 75/128。其余 53 项逐项列出原因和条件。真机 592 帧和模拟器 6 帧已补录。在线工作台 v14 仍为历史样本。 三车离线，没有发起支付、预约、下单或车控。r02 核到智界车主故事专题和俱乐部活动，模拟器启动后退出。

## 2026-12-17 · 鸿蒙智行 v14 五栏逐页复核

[业务主线](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1) · [逐页复核](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r06&board=1&scope=review) · [全部层级](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1&scope=all) · [功能架构总图](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=features&batch=r06) · [逐层查看入口](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&slot=0&channel=recommend)

[归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v14/README.md)。Android 3.0.4.260，按 r07 的 1,036 帧复核三批 106、123、35 页。59 页见下段，11 页见列表末尾，重叠 1 页，176 页下段未见，19 页空态或受限。三批入口和原始证据不变。Chromium 1440×900 打开全部详情，另在 1280×720 和 390×844 验证切换、搜索、刷新、导出和研究工作台。无 Android 实机连接，未知滚动范围和操作结果保留，其他平台未核。

## 2026-12-17 · 鸿蒙智行 v13 业务主线与广场复核

[业务主线](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1) · [广场活动](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r06&board=1&topic=square-events) · [全部层级](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1&scope=all) · [功能架构总图](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=features&batch=r06) · [逐层查看入口](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&slot=0&channel=recommend)

[归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v13/README.md)。Android 3.0.4.260。r07 共 1,036 帧本地检索，回看关键画面。补广场活动卡片、话题、图集、个人活动分栏、商品与积分细节。未改三批 106、123、35 页和原入口证据。Chromium 1440×900、1280×720、390×844 验证切换、深链、图形边界和原工作台。手机为模拟视口。线下活动位置、实际报名、到账和其他平台未核。

## 2026-12-17 · 鸿蒙智行 v12 页面与功能架构总图

[页面架构总图](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1) · [功能架构总图](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=features&batch=r06) · [逐层查看入口](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&slot=0&channel=recommend)

[归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v12/README.md)。Android 3.0.4.260。发现移除独立 V9，保留车型筛选和攻略专题。页面按实际入口展开，三批 106、123、35 页，逐一核对原有关系。功能目录为已绑车 10 域、31 模块、174 项检查。Chromium 三种尺寸验证整图、缩放、折叠、深链与原工作台。未新增真机证据。

## 2026-12-16 · 鸿蒙智行 v11 发现频道与页面阅读顺序

[只读汇报](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [页面框架](atlas/页面框架.md) · [归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v11/README.md)。Android 3.0.4.260。根据 r07 截图按行核对五个首页和下级入口。未绑车 106 页、已绑车 123 页、独立补采 35 页。保留 354 项原始目录及 634 项来源操作。三种视口检查频道切换、搜索定位、页面详情、原位展开和导出。V9 仅用户确认位置。未复测设备，未外推其他平台。

## 2026-12-16 · 鸿蒙智行 v10 页面框架

[只读汇报](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [页面判定与分级](atlas/页面框架.md) · [归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v10/README.md)。Android 3.0.4.260 的图库共 1,036 张，按原画面分组查看代表图和关键前后帧。未绑车 106 页、已绑车 123 页、独立补采 35 页。校验三种视口、三批目录与 SVG，保留原入口图、截图和研究站。未增加设备或其他平台实录。

## 2026-12-16 · 截图保存规则

Skill 063228c 增加本人账号原图保留、通知矩形与分层路径。合成样本验证进入、分支、返回、摘要和新资料包检查。本地 21 项通过，云端 20 项通过，通知像素测试依赖 Pillow，云端跳过。未操作真机或改动历史图。

## 2026-12-16 · 仓库结构核查

以 main 20190c0 的 Git 树为输入，6,563 个文件中 6,431 个属于两款 App 的资料目录。鸿蒙智行 6,396 个，理想汽车 35 个。工作台五版共 3,401 个文件，含离线副本。新增[自动索引](竞品知识库/README.md)和 Skill 文件锁。未移动旧包，未新增走查。公开历史截图仍可访问。

## 2026-12-15 · 鸿蒙智行 v9 · 总图覆盖全量目录

[页面架构](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v9/README.md)。对照 Android 3.0.4.260 的冻结目录，未绑车 168 项、已绑车 142 项、独立补采 44 项。只对有证据的 162、6、0 条操作画箭头。Chromium 在 1440×900、1280×720、390×844 逐项核对入口、连线、手机跨栏定位、整图与 SVG 下载。与 v8 相比只更新 report.html 和新增三个 SVG，研究站、媒体和汇报数据不变。未补采真机或其他端。

## 2026-12-15 · 鸿蒙智行 v8 · 汇报首页展示页面层级树

[页面架构](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v8/README.md)。在 v7 上只替换 report.html，汇报数据、研究站和截图不变。未绑车默认展示四级代表路径，点栏目或页面展开同级和下级。已绑车区分首页内可见项与已证实跳转。Chromium 通过 1440×900、1280×720、390×844 的节点重叠、角色、双入口合流、分支刷新和证据校验。未增加真机采样。

## 2026-12-15 · 鸿蒙智行 v7 · GitHub Pages 双入口

[研究工作台](https://wuji3925.github.io/android-app-competitive-analysis/) · [只读汇报版](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [版本归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v7/README.md)。基于 e3550ba 和 4371d49，保留根路径、工作台数据与 673 个预览文件。独立汇报沿用验收单文件。macOS、Node 22、Chromium 已核对项目子路径下的新窗口、角色切换、证据深链、手机布局、工作台全图和离线包。原有采样边界不变。

## 2026-12-15 · 鸿蒙智行只读汇报版 · 未发布

[汇报预览](atlas/output/汇报版.html) · [证据口径](atlas/汇报版验收.md)。基于 2ed73da 与 Pages e3550ba，原有研究工作台增加本地入口。单文件读取固定基线，不含截图，不读写编辑记录。macOS、Node 22、离线 Chromium 在 1440×900、1280×720、390×844 验收。核对 354 项目录、634 条原始操作、三个批次的 CSV 分母和两条案例链。原工作台回归通过。未做真人限时理解测试、手机真机验收或新一轮实机补证。

## 2026-12-15 · 鸿蒙智行工作台 v6 · 页面导图平铺

[五栏全图](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&map=all) · [品牌归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v6/README.md) · [验收](atlas/页面架构验收.md)。基于 46ed10e 的 Android 3.0.4.260 数据。点栏目展开所有层级，点节点保留缩放，双击定位。macOS、Node 22、Chromium 核对三批 15 栏的节点与布局、五档宽度、截图浏览、离线包及 634 条操作。673 张预览与 v5 校验值一致。未补采，其他平台仍未核。

## 2026-12-15 · 鸿蒙智行工作台 v5 迁移至 GitHub Pages

[在线工作台](https://wuji3925.github.io/android-app-competitive-analysis/) · [品牌归档](竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v5/README.md) · [验收](atlas/页面架构验收.md)。按所有者确认将原仓库设为公开。原站 v4 保留，公开工作台以 GitHub Pages 为主入口。仓库存档中含 r07 原尺寸画面，Pages 使用 673 张预览。可转发离线包无媒体。

在 cb5de0c 及 v4 工作副本上修正项目子路径、节点缩放、入口摘要与翻页。macOS、Node 22、Chromium、Python 测试通过。核对 634 条操作、7 个 Python 用例、3 批导图和 5 种屏宽。677 个静态文件均有校验值。App 版本与采集结论不变，仍缺 r04 四个首页和海报关闭返回。

## 2026-12-15 · 原工作台 v4 恢复节点截图

[线上工作台](https://motoria-atlas.wuji3925.chatgpt.site/) · [验收](atlas/页面架构验收.md)。按所有者本次确认在原站恢复个人截图，访问范围仍为公开。Sites 源提交 64a820f。r07 共 1036 张，33 张通知区域已遮挡。线上仅取 350 个有图节点、相关操作和五栏之外的画面，共 678 条记录、673 个 WebP 文件，含 11 条已遮挡通知的记录。原图与个案备注未上传。本地 Playwright、Node 22 和 Python 回归通过，未采集新页面。Sites 回读 v4 部署成功，当前网络访问被 Cloudflare 拦截（HTTP 403），未完成公网交互验收。

## 2026-12-15 · 原工作台 v3 上线

[线上工作台](https://motoria-atlas.wuji3925.chatgpt.site/) · [复核记录](atlas/页面架构验收.md)。在原站 v2 基础上发布去敏版，Sites 源提交 501cf36，部署成功，权限仍为公开。未上传研究截图。Android 3.0.4.260 沿用 r03、r04、r06，新增同批次重点路径、动作说明、单帧对照及分享。Node 22、Chromium、Python 本地回归及 634 条事件核对通过。线上匿名复核通过，覆盖五栏、编辑与跨配置导入、下载和手机下钻。本轮没有连接真机，未增加实测跳转。

## 2026-12-15 · 页面架构思维导图

[本地工作台](atlas/output/工作台.html) · [验收](atlas/页面架构验收.md)。沿用 cb5de0c 和本地三批导航修订，桌面默认思维导图。Node 22 与 Chromium 断网回归，三批完整 SVG、分组、折叠、拖动、选中路径和分栏切换通过。7 项 Python 回归及 634 条原始事件复核通过。仅本地迭代，未新增实测、上传截图、部署或改权限。

## 2026-12-15 · 本地五栏页面架构验收

[对照与测试记录](atlas/页面架构验收.md) · cb5de0c 基线，macOS、Node 22、Python 3.9、Chromium。r03、r04、r06 各自建树，r07 只作研究版原图。634 条原始路由核对完成。未绑车 T24 与 T62 分入口、同目的页，绑车报告与海报按 T1545 至 T1559 复查。两版导入导出、移动、搜索、四档宽度通过。里程和时长缺失，分享返回未录。线上 v2 公开，按确认未变更权限，未部署、未上传研究图。

## 2026-12-15 · 按实际 Tab 浏览工作台

[入口与分发](atlas/README.md) · macOS、Python 3.9、Node 22、Chromium。沿用 013b782 业务数据与 217f273 私有图库，按 Android 3.0.4.260 两组样本组织 5 个底部位置，233 组入树，150 个入口有前后记录，88 个直达关系待核。1,036 张 r07 图片全量校验，33 张仅遮挡意外通知。三版离线交互、导航与数据回归通过，转发版无截图和原图链接。未新增真机测试，车辆在线与动态页面未覆盖。

## 2026-12-15 · 信息架构工作台

[工作台及审计](atlas/AUDIT.md) · macOS、Python 3.9、Node 22、Chromium。输入 76678fe 历史及 r01–06，217f273 仅补原尺寸映射。10 域、31 模块、174 功能节点、251 个页面及浮层、634 个操作事件。128 项核查有 66 项达标，仍缺在线车和有效业务记录。三版浏览器回归、增量与数据检查通过，私有站点匿名访问返回 401。
