# 汽车 App 信息架构工作台

[仅所有者在线访问](https://motoria-atlas.wuji3925.chatgpt.site)　·　[本地研究版](output/工作台.html)　·　[单文件去敏版](output/可转发·去敏工作台.html)　·　[全景 SVG](output/全景信息架构.svg)　·　[全景 PNG](output/全景信息架构.png)　·　[Draw.io](output/信息架构.drawio)　·　[审计](AUDIT.md)

## 访问与分享

直接双击 HTML。GitHub 代码浏览页不会运行 HTML。分享时只发送 **可转发·去敏工作台.html**，约 1 MB，接收人用浏览器打开即可离线使用。转发版保留功能树、页面和任务结构、画面索引及矩阵，省略图片、原图地址、账号状态、个案观察、操作坐标和修订稿。页面名称、版本与核查结论仍属于产品研究资料，请按授权范围分发。在线导出菜单可以下载同一份去敏基线，个人修改不自动写入转发版。

本地研究版按相对路径读取已有图片，请保留 atlas 与竞品知识库的目录关系。画面预览来自归档修订，点击放大后「查看原图」可打开 r07 私有原尺寸图。历史导入及 7 个 r01 旧变体链接各自原文件。原图含个人信息，避免在共享屏幕时打开。在线版依赖所有者登录，723 份去重预览服务于 1,036 个图号，原图按钮前往固定提交的私有 GitHub 脱敏归档，需要对应仓库权限。历史原图与 r07 原尺寸文件均未部署。

## 从一个问题开始

- 搜索「试驾报告」，选择功能。右侧核对目标和证据。E1553 的数据为空，说明能打开报告与能核对驾驶数据是两个问题。点截图看画面、同页线索和操作前后。
- 在「页面架构」选账号、入口和分组。第一层连线表达目录归属。点进具体页面后查看带动作的相邻跳转，右侧列出页内操作和其他入边。点击铅笔修改，新增关系默认待核。被旅程使用的边不能直接断开。
- 在「任务流程」选择“预约记录到试驾报告正文”。右侧可逐帧定位。末尾三个待验证任务只陈列独立画面，无实录连线。「截图地图」按角色、业务域与入口筛选。覆盖矩阵按绑定样本核查目标着色。
- 左栏展开目录，中央可平移、缩放、拖拽改位置、切换布局、全屏和小地图定位。点模块收起其他功能，重复点击恢复。节点详情里可改名、调整模块和关联图号。拆分会预填新项，确认后保留原项，另行分配证据。合并前先保存快照，合并会改变工作副本的统计分母。
- 浏览器自动保留本机修订。正式版本请点「保存」下载 JSON，导入时可恢复内容、布局和修订记录。没有跨浏览器自动同步。更换应用或版本时用左上选择器载入同结构数据。Draw.io 支持外部编辑，未实现反向导入。

## 重建与核查

在 atlas 目录执行，测试环境为 macOS、Python 3.9、Node 22、Chromium。Python 建议使用虚拟环境，Node 依赖由锁文件固定。构建只写 atlas 下的输出及缓存。dist 含受限资料，不能直接公开。

```sh
python3 -m pip install -r requirements.txt
npm ci
python3 inventory.py
python3 originals.py
python3 compile.py
npm run build
python3 audit.py
python3 -B -m unittest discover -s tests -v
npx playwright install chromium
npm test
node tests/poster.mjs
```

[数据模型](atlas.schema.json) · [正式数据](data/atlas.json) · [原始证据索引](output/原始证据索引.csv) · [功能 CSV](output/功能清单.csv) · [补测 CSV](output/补测任务.csv) · [技能入口](skills/automotive-ia/SKILL.md)

应用、端、版本和采集批次由 app 区分。domains → modules → functions 以父 ID 组织。industry 区分行业候选与补充入口。evidence 是当前样本的引用，related 是其他条件下的检索线索。screens 按职责归并，states 按画面出现保留，entries 分为视觉所见与实录入口。edges 指向前后状态与操作证据，journeys.path 引用有序边。gaps.target 可以是功能、入口或任务。见 [维护方法](MAINTENANCE.md)。
