# Android App Analysis Task Prompt Template

For the automotive project, use [its task prompts](../projects/automotive/Sol汽车App竞品分析执行提示词.md) for a single-app study, historical import, offline comparison, or tool implementation. The generic template below starts a device walkthrough.

Copy the template below, replace known placeholders, and send it to an agent that can read this skill. Unknown package/version/device facts may remain `自动查询`; the agent should discover them during preflight. Do not leave unknown placeholders as literal output-directory names.

This template intentionally references the current Skill workflow instead of a fixed number of stages. It uses stable feature IDs and session evidence directories rather than obsolete three-digit-only screenshot names or `*` filename separators.

## 可直接使用的分项任务

- 全景建档：用 $android-app-competitive-analysis 对【App、版本、角色】做安卓全景探索，按七轮复查，交付带证据编号的单品档案和缺口。只做事实采集。
- 历史导入：只整理【路径】中的【专题】，不连设备。保留原图、来源和未知条件。缺连续证据的路径留空，列出补测条件。
- 定点补证：基于【包 ID 与修订】复核【案例、角色、终点】，只重开关联分支，输出新修订。
- 离线比较与决策：只读【固定资料包】，围绕【问题】为【主 App】输出可比矩阵、证据、选择及验证指标。缺口返回单品任务。

## 通用真机研究

- Copyable task prompt
- Placeholder guide
- Compatibility mapping for older prompts

```text
请调用 android-app-competitive-analysis Skill，对目标 Android App 完成一次证据驱动的体验分析与竞品研究。先读取 SKILL.md 及其要求的 references，再执行当前完整工作流；不要按旧版“五阶段/阶段1.5”等编号猜测流程。

【目标 App】
- App 名称：{APP_NAME}
- 包名：{PACKAGE_NAME_OR_AUTO_QUERY}
- 版本号/版本代码/渠道：{VERSION_AND_CHANNEL_OR_AUTO_QUERY}
- 测试类型：{FIRST_FULL | RESUME | NEW_VERSION_REVIEW}
- 行业画像：{INDUSTRY_PROFILE_OR_AUTO_INFER}

【设备与工具】
- 设备连接状态：{DEVICE_CONNECTION}
- UI 控件树状态：{UI_TREE_STATUS_OR_TEST_DURING_PREFLIGHT}
- 截图/图像理解/OCR能力：{VISUAL_CAPABILITIES}
- 账号与角色：{ACCOUNT_STATE_MATRIX}
- 地区/城市/组织等环境：{REGION_OR_CONTEXT}

请实际运行 adb 与 uiautomator 预检。不要把“已开启无障碍权限”等同于控件树一定完整；WebView、Canvas、地图、视频等页面需结合截图、OCR、录屏或人工观察。

【研究与范围】
- 本次要支持的决策：{DECISION_TO_SUPPORT}
- 目标用户/核心任务：{TARGET_USERS_AND_JOBS}
- 覆盖要求：{COVERAGE_CONTRACT}
  默认采用全量拆解：覆盖全部一级入口、关键二三级入口、Profile/设置二级菜单；覆盖未登录及可用的已登录状态；每类相关核心任务至少验证一个安全可复现的异常或边界状态。
- 重点模块：{FOCUS_MODULES}
- 对比对象/历史基线：{COMPARISON_APPS_OR_BASELINE_VERSION}
- 风险边界：{RISK_BOUNDARIES}

重点模块用于增加深度，不自动缩小全量基线。遇到支付、下单、发布、实名、车控、紧急服务或其他敏感操作，执行“记录最后安全步骤 -> 取消/返回 -> 核验是否产生状态 -> 恢复稳定入口 -> 继续其他队列项”的协议，并写入用户补充体验清单。

【知识库与证据归档】
- 知识库根目录：{KNOWLEDGE_BASE_ROOT}
- App 规范目录名：{CANONICAL_APP_DIRECTORY_NAME}
- 历史知识库（如有）：{HISTORY_PATH}

严格使用 Skill 当前归档规范：
- 每个 App 一个根目录；同一 App 不按版本新建平行 App 目录。
- 每次测试一个 evidence/<session-id>/ 批次。
- 截图/UI dump/录屏使用 `<功能编号>_<两位序号>_<页面或流程>_<状态>.<扩展名>`，例如 `SEA-03_02_搜索结果_空状态.png`。
- 截图和 UI dump 使用相同功能编号、序号、页面及状态；同时维护 manifest.csv、coverage-ledger.csv、可视化 README 和断点文件。
- 手机端截图按 Skill 规范归档到 Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>/ 并尝试媒体扫描。

【版本策略】
- 首次全量测试：生成当前版本功能清单，并初始化功能清单_演进总表.md。
- 新版本复测：先读取最近可靠版本清单和历史证据，再做差分；新增/变化/退化/迁移/下线项详细测试与取证。
- 当前版本清单仍须列出全部功能。无变化项可沿用历史描述，但必须注明来源版本，并标记“本版已抽检”或“本版未复验”，不能冒充本版已实测。
- 更新功能清单_演进总表.md，明确源版本、目标版本、变化类型及有前后证据的已验证优化点。

【必须落盘的交付物】
1. `{APP}/README.md`：可视化总入口，链接全部文档、版本、证据批次与代表性截图。
2. `{APP}/研究简报.md`：决策目标、用户、任务、问题、假设、成功信号与限制。
3. `{APP}/测试记录.md`：原始过程、步骤、证据文件、边界返回点，末尾附完整自查清单。
4. `{APP}/任务旅程.md`：核心任务的发现、理解、决策、操作、结果与恢复。
5. `{APP}/体验发现清单.md`：带发现编号、功能编号、事实、影响、严重度、置信度、证据和建议方向。
6. `{APP}/versions/<version>/功能清单.md`：该版本完整功能快照。
7. `{APP}/功能清单_演进总表.md`：跨版本功能演进历史。
8. `{APP}/深度体验分析.md`：研究问题答案、体验诊断、根因与机会。
9. `{APP}/对比评价与建议.md`：功能/任务级对比、Transfer/Adapt/Avoid 结论和建议。
10. `{APP}/版本变更记录.md`：新版本复测时追加本版本条目。
11. `{APP}/evidence/<session-id>/`：截图、UI dump、录屏、manifest、覆盖台账、视觉索引、用户补充清单和断点状态。

若同一知识库已有其他 App，只有在用户/任务/状态具有可比性时才更新横向对比，并披露不一致条件。

【执行与收尾】
- 以 coverage-ledger.csv 驱动任务，不在只完成重点模块后提前结束。
- 中断时持久化断点；测试类型为 RESUME 时，先恢复最新明确的未完成会话，不重做已完成项。
- 所有关键判断区分实测事实、系统证据、推断、待验证和未覆盖。
- 完成后逐项执行 references/walkthrough.md Final Self-Check，把每项结果附在测试记录.md 末尾。
- 最终对话只汇报完成范围、关键发现、文件路径、覆盖数字、未覆盖原因和用户待办；文件交付不能只存在于对话中。
```

## Placeholder Guide

| Placeholder | Meaning |
|---|---|
| `{APP_NAME}` | Display name; use the existing canonical app directory name when present |
| `{PACKAGE_NAME_OR_AUTO_QUERY}` | Android package or `自动查询` |
| `{VERSION_AND_CHANNEL_OR_AUTO_QUERY}` | Version name/code/channel or `自动查询` |
| `{FIRST_FULL \| RESUME \| NEW_VERSION_REVIEW}` | First full analysis, interrupted-session continuation, or version review |
| `{DEVICE_CONNECTION}` | USB/emulator/ADB availability and authorization state |
| `{UI_TREE_STATUS_OR_TEST_DURING_PREFLIGHT}` | Known UI-tree capability or instruction to test it |
| `{ACCOUNT_STATE_MATRIX}` | Logged-out/logged-in plus available member, owner, merchant, creator, admin, or other roles |
| `{COVERAGE_CONTRACT}` | Full or sampled coverage, required roles/states, and exception samples |
| `{FOCUS_MODULES}` | Modules needing deeper analysis; may be empty |
| `{RISK_BOUNDARIES}` | Actions that must not be submitted or require user intervention |
| `{KNOWLEDGE_BASE_ROOT}` | Shared root for all app archives and comparisons |
| `{CANONICAL_APP_DIRECTORY_NAME}` | Stable app subdirectory name; do not create aliases per version |
| `{HISTORY_PATH}` | Existing app archive/evolution inventory, when available |

## Compatibility Notes For Older Prompts

- “严格按照五阶段” maps to “follow the current SKILL.md workflow”; do not freeze a stale stage count.
- `<三位序号>*<分类>*...` maps to the stable feature-ID naming in `evidence-archive.md`; do not use `*` in filenames.
- `<APP>/screenshots/<VERSION>/<CATEGORY>/` maps to canonical `evidence/<session-id>/screenshots/`, with category and feature grouping provided by filenames, manifest, and visual indexes.
- A single `<APP>/功能清单.md` maps to both `versions/<version>/功能清单.md` and `功能清单_演进总表.md`.
- Incremental review may reuse unchanged historical descriptions, but reuse status and evidence provenance must remain visible.
