# 增量与维护

逐页索引使用 src/report/r03-review.txt、r06-review.txt、r04-review.txt。@ 后依次为业务栏序号、优先级和任务，5 表示五栏之外。页面用数字锚帧定位。+ 为下段，~ 为切换或浮层，= 为列表末尾，- 为空态，! 为受限，> 指向同批入口编号。review.js 在构建时校验画面与跳转。更新后运行 node tests/page-review.mjs，末尾可传线上汇报网址。

运行 npm run report、npm run test:report 和 node tests/overview.mjs。最后一项在 1440、1280 和 390 三种宽度验证总图平移、缩放和折叠，并导出业务、页面、功能三张桌面总图。src/report/overview-map.js 按来源逐次展开，overview.jsx 负责视口和交互。功能汇报只传递名称、目录关系、原状态、检查类型和同批证据编号。

src/report/business.js 只用当前批次的屏幕行和入口编号组织业务主线，business-detail.jsx 按任务展示同批证据。用户补充的线索另记 lead，不能写成录到的入口。

在 src/report/screen-order.js 按样本、页面和频道记录屏幕行。行内从左向右，先首屏再按滚动顺序。纯文字仅表示可见，带编号的操作须能匹配本页状态或有来源的目标页。增加频道时同步检查局部图、全部平铺、页面主表和深链。

## GitHub Pages 与版本目录

[Pages](https://wuji3925.github.io/android-app-competitive-analysis/) 从同仓库 gh-pages 分支根目录发布。v14 使用主分支的 [鸿蒙智行版本归档](../竞品知识库/鸿蒙智行/versions/3.0.4.260/atlas/v14/) 下的 site 子树。升级时另建修订目录，将 `node site.mjs` 生成的静态目录存为 site，确认含 .nojekyll 与独立 report.html 与原入口图 map-*.svg、页面图 pages-*.svg 和页面主表 pages.csv，生成 SHA256SUMS。对照发布分支和存档的 Git 树 ID。原始采集、r07、旧工作台目录独立保留。

使用项目路径作为基址。回归需从含项目名的子目录打开，运行 `node tests/readability.mjs` 和 `node tests/hosted.mjs https://wuji3925.github.io/android-app-competitive-analysis/`。工作副本仅保存在浏览器，切换域名需用 JSON 转移。

## 资料接入

本批以 76678fe 的 r01–06 和历史导入为业务基线。217f273 的 r07 是同图号更高分辨率的受限文件。inventory.py 仅处理前者，originals.py 另验后者。不要给 r07 重复记功能，不能把原尺寸图送入分享目录。正式数据由 compile.py 重建，变更前另存基线与人工 JSON。

单独接入其他 App 时，以 atlas.schema.json 建立独立文件。App ID、端、版本独立，单文件内所有实体 ID 全局唯一。保留 E 图号与状态的对应，新增功能用 F- 前缀且同版不改 ID。framework.py 里的顺序仅适配本批次的行业表。其他 App 需要将自身清单转换为相同契约，重新配置业务域、标题、身份条件、图号和受控原图来源。工作台支持导入结构数据，图片只从打包时已核对的资源映射读取。未测试第二个真实品牌。新数据不应直接套用本例的部署白名单。

## 入口与截图预览

在 atlas 运行 `python3 navigation/generate.py` 同步大纲、交互图与 data/navigation.json。父级以出现位置 ID 连接，0 是有效父级。同一页面可在几个入口出现。每次补图后核对触发动作与终点，不以页面同名推定直达。

`python3 previews.py` 校验 r07 并写入被忽略的 .private/r07-540。构建仅认本批清单，清单或摘要缺失时停止。缓存与历史 dist 含个人信息，不加入分享包。当前 build.mjs 不写托管目录。分享包用 `python3 tests/navigation.py` 核对后按文件白名单生成。独立导航 HTML 含操作与控件记录，不随去敏包发出。

## 页面架构的工作副本

src/evidence.js 用旧大纲作为入口候选，按批次过滤别名、页面、动作和状态。r04 排除复用的 r03 画面。src/routes.js 计算入口、祖先、去重统计、允许导出的结构及 SVG。稳定页面 ID 沿用既有屏幕 ID 并显式映射角色变体；浮层与页内切换继承宿主。入口 ID 含批次和冻结大纲的位置号，同一候选的不同触发词另区分。新批次或重排大纲需迁移 ID，不能对现批位置号直接改序。原始事件以各批 routes.csv 为准，脚本不写证据。详见[验收与路径](页面架构验收.md)。

## 补录一批截图

先在临时副本执行。scan 的目录以专题为相对路径根，可只提供增量子集。它比较摘要和路径，识别相同内容、变化和新增，不会把未提供的文件判为下线。

```sh
python3 reconcile.py scan /path/to/input data/atlas.json queue.json
python3 supplement.py data/atlas.json reviewed.json upcoming.json
python3 reconcile.py data/atlas.json saved.json upcoming.json merged.json
python3 audit.py merged.json
```

逐条看图并对照动作，形成 reviewed.json 数组。每条含 id、path、revision、role、screen、domain、tab、group、state、controls、review、confidence。path 从汽车专题目录起算。新页面增加 page、kind、goal，已有页面填稳定 screen ID。可另填 vehicle、business，related 列现有功能 ID。新增功能在 feature 给出 id、name、parent、goal，首次只进入待核队列。完整示例见 tests/test_revision.py 的 Supplement。吞吐按新增图处理，补录不隐式生成导航边，实录须由采集日志给出。新增控件差异表示可见入口线索，不证明可达。新图片首次入库前核定授权和脱敏情况。

saved.json 使用工作台保存的快照。合并输出包含 data、layout、log、reconciliation。检查 added、changed、missing、duplicates、manual 与 conflicts。冲突处优先保留人工值，旧版缺失保留并标记。跨平台和跨版本拒绝自动合并。处理冲突并通过校验后再导入。新增数据如需挂图，使用受控目录和更新后的映射重建本地版，不能只改浏览器缓存。

## 恢复和版本

图片缓存按 SHA 存储，重跑盘点会核对来源并复用已有缩略图。review 下三批视觉记录独立存放。身份、画面状态、待查控件和证据关联保留到下一轮。中断后从缺少的图号补录，compile.py 遇到无标注图号会停止。原图另有归档，独立恢复不依赖浏览器。自动构建不会读取个人保存的快照，先用三方合并接回。分发前对新批次再次复核分享版字段和文本，功能名也可能含个人信息。

## 节点截图与去敏版

公开站点是否带截图按所有者当次授权处理。2026-12-15 本次授权允许在原站展示节点对应的个人画面，只遮挡意外通知。迁移至 GitHub Pages 后，原项目仓库及 r07 档案按所有者要求公开。页面截图来自 r07 已复核版本的 540 像素宽 WebP 预览。截图地图只列出线上已关联的画面。

执行 README 的重建与测试命令后，按以下顺序准备静态目录。脚本在 .private 下创建独立目录，输出其相对路径。只使用生成目录中的 index.html、share.html、atlas-safe.zip 与 p/。不要把整个 .private、output 或研究版资料库放进站点。

```sh
python3 -B tests/navigation.py
node site.mjs
```

线上版使用去敏数据中的 R 编号，按入口的 stateId 查找目标帧。src/frames.js 同时供界面与站点构建使用。由 site.mjs 对照本地 E 编号核对状态、采样批次、文件摘要与通知标志。新增批次时，先检查每个新节点是否有对应目标帧，再更新测试中的批次基数。人工修改路径没有实录时，保留待核提示。share.html 与可转发的离线包使用独立的无媒体版本。用 `node tests/hosted.mjs http://127.0.0.1:48517/` 对运行中的静态预览做回归，发布后换成原站地址再运行。
