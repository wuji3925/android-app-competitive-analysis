# Android App Competitive Analysis

## 鸿蒙智行 · 2026-12-20

[复核报告](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/README.md) · [逐项查图](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/查图.md) · [39 项缺口](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/gaps.csv) · [简报](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/复核简报.pdf)

53 项已逐项复核。新增 9 项直接查看，累计 **84/128**。另有 5 项查到规则，39 项待补。两轮独立复查已完成，在线工作台 v14 保留历史样本。

[E1–598](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r03/README.md) · [E599–1078](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r04/README.md)　1,072 帧真机、6 帧模拟器，原图经本人授权公开，含个人、车辆及位置等信息。

**[安装 Skill](#安装到-codex) · [通用流程](SKILL.md) · [各 App 资料总览](projects/automotive/竞品知识库/README.md) · [同步与命名规范](governance/README.md)**

用通用 Android Skill 做真机走查、证据归档和竞品分析。只安装工具可跳过整个 projects 目录。

```mermaid
flowchart LR
  S["通用 Skill"] --> T["汽车研究"]
  T --> A["单 App 档案"]
  T --> B["跨品牌比较"]
  A --> V["应用版本"]
  A --> H["历史导入"]
  V --> P["走查批次及修订 rNN"]
  V --> W["工作台快照 vN"]
  P --> B
```

| 入口 | 适合的任务 |
|---|---|
| [鸿蒙智行](projects/automotive/竞品知识库/鸿蒙智行/README.md) | [在线工作台](https://wuji3925.github.io/android-app-competitive-analysis/) · [只读汇报](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [五栏平铺](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&map=all) · [无图版](https://wuji3925.github.io/android-app-competitive-analysis/share.html) |
| [理想汽车](projects/automotive/竞品知识库/理想汽车/README.md) | 回看购车与试驾历史资料 |
| [汽车专题](projects/automotive/README.md) | [当前进度](projects/automotive/STATUS.md) · [下一步](projects/automotive/ROADMAP.md) · [版本和证据索引](projects/automotive/竞品知识库/README.md) |

> 仓库公开。鸿蒙智行 r07 的 1,036 张截图及部分工作台画面含个人信息。对外演示优先使用无图版。

这是一个用于 **Android App 真机竞品体验与产品研究** 的通用 Agent Skill。它不绑定单一模型或智能体产品，可供 ChatGPT、Codex、Claude Code，以及其他具备终端和文件/图像处理能力的智能体使用。通过 ADB、截图、UI dump、录屏、多模态评审和结构化研究，把 App 体验沉淀为可复用的功能清单、用户任务旅程、竞品对比、体验诊断、版本演进和优化建议。

项目采用可移植的 `SKILL.md + references/` 结构。`agents/openai.yaml` 只是 Codex 的可选展示适配，不是主流程依赖。

**汽车研究项目入口**　单款 App 洞察、历史材料导入和基于冻结资料包的离线对比，分别按[汽车项目首页](projects/automotive/README.md)选择任务。下文的 A/B/C 是设备与证据取得方式，汽车专题的 A/B 是两种研究任务。

**最新真机研究 · 2026-12-15**　[鸿蒙智行走查进度](projects/automotive/竞品知识库/鸿蒙智行/README.md) · [r06 报告与证据](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261215/r06/README.md) · [待补证清单](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261215/r06/gaps.csv)

Android 3.0.4.260 绑车账号已完成五个模块走查和两轮独立复查。128 项候选中，66 项达到只读或预览目标，62 项仍需补证。

## 适用场景

适合用于：

- 跑一遍某个 Android App 的核心功能和信息架构。
- 对多个竞品 App 做横向体验对比。
- 沉淀功能清单、页面路径、截图索引和 UI dump 证据。
- 输出有证据支撑的 UX 问题、亮点和优化建议。
- 回答产品定位、关键用户任务、体验根因和竞品做法可迁移性等研究问题。
- 对汽车、电商、内容社区、本地生活、出行、金融、工具效率、企业 SaaS 等不同类型 App 做专项分析。

这套 Skill 的默认能力是通用 App 体验分析；行业专项能力通过 `references/industry-profiles.md` 按需补充。

## 先选本次要交付的结果

| 任务 | 怎么开始 | 何时结束 |
|---|---|---|
| 单 App 全景探索、历史导入或补证 | [七轮走查和离线工具](references/discovery.md) | 可核对的事实档案、覆盖分母和缺口，单品可独立交付 |
| 体验分析或多 App 对比 | [研究方法](references/research-and-synthesis.md) | 按同一任务、身份和业务状态列差异，区分直接可比、有限可比和证据不足 |
| 为指定主 App 做产品决策 | [任务示例](references/task-prompt-template.md) | 明确选择、代价、优先级与验证指标 |

汽车项目 A 对应单品建档，B 按需要衔接分析和决策。历史导入和固定包比较无需连接手机。下文设备预检和通用走查清单仅用于现场工作。

[汽车候选库](references/automotive/functions.json)按生命周期组织 12 域 128 项。[场景库](references/automotive/scenarios.json)列出 10 种角色、11 类业务对象与 9 条候选旅程。购车、试驾、车控三域的 38 个名称来自可见清单，其余 90 项是补充建议。所有条目、风险和路径都要按目标 App 复核。

在仓库根目录用 Python 3.9+ 试跑。把 RUN 换成私有批次内尚未创建的目录。

```bash
RUN="$(mktemp -d)/sample"
python3 -B scripts/discovery.py init "$RUN" --app 示例 --profile auto --only TEST_DRIVE_REPORT
python3 -B scripts/discovery.py export "$RUN" review-01
python3 -B -m unittest discover -s tests -v
```

打开 `$RUN/review-01/index.html` 查看结果。空白任务应显示待探索。填入实测记录后换新目录再导出。工具生成本地 HTML、JSON、SQLite 快照，可选 Excel。现场动作由持有设备权限的执行者完成，脚本不会自动操作手机、判断截图语义、生成 PPTX 或发布材料。

## 核心原则

1. **证据优先**：所有关键判断都要区分“已实测 / 系统证据 / 强推断 / 待验证 / 未覆盖”。
2. **覆盖系统化**：先做全局入口扫描，再深挖核心任务流程。
3. **分类可复用**：同一批竞品使用稳定字段和分类，方便后续横向对比。
4. **建议可落地**：优化建议必须落到具体页面、路径、交互、文案、状态或流程规则。
5. **隐私与安全克制**：不提交支付、下单、真实服务请求、金融交易、车控指令、医疗政务申请等高风险动作。
6. **归档可追溯**：功能清单、截图、UI dump、录屏和结论使用同一功能编号；每个 App、每次分析都有独立目录。
7. **单次尽量闭环**：以覆盖队列持续执行，敏感步骤取消并恢复后继续其他功能，直到所有已发现项都有明确结论。
8. **支持断点续体验**：将进度和恢复路径持久化到分析目录，用户要求继续后可跨会话恢复，不依赖上一次对话上下文。
9. **双功能清单**：每个版本有清晰快照，App 根目录有持续更新的演进总表，两者通过稳定功能编号关联。
10. **研究驱动**：先明确用户、任务、研究问题和决策目标，再组织覆盖范围和证据。
11. **多模态洞察**：结合截图、录屏、UI XML 和系统证据分析视觉层级、文案、交互、信任、无障碍风险和情绪变化。

## 使用条件

全自动真机分析需要：

- 电脑已安装 Android Platform Tools，终端可以执行 `adb`。
- Android 手机已开启 USB 调试并授权当前电脑，或已有启动中的模拟器。
- 目标 App 已安装并可正常启动；需要登录的流程应准备合规测试账号。
- 智能体有权执行终端命令、读写分析目录，并能查看截图或解析 UI XML。
- 用户已明确测试边界；支付、下单、发布、车控、金融、医疗政务等高风险动作默认停在最终提交前。

建议先运行：

```bash
command -v adb
adb version
adb devices -l
adb shell getprop ro.product.model
adb shell getprop ro.build.version.release
adb shell wm size
```

根据能力分为三种模式：

| 模式 | 条件 | 可输出结论 |
|---|---|---|
| A 智能体全自动 | 可执行 ADB、采集并检查截图/UI XML、写入文件 | 真机实测分析，但只覆盖实际走查范围 |
| B 人机协同 | 用户代为操作手机或运行命令并提供证据 | 基于所提供证据的分析，需标记人工步骤 |
| C 静态分析 | 只有商店资料、APK 信息、历史截图或文档 | 静态评审，不得称为真机体验结论 |

## 目录结构

```text
android-app-competitive-analysis/
  SKILL.md
  tests/
  governance/
  projects/automotive/
    竞品知识库/
    comparisons/
    atlas/
  scripts/
    discovery.py
    explorer.py
    screens.py
  agents/
    openai.yaml
  references/
    discovery.md
    discovery-rules.json
    automotive/
    walkthrough.md
    agent-compatibility.md
    evidence-archive.md
    industry-profiles.md
    resume-protocol.md
    research-and-synthesis.md
    single-run-completion.md
    task-prompt-template.md
    version-evolution.md
```

- `SKILL.md`：通用 Android App 竞品分析主流程。
- `references/industry-profiles.md`：行业画像扩展，包括电商、内容社区、本地生活、出行、金融、医疗/教育/政务、企业/SaaS、汽车/车主服务等。
- `references/agent-compatibility.md`：不同智能体的安装、能力映射、降级方式和适配检查项。
- `references/evidence-archive.md`：功能编号、文件命名、单 App 目录、分析批次、手机相册和可视化索引规范。
- `references/single-run-completion.md`：单次运行覆盖队列、发现收敛、敏感步骤返回恢复和用户补充体验规范。
- `references/resume-protocol.md`：设备关机、token 用尽、断连或上下文丢失后的检查点与恢复规范。
- `references/research-and-synthesis.md`：研究简报、用户任务、多模态评审、发现分级、竞品迁移和机会综合规范。
- `references/task-prompt-template.md`：可直接复制的任务启动模板，以及旧版提示词到当前流程的兼容映射。
- `references/version-evolution.md`：版本差分、更新优化点、双功能清单和长期演进记录规范。
- `agents/openai.yaml`：可选的 Codex UI 展示信息和默认提示，不影响其他智能体使用。

## 安装到 Codex

首次安装仅检出工具文件，研究材料留在 GitHub。

```bash
mkdir -p ~/.codex/skills && cd ~/.codex/skills
git clone --filter=blob:none --sparse https://github.com/wuji3925/android-app-competitive-analysis.git &&
cd android-app-competitive-analysis && git sparse-checkout set agents references scripts tests
```

如果本地已经存在该目录：

```bash
cd ~/.codex/skills/android-app-competitive-analysis
git pull
```

## 安装到 Claude Code

个人级安装：

```bash
git clone --filter=blob:none --sparse https://github.com/wuji3925/android-app-competitive-analysis.git \
  ~/.claude/skills/android-app-competitive-analysis &&
git -C ~/.claude/skills/android-app-competitive-analysis sparse-checkout set agents references scripts tests
```

项目级安装可放到：

```text
<project>/.claude/skills/android-app-competitive-analysis/
```

Claude Code 可通过 `/android-app-competitive-analysis` 调用，也可以用自然语言触发。需要在 Claude Code 权限设置中允许本次分析所需的 ADB 命令和证据目录访问。

参考：[Claude Code Skills 官方文档](https://code.claude.com/docs/en/skills)。

## 安装到其他智能体

- 支持 Agent Skills 或 `SKILL.md`：把 SKILL.md、agents、references、scripts 和 tests 按原结构安装到该平台规定的 Skill 目录。
- 支持项目指令但不支持 Skill 自动发现：将 `SKILL.md` 作为任务指令加载，并保持 `references/` 相对路径可访问。
- 通过 MCP 提供工具：将终端、文件和图像能力接入可信 MCP，再用本仓库承载分析流程。
- 只有聊天能力：采用 B/C 模式，由人工提供截图、录屏、UI XML 和命令结果。

详细适配方式见 `references/agent-compatibility.md`。

## 使用方式

在支持自然语言触发的智能体中可以直接描述任务，例如：

```text
使用 android-app-competitive-analysis，先检查运行条件，再连接安卓手机分析这个 App，输出功能清单、截图证据和优化建议。
```

Codex 可显式调用：

```text
Use $android-app-competitive-analysis to analyze this Android app on a connected phone and produce an evidence-backed competitive review.
```

Claude Code 可显式调用：

```text
/android-app-competitive-analysis 分析当前连接手机中的目标 App，并输出有证据支撑的竞品报告
```

需要填写完整任务参数时，使用 `references/task-prompt-template.md` 中的最新版模板。模板支持首次全量、断点续跑和新版本复测，并与当前功能编号、双功能清单和证据目录规范保持一致。

## 典型产物

- App 基本信息：包名、版本、设备、系统、账号/角色状态、测试边界。
- 信息架构和全量功能地图。
- 研究简报、关键任务旅程和体验发现清单。
- 核心流程走查记录。
- 截图与 UI dump 证据目录。
- 功能清单。
- App 功能演进总表和当前版本功能清单。
- 单 App 深度体验分析。
- 多 App 横向对比。
- 体验问题、亮点、机会点和优化建议。
- 覆盖台账与用户补充体验清单。

## 从功能走查到产品研究

Skill 会先建立研究简报，明确本次分析要支持的决策、目标用户、核心任务、研究问题、假设和成功信号。体验过程中不仅记录页面与功能，还会分析用户是否找得到、看得懂、做得完、能恢复、敢信任，以及视觉层级和文案是否支持当前决策。

每条关键发现都拆成观察事实、用户/业务影响、可能根因和建议方向，并分别标注严重度与证据置信度。跨 App 对比要求尽量匹配用户角色、任务和页面状态；竞品做法会被判断为可直接迁移、需要适配或不应采用，而不是简单照搬界面。

可按目标选择全量拆解、单任务审计、竞品基准、版本复盘、视觉/内容评审或快速诊断。全 App 竞品分析默认采用全量拆解；聚焦模式不会对未测试区域做全局结论。具备联网研究能力时，还可将真机证据与官方商店说明、版本说明和帮助文档交叉验证；公开评论只用于发现线索，不用于推断普遍用户态度。

## 单次运行完成标准

通用真机走查以“本次发现的功能项全部闭环”为目标：至少完成一轮不再发现新入口的复查，并让每个功能/状态进入“已实测、已达敏感边界、依赖阻断、不适用”之一。账号角色、地域、灰度、付费和外部服务可能使绝对全量体验不可实现，因此报告必须给出覆盖分母和排除项，不能笼统声称覆盖整个 App。

遇到支付、下单、发布、实名、车控、紧急服务或不可逆操作时，智能体会停在最后安全一步，记录未执行的按钮和步骤，取消/返回并确认是否产生草稿或状态变化，恢复到稳定入口后继续体验其他功能。只有用户必须亲自执行的步骤才进入 `用户补充体验清单.md`，其中包含入口路径、智能体返回点、用户应记录的状态、证据要求和回填位置。

全景建档另按七轮流程及两轮独立复查判定，具体见[审计规则](references/discovery.md)。

## 断点续体验

分析过程中持续维护 `resume-state.json`、`断点续体验.md`、`coverage-ledger.csv` 和 `manifest.csv`。每完成一个功能项、进入敏感/长流程前、保存证据后以及恢复稳定页面后都会刷新检查点。因此即使设备关机、ADB 断连、token 用尽或更换智能体上下文，进度也保存在 App 的证据目录中。

用户提出“继续上次分析”后，智能体会定位该 App 最新的未完成会话，校验包名、版本、设备、系统和账号角色，读取已完成/剩余项，并从稳定入口重新导航到第一个未完成功能。不会盲目重放坐标、重新编号功能或重复全部已完成流程。如果 App 版本或账号角色已实质变化，则保留旧证据并创建关联续跑批次。

## 版本更新与双功能清单

每个 App 同时维护两类功能清单：

- `功能清单_演进总表.md`：位于 App 根目录，每次版本分析后持续更新。包含版本时间线，以及每个功能的首次出现版本、最近变化版本、变化类型、已验证优化点和完整演进轨迹。已下线、合并或被替代的功能仍保留原编号。
- `versions/<版本>/功能清单.md`：版本快照，只呈现该版本存在或可观察到的功能、入口、状态条件、覆盖情况和证据，方便快速理解这一版本具体有什么。

版本更新分析会选择最近一次可靠版本作为基线，逐功能标记新增、优化、调整、退化、迁移、重命名、合并、替代、下线、未变化或待确认。只有具备前后版本证据且能说明实际收益的变化才记录为“已验证优化点”；分析者提出的未来优化建议不会混入 App 已实现的演进记录。

## 文件与截图归档

- 每个 App 使用独立目录：`竞品知识库/<App名称>/`。
- 每次分析使用独立证据批次：`evidence/<日期_版本_账号状态>/`。
- 功能清单先分配稳定功能编号，例如 `SEA-03`；相关截图、XML、录屏、测试记录和报告结论都沿用该编号。
- [截图保存规则](references/evidence-archive.md) · [保存与校验工具](scripts/screens.py)。本人账号保留完整画面，仅遮挡弹出消息通知。公开发布另核实授权。
- 新图按栏目、功能与任务、分支、步骤、页面与状态归档。例 `screenshots/03-爱车/CAR-01_查车况/02-胎压/0001_胎压详情_离线_E3.png`。
- 打开 `screen-map.html` 查看上级、前图、动作和后续分支。复用或重建页面树可读 `screen-map.csv`。历史截图沿用原链接。
- 每个证据批次生成 `README.md` 可视化画廊和 `manifest.csv` 清单；App 根目录 `README.md` 作为所有文档、批次和代表性截图的可视化入口。
- 相册对嵌套目录的展示方式可能因手机厂商而异，设备目录是最终归档依据，必须验证并记录实际表现。

## 维护约定

- `SKILL.md` 保持通用主流程，不把行业细节堆进主文档。
- 行业专项观察点优先更新到 `references/industry-profiles.md`。
- 智能体平台差异优先更新到 `references/agent-compatibility.md`，主流程避免绑定平台专属工具名。
- 文件命名、证据目录和相册规则优先更新到 `references/evidence-archive.md`。
- 单次覆盖闭环和敏感步骤规则优先更新到 `references/single-run-completion.md`。
- 中断检查点和续跑规则优先更新到 `references/resume-protocol.md`。
- 版本差分和双功能清单规则优先更新到 `references/version-evolution.md`。
- 研究设计、多模态评审和洞察综合规则优先更新到 `references/research-and-synthesis.md`。
- 通用任务启动字段和可复制提示词优先更新到 `references/task-prompt-template.md`。
- 每次更新后运行 Skill 校验：

```bash
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py ~/.codex/skills/android-app-competitive-analysis
```

- 本项目后续所有针对该 Skill 的优化，都需要同步提交并推送到 GitHub。
