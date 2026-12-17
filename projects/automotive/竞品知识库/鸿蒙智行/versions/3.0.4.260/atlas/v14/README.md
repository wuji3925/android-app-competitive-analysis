# 鸿蒙智行 App 信息架构工作台 v14

[业务主线](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1) · [逐页复核](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r06&board=1&scope=review) · [全部层级](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&board=1&scope=all) · [功能架构总图](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=features&batch=r06) · [逐层查看入口](https://wuji3925.github.io/android-app-competitive-analysis/report.html#view=home&batch=r03&slot=0&channel=recommend)

[研究工作台](https://wuji3925.github.io/android-app-competitive-analysis/) · [复核与补采计划](../../../../../../atlas/页面框架.md) · [业务主线一页图](../../../../../../atlas/output/业务主线一页图.svg) · [改前改后](../../../../../../atlas/output/汇报版首屏对照.png)

[页面主表](https://wuji3925.github.io/android-app-competitive-analysis/pages.csv) · [未绑车页面图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r03.svg) · [已绑车页面图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r06.svg) · [补采页面图](https://wuji3925.github.io/android-app-competitive-analysis/pages-r04.svg)

HIMA-20261215。汇报无原图，研究工作台沿用原站授权范围。[v13 快照](../v13/README.md) · [文件校验](SHA256SUMS)。

## 五栏逐页复核 · 2026-12-17

Android 3.0.4.260。依照 r07 的 1,036 帧，按页整理首屏、下段、切换、弹层和限制。页数在批次内去重，共 264 条批次页面记录。独立补采单列，未向其他角色补路径。三批共 134 条核心任务、91 条配套服务、39 条参考信息。

|样本|页面|有下段|其中也见末尾|见列表末尾|未见独立下段且未见末尾|空态或受限|
|---|---:|---:|---:|---:|---:|---:|
|未绑车|106|19|0|6|73|8|
|已绑车|123|28|1|4|83|9|
|独立补采|35|12|0|1|20|2|
|合计|264|59|1|11|176|19|

已绑车「我的预约」E1566 同时有下段与无更多内容提示。末尾只指对应列表。未见下段可能只有一屏。无设备连接，未重新实机滑动或提交。按原始入口台账核对 354 条入口和 634 条操作。页面任务归类允许查找缺入口的页面，不能用来确认父级。页面级来源与入口级统计分别计算，已绑车页面中首页 5、可追溯子页 2、仅中段 3、来源待核 113。

### 读图顺序

1. 业务主线保留五栏位置，优先展开影响交易、用车安全、服务履约或高频使用的任务。配套服务承接管理、咨询与问题处理，参考信息保留文章、说明和规则。分级基于影响范围与后果的产品判断，未采集实际访问频率。
2. 全部层级按录到的入口展开同页多路径。逐页复核按任务列出每批所有页面，同组可折叠。页内按界面从上到下、从左到右阅读。切换、状态和浮层单列，文字可见不足以证明能点击。
3. 优先检查会改变产品判断的差异。发现区分频道、活动与回查记录。精选要看适配、购买和安装。爱车按具体车辆核对环境、充电、授权与记录，购车关注决策与试驾。服务区分查站、预约和实际履约。我的分开列订单、车辆授权、活动与账号安全。

### 按栏补采

|位置|优先核对|账号条件及对结论的影响|
|---|---|---|
|发现|动态、广场下段及热门活动更多，核线下活动位置|各角色录频道切换、活动类型、详情与返回，判断报名入口和记录的关系|
|精选|分类下段、商品适配、安装、规格选择|分别以未绑车和有适配车辆账号核选车前置条件，止于确认前|
|爱车／购车|同车型不同权限的智慧场景、记录和智选购车入口|比较自有车、授权车和未绑车，排除车型与授权同时变化造成的混淆|
|服务|首页到预约服务、预约试驾、选门店与日期|已绑车补首页来源和实际返回，核两种预约的分工，不提交|
|我的|订单子栏与售后、活动记录、试驾报告分享关闭|用已有记录的账号复核下段、状态、分享返回，区分报告可读与驾驶数据可用|

先复查原始记录。仍缺证据时保留入口文案、点击前帧、点击动作、稳定落点和实际返回。每个可滚动区段连续保留重叠内容至末尾，横滑和不同分栏分别记录。未验证其他平台。
