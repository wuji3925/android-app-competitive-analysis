# 汽车 App 信息架构工作台

[业务主线一页图](output/业务主线一页图.svg) · [页面架构一页图](output/页面架构一页图.svg) · [功能架构一页图](output/功能架构一页图.svg)

[业务主线](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1) · [逐页复核](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r06&board=1&scope=review) · [全部层级](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1&scope=all) · [功能架构总图](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=features&batch=r06) · [逐层查看入口](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&slot=0&channel=recommend)

## 只读汇报版

[只读汇报版](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [离线单文件](output/汇报版.html) · [首屏对照](output/汇报版首屏对照.png) · [证据口径与验收](汇报版验收.md) · [优先补证](output/优先补证清单.csv)

[未绑车整图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r03.svg) · [已绑车整图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r06.svg) · [独立补采整图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r04.svg)

[页面框架与复核依据](页面框架.md) · [页面主表](output/页面主表.csv)。「逐页复核」可按任务优先级、下段、空态与来源筛选三批共 264 条记录。默认展示五栏业务主线，切换「全部层级」可在一页查看所有页面关系。点分支的圆形加减号展开或折叠。点击「入口详图」核对三频道与页面内部区块。功能架构展示已绑车批次的完整检查目录。共用页在各入口下直接展示。三个批次分别有 106、123、35 个页面。折线标示结构，浅灰框展示可见内容。跨页关系按已录操作归入来源页。页面详情列出不同入口、浮层及实际返回。点「查看原入口图」回到 v9 入口目录。点[服务页面层级](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&slot=3)或[已绑车报告路径](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r06&slot=4)展开分支。线上及本地研究工作台右上角均可打开。汇报只读展示五栏和两个案例，无实机截图，不读取工作副本。运行 `npm run report` 生成，`npm run test:report` 核查。

## GitHub Pages · v14 · 2026-12-17

[整栏平铺示例 · 爱车](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&entry=r06-80) · [五栏全图](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&map=all) · [打开五栏思维导图](https://wuji3925.github.io/android-app-competitive-analysis/) · [购车 T24](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r03&entry=r03-66) · [服务 T62](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r03&entry=r03-145) · [分享海报](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&entry=r06-205) · [去敏离线包](https://wuji3925.github.io/android-app-competitive-analysis/atlas-safe.zip)

点目录、思维导图或分栏里的页面节点，电脑右侧或手机底部立即显示目标截图。点图放大，用左右箭头切换关联画面，Esc 关闭。缺少该批次截图的首页标待补。线上链接含实机个人信息。

从「重点路径」定位当前批次的入口。点「导出」复制线上路径链接或下载离线包。链接只定位线上基线，分享工作副本请用「保存」导出 JSON。离线包内打开「可转发·去敏工作台.html」即可浏览。

[工作台 · 底部导航总览](output/工作台.html)　·　[验收与逐边记录](页面架构验收.md)　·　[去敏工作台](output/可转发·去敏工作台.html)　·　[分享包](output/鸿蒙智行·去敏分享包.zip)　·　[待补证](output/导航待补证.csv)

## 本地迭代 · Android 3.0.4.260

从「页面架构」点任意 Tab，一次显示该栏全部层级。点「全部平铺」可以看同批次的五栏全图。滚轮或双指缩放，拖动空白处移动视野。点节点选中，双击节点放大至至少 100%。点「适应画布」重新看全图。全屏时右上角可放大当前截图。窄屏默认分栏，点「思维导图」切换。导出 SVG 会展开当前批次所有分支。拖动仅调整位置，移动目录归属使用「编辑 / 移动入口」。

[总览](output/思维导图预览.png) · [平铺预览](output/栏目平铺预览.png) · [绑车导图](output/页面导图-r06.svg) · [未绑车导图](output/页面导图-r03.svg) · [补采导图](output/页面导图-r04.svg)

选择角色与采样批次。五个底部位置始终按发现、精选、爱车或购车、服务、我的排序。未绑车 r03 搜索「预约试驾」可比较 T24、T62。已绑车 r06 从「我的 → 我的预约 → 试驾报告列表 → 试驾报告正文 → 分享海报」逐步核对。r04 为独立补采，缺首页时显示待补。其他端尚未采样。

「新增入口」和详情中的「编辑 / 移动入口」修改本地工作副本。使用「保存」导出去敏导航 JSON，「导入」恢复。个人笔记与次级工具修订留在本地。功能架构、任务流程、截图地图与覆盖矩阵仍可在上方切换。研究版相对路径读取 r07，请保留 atlas 和竞品知识库的目录关系。个人截图不随分享包分发。

[鸿蒙智行 App 归档](../竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v14/README.md)保存当前发布文件。线上 v14 公开展示含个人信息的截图。对外分享结构时使用[无图去敏版](https://wuji3925.github.io/android-app-competitive-analysis/share.html)或离线包。旧版[合并样本导航图](navigation/README.md)和[既有业务审计](AUDIT.md)仅作历史参照。

## 重建与核查

在 atlas 目录执行，测试环境为 macOS、Python 3.9、Node 22、Chromium。Python 建议使用虚拟环境，Node 依赖由锁文件固定。构建只写 atlas 下的输出及缓存。本版不生成托管目录。旧 dist 若存在，含受限资料，不用于分享。

```sh
python3 -m pip install -r requirements.txt
npm ci
python3 inventory.py
python3 previews.py
python3 compile.py

# 仅改大纲时，在副本中运行 python3 navigation/generate.py
npm run build
python3 audit.py
python3 -B -m unittest discover -s tests -v
npx playwright install chromium
npm test
python3 tests/navigation.py
node navigation/test.mjs
node tests/poster.mjs
```

[数据模型](atlas.schema.json) · [正式数据](data/atlas.json) · [原始证据索引](output/原始证据索引.csv) · [功能 CSV](output/功能清单.csv) · [补测 CSV](output/补测任务.csv) · [技能入口](skills/automotive-ia/SKILL.md)

应用、端、版本和采集批次由 app 区分。domains → modules → functions 以父 ID 组织。industry 区分行业候选与补充入口。evidence 是当前样本的引用，related 是其他条件下的检索线索。screens 按职责归并，states 按画面出现保留，entries 分为视觉所见与实录入口。edges 指向前后状态与操作证据，journeys.path 引用有序边。gaps.target 可以是功能、入口或任务。见 [维护方法](MAINTENANCE.md)。
