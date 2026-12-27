# Android App 功能探索与竞品分析

**2026-12-27 · 鸿蒙智行与五款汽车 App**　[研究与七份报告](projects/automotive/comparisons/20261227_hima-por-mi-nio-xp-li_purchase-ownership/README.md) · [六款知识库](projects/automotive/竞品知识库/README.md) · [19 项建议](projects/automotive/comparisons/20261227_hima-por-mi-nio-xp-li_purchase-ownership/建议与验证.csv) · [下载全部原图与离线知识库](projects/automotive/atlas/20261227-six-apps/README.md)

本批含经用户明确授权在此公开仓库发布的实机原图和记录，可能涉及账号、车辆、位置及会话。再次传播前请核对权限。

把一次真机走查变成可查询、可补证的单品知识库，再用固定版本的证据做产品决策。支持通用 Android App，内置新能源汽车专项。适配具备文件、工具和图像能力的不同 Agent。

[安装](#安装到-codex) · [Skill 入口](SKILL.md) · [手机与模型接入](references/agent-compatibility.md) · [模型分工与用量](references/model-routing.md) · [可复制的任务](references/task-prompt-template.md) · [汽车项目](projects/automotive/README.md) · [归档治理](governance/README.md)

| 任务 | 输入 | 输出 |
|---|---|---|
| [A · 探索一个 App](references/discovery.md) | 授权设备、历史材料或原库加新版本 | 交互式页面层级和业务架构、路径、原始画面、覆盖和缺口、跨版本索引 |
| [B · 离线竞品分析](references/comparison.md) | 两个以上固定单品包、决策问题，可指定主 App | 领导简报、详细证据、对比矩阵、主 App 建议和补测单 |

两步可单独使用。A 不需要竞品，B 不操作手机。已有库可先按页面、业务或版本检索。用户只要求同步代码时，研究资料保留原位。

封存后用 [coverage](references/field-comparisons.md) 检查每项业务、角色和页面，用 [revisit](references/single-run-completion.md) 找出同名入口中尚未核验的状态。`coverage-map` 将一个或多个版本的逐页核验表、入口、操作前后帧和缺口汇集到本地 HTML。比较简报只统计共同任务的配对，品牌补充样本单列。点击前需核实控件原文与可能的外发、留痕和车辆影响，详见[操作回执](references/field-events.md)。

## 一次读图，逐次记录操作

- [现场](references/field-events.md)用 `event` 保存操作前图、具体控件或方向、发出时间和后图。相同画面可复用可见事实，每次访问单独留证。无反馈点击、中断和未知结果不进入成功路径。
- [批量截图](references/replay.md)用 `packets` 和 `replay`。首次只传独立原图，复核先传短事实，需要裁决时回看具体画面。由宿主调用已获准的轻量视觉与标准模型，本地脚本无需配置模型密钥。用 `replay inspect` 按目标或访问编号取证，默认最多 3 条。
- [独立录屏复核](references/video-audit.md)用同一批原图比较纯截图与带记录流程。`audit-contacts` 查点位和手势，`audit-video` 逐步核控件、完整路线与业务证据。操作记录只在本地匹配。`replay extend` 可在独立修订中补看少量遗漏目标，沿用首轮回执并保留全部用量。
- [配对验收](references/paired-study.md)用 `paired` 追踪新增与丢失的功能、逐步动作、完整路线及总 token，含正式预检、失败和返工。离线候选与现场回执分开评价。

历史截图按顺序回放只能恢复候选动作。日常保留静止画面的未知状态，核对真实操作请查连续回执。支持自动重连的执行环境在发请求前用 `replay claim` 登记领取，断开后优先取回原请求结果。工具能减少重复传图，实际耗时与费用仍要单独核算。

## 三分钟演练

核心工具使用 Python 3.9+ 标准库。下面的命令生成两个合成品牌及演练输入，不联网、不连接设备、不改原材料。请选择一个尚不存在的输出目录。

```sh
WORK="$HOME/app-study-demo"
python3 -B scripts/study.py demo "$WORK"
BOOK="$WORK/library/DEMO_A/versions/1.0/demo01"
python3 -B scripts/study.py verify "$BOOK"
python3 -B scripts/study.py find "$BOOK" 试驾报告 --brief --limit 1
python3 -B scripts/study.py route "$BOOK" --from P:首页 --to F:TEST_DRIVE_REPORT --observed
python3 -B scripts/study.py focus "$WORK/report" DRIVE_REVIEW --brief
python3 -B scripts/study.py history "$WORK/library/DEMO_A" 试驾报告
```

打开 `$WORK/routing/index.html` 切换任务、现场条件和输入量，查看选模建议、额度和复现命令。再从页面下方进入模拟甲的知识库或领导简报。`$BOOK/index.html` 看页面、业务、路径和覆盖，`report/details.html` 查看逐项证据，`examples/` 提供可运行的数据格式。演练中的设备和模型均为模拟，另附的本地实测用量仅供参照。无 Pillow 仍可运行，演示图会改用位置卡。

`$WORK/receipts/` 是独立的合成回执示例。打开其中的 `library/TRACE/versions/1/trial/index.html`，逐帧检查同图复访、等待和点击无反馈。

```sh
python3 -B scripts/study.py packets "$WORK/receipts/input.json" --blind
python3 -B scripts/study.py route "$WORK/receipts/library/TRACE/versions/1/trial" \
  --from S:S-home --to S:S-drives --observed --recorded-only
```

## 模型怎么选

建议从一个能核图的轻量模型和一个处理复杂任务的标准模型试起。只有单个模型时也可按任务调整推理强度、输出上限和输入范围。先通过[接入预检](references/agent-compatibility.md)与本项目样本测试，参数量只供初选。

| 任务 | 默认用谁 | 何时换档 |
|---|---|---|
| 存档、去重、路径、步数、矩阵、报告排版 | 本地脚本，无模型调用 | 缺证时列条件，不请模型补造 |
| A 日常登记、单页看图 | 轻量文本、通过样图验收的轻量视觉 | 无标签、细字和复杂分支交标准视觉。无人能核图就保留待核 |
| A 独立复核、B 界面和业务建议 | 标准档，界面问题需视觉 | 证据齐备仍有争议，才把该点提给强档。未接强档可保留争议 |
| B 任务对齐、领导版压缩 | 轻量文本 | 只带已核事实和引用。含义不一致转标准复核 |

在 [分阶段选型和降级指南](references/model-routing.md) 查看单模型、双模型、多模型清单，限流回退、预算预留和成本验收。`dispatch` 离线给出选型，切换和限额由宿主执行。清单只存预检路径、档位和许可，不存密钥。无终端可按[字段协议](references/operations.md)交接。

```sh
python3 -B scripts/study.py dispatch screen
python3 -B scripts/study.py dispatch branch --signal unclear
python3 -B scripts/study.py dispatch screen --signal overlay
```

平时用 `next --brief`、`find --brief`、`route --brief` 或仅查实走样本的 `route --observed`。B 用 `focus --brief` 先查一项能否比较。收尾仍按 `next --all` 全查。402 次本地查询中，精简返回的文本 token 比旧版少 39.92% 至 42.22%，仅适用于本组样本，不代表总账单。见[验证口径](references/model-routing.md#本地对照)。

## A 的覆盖与知识复用

- **先扫页面，再从业务反查。** 实际一级入口、控件、页面区域、16 类页内检查、业务旅程和角色状态分别记账。汽车从 [128 个行业候选](references/automotive/functions.json)、[10 类身份、48 个状态与 9 条旅程](references/automotive/scenarios.json)起步，发现独有能力另建编号。支持[非汽车行业](references/industry-profiles.md)。
- **过程可复核。** `start → next → 首帧 → event / frame → apply → freeze → verify`。逐项记录无障碍树遗漏、隐藏入口、上下滑动、受阻条件和每个安全终点。独立核对遗漏，分开统计已处置、直接核验、规则和未见。无法保证所有角色、地区、灰度和服务端条件下绝对穷尽。[执行示例](references/operations.md) · [收尾门槛](references/single-run-completion.md) · [断点恢复](references/resume-protocol.md)
- **原图可追踪。** 授权 App 画面不打码。系统弹窗或通知可单独隔离遮挡，消失后在同一状态重截。按栏目、功能、任务、分支、步号、页面、状态和 E 编号保存。不能把采集许可当作公开许可。[截图规范和 GitHub 同步](references/evidence-archive.md)
- **模型可以直接查。** 使用 `find`、`route`、`history` 或读取 CSV、JSONL、SQLite，定位页面的上级、下级、区域、来路、业务和证据。区分实走极值与图上推导，循环路径有预算，结果会标注下界。升级用 `--base` 复用编号和原图，变化、未复核和条件不同分列。[版本迭代与旧包回放](references/version-evolution.md)

已有汽车项目可先用 `python3 -B scripts/study.py audit-archive 项目目录` 只读核对导入、现场和分层截图清单，再用 `preview` 回放指定快照。清单完整性和业务是否核验分开判定。

## B 的决策报告

明确主 App 后，用 `compare` 选择业务与固定版本。只比较证据支持的维度。对齐条件、实际任务起点、结果和证明类型后再谈步数。按决策问题加入界面、信息架构、恢复、服务承接等评议，带双方证据、假设、取舍和验证方法。领导版最多三条，详细记录单列。没有足够材料也要说明暂缓什么、优先补什么。默认不带原图；只有获准后才使用 `--include-images` 输出可离线查图的报告。

## 安装到 Codex

首次安装只检出通用工具。仓库含历史研究资料，安装时不必下载。

```sh
DEST="$HOME/.codex/skills/android-app-competitive-analysis"
git clone --filter=blob:none --sparse https://github.com/wuji3925/android-app-competitive-analysis.git "$DEST"
git -C "$DEST" sparse-checkout set agents references scripts tests
```

已有 Git 安装先检查 `git -C "$DEST" status -sb`，无本地改动时用 `git -C "$DEST" pull --ff-only`。本地定制保留在独立分支。

## 安装到其他 Agent

将上述 `DEST` 改为运行环境的技能目录，例如 Claude Code 个人级 `$HOME/.claude/skills/android-app-competitive-analysis`。也可直接按原结构复制 `SKILL.md`、`references/`、`scripts/` 和 `tests/`，加载 SKILL.md 作为项目指令。`agents/openai.yaml` 是可选展示元数据。核心流程无需指定的云模型、MCP 或浏览器服务。

在 Skill 根目录运行 `python3 -B -m unittest discover -s tests`。测试使用模拟设备和合成材料，无需登录或联网。单元测试、浏览器核对和真机验收分开记录。

想把同一版交给另一个执行环境时，在仓库根目录从已核对的提交导出独立包。先选出 Skill、指南、运行文件和测试，再打包这棵小目录树，避免精简检出触发历史图片下载。解压后先读 `SKILL.md`，再用当前模型做预检。

```sh
TREE=$(git ls-tree -z HEAD -- SKILL.md agents references scripts tests | git mktree -z)
git archive --format=zip --prefix=android-app-competitive-analysis/ \
  --output=../android-app-competitive-analysis.zip "$TREE"
```

跨环境先对同一份演练结果复算。模拟甲从首页到试驾报告有 2 步和 3 步两种路线，模拟乙有 1 步。试驾评价缺少双方画面，必须列为待补。模型还需独立解释每条路径的前后图和安全停止位置。能运行示例只验证工具与数据格式。

## 历史研究与案例

| 入口 | 适合的任务 |
|---|---|
| [鸿蒙智行](projects/automotive/竞品知识库/鸿蒙智行/README.md) | [在线工作台](https://wuji3925.github.io/android-app-competitive-analysis/) · [只读汇报](https://wuji3925.github.io/android-app-competitive-analysis/report.html) · [五栏平铺](https://wuji3925.github.io/android-app-competitive-analysis/#platform=Android&batch=r06&map=all) · [无图版](https://wuji3925.github.io/android-app-competitive-analysis/share.html) |
| [理想汽车](projects/automotive/竞品知识库/理想汽车/README.md) | 回看购车与试驾历史资料 |
| [汽车专题](projects/automotive/README.md) | [当前进度](projects/automotive/STATUS.md) · [下一步](projects/automotive/ROADMAP.md) · [版本和证据索引](projects/automotive/竞品知识库/README.md) |

> 仓库公开。鸿蒙智行 r07 的 1,036 张截图及部分工作台画面含个人信息。对外演示优先使用无图版。

## 鸿蒙智行 · 2026-12-20

[复核报告](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/README.md) · [逐项查图](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/查图.md) · [39 项缺口](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/gaps.csv) · [简报](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r05/复核简报.pdf)

53 项已逐项复核。新增 9 项直接查看，累计 **84/128**。另有 5 项查到规则，39 项待补。两轮独立复查已完成，在线工作台 v14 保留历史样本。

[E1–598](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r03/README.md) · [E599–1078](projects/automotive/竞品知识库/鸿蒙智行/versions/3.0.4.260/packages/HIMA-20261219/r04/README.md)　1,072 帧真机、6 帧模拟器，原图经本人授权公开，含个人、车辆及位置等信息。
