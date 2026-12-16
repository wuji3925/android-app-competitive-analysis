# Evidence And Archive Specification

Read this file before creating output directories, assigning filenames, or capturing screenshots. The goal is one traceable chain from feature inventory to evidence to conclusions.

## Required App Directory

Use one directory per app. Prefer the display name for readability; add the package name only when two apps share a name.

```text
竞品知识库/
  <App名称>/
    README.md
    功能清单_演进总表.md
    研究简报.md
    任务旅程.md
    体验发现清单.md
    深度体验分析.md
    测试记录.md
    对比评价与建议.md
    版本变更记录.md
    versions/
      <version>/
        功能清单.md
    evidence/
      <session-id>/
        README.md
        manifest.csv
        coverage-ledger.csv
        用户补充体验清单.md
        resume-state.json
        resume-state.previous.json
        断点续体验.md
        screenshots/
        ui-dumps/
        recordings/
        logs/
```

If a project already uses `竞品分析/` or different document names, retain that convention while preserving one app directory and the `evidence/<session-id>/` boundary.

Use `<session-id>` = `<YYYYMMDD>_<version>_<account-state>`, normalized for filesystem safety. Examples:

- `20260713_v8.2.0_logged-out`
- `20260713_v8.2.0_member`
- `20260713_unknown-version_guest`

Never put evidence for two apps or two sessions in the same leaf directory.

## Feature IDs

Assign a stable ID to every inventory row. Recommended format:

```text
<category-code>-<two-digit-number>
```

Default category codes:

| Category | Code |
|---|---|
| 启动与引导 | ONB |
| 账号身份 | ACC |
| 首页导航 | NAV |
| 搜索发现 | SEA |
| 核心业务流程 | CORE |
| 详情与转化 | DET |
| 状态生命周期 | LIFE |
| 消息触达 | MSG |
| 客服帮助 | SUP |
| 商业化与权益 | COM |
| 设置隐私 | SET |
| 异常与性能 | ERR |

Industry profiles may define clear codes such as `CAR`, `ORD`, `PAY`, or `SOC`. Document custom codes in both `功能清单_演进总表.md` and each version-specific `功能清单.md`.

Rules:

- One feature ID represents one stable user-facing function, not one screenshot.
- Reuse the ID across sessions and app versions when the function remains conceptually the same.
- Add a new ID for a genuinely new function. Mark removed functions in the inventory; do not recycle their IDs.
- Put the ID in inventory rows, test records, evidence files, report headings/findings, comparison evidence, and recommendations.

## 截图保存与复用

### 画面保留

本人授权账号的研究截图保留完整 App 画面。**唯一需要遮挡的是弹出的消息通知横幅**，包括其他应用覆盖在当前页上的消息。页面内消息中心、业务弹窗、账号、订单、车辆、地图、头像、状态栏均原样保留。禁止自动遮顶、识别手机号后打码、裁剪或降低分辨率。输入密码、验证码时暂停采集。此规则不扩大其他人的账号权限，也不适用于日志或录屏。

先查看原始帧。无浮动消息填 `none`，直接复制字节。有通知时优先等消失后在同一状态重截。无法重现才按原图像素手工确认横幅矩形 `左,上,右,下`（不含右下边界），只遮这一块并复核区域外像素。工具不猜测通知，矩形模式才需 Pillow。不确定时保留在本机待核对区。原始临时帧不进入资料包。公开同步单独核对使用范围，无公开依据时保留本机原图并共享索引或获准的材料，不擅自改图。

### 结构与路径

每个 App、版本、角色和采集批次独立。新截图用 `scripts/screens.py` 归档到当前工作区。目录按栏目、功能和任务、分支组织，文件以分支内四位起步的步号排序，保留全批次唯一 E 编号。

```text
screenshots/03-爱车/CAR-01_查车况/01-主线/0001_爱车首页_离线_E1.png
screenshots/03-爱车/CAR-01_查车况/01-主线/0002_车辆状态_概览_E2.png
screenshots/03-爱车/CAR-01_查车况/02-胎压/0001_胎压详情_离线_E3.png
screenshots/03-爱车/CAR-01_查车况/01-主线/0003_车辆状态_返回_E4.png
```

- `parent` 是信息架构上级的截图编号，`previous` 是实际动作前一张证据。根节点和无连续证据的起点分别填 `-`，在动作里说明起点或断点。不得依据文件相邻、时间或编号猜测跳转。
- 上例 E2 上级与前图均为 E1。E3 由 E2 进入。E4 的上级仍是 E1，前图是 E3，动作是返回。多出口按实际前图生成多个后图。切 Tab、弹窗、滚动、失败重试、回退、复访分别记录，重复页面不覆盖。跨批次用带批次号的外部引用，不伪造连续操作。
- 页面名使用实际语义。分支标明主线、筛选、空态、异常等。路径不含个人值、日期、坐标或“最终版”。同一帧供多项复用时在清单引用同一 E 编号。XML 沿用相对层级和文件主名。其他录屏与日志沿用功能编号、序号、流程和状态。
- `screen-map.csv` 保存每图的路径、功能、到达动作、前后图、上级、通知范围和 SHA-256。`screen-map.html` 可点编号和查看原图。会话 README 链接两者。与原 manifest、run.json、transitions 共用 E 编号和相对路径。路径表只描述有证据的关系，不能自动证明功能通过。

### 采集示例

在 Skill 根目录执行，RUN 指向可写的独立批次。先确认设备和前台 App，临时截图放在受控目录。示例的通知参数仅用于人工已核对无横幅的帧。

```bash
FRAME=$(mktemp)
adb exec-out screencap -p > "$FRAME"
# 查看 FRAME 并确认页面、通知和动作，再保存
python3 scripts/screens.py "$RUN" add "$FRAME" --id E1 --section 03-爱车 \
  --feature CAR-01 --task 查车况 --branch 01-主线 --page 爱车首页 --state 离线 \
  --parent - --previous - --action 打开爱车 --notification none
python3 scripts/screens.py "$RUN" verify
```

每次保存后写回 run.json 的 evidence 和主清单。截图的 file、sha256 取自路径表，state 填实际状态 ID。新现场批次保留 `screen_map: true`。仅历史导入可沿用旧结构，记录原文件、缺口和能核实的边。不得对冻结包改名或补写。需要手机相册时，将已核对的成品按相同目录镜像到 `/sdcard/Pictures/AppCompetitiveAnalysis/<app-slug>/<session-id>/` 并触发媒体扫描，核对设备路径。执行中断后先核查孤图或不一致索引再继续。

## Manifest And Visual Index

Maintain `evidence/<session-id>/manifest.csv` with one row per artifact:

```text
feature_id,sequence,type,page_or_flow,state,relative_path,evidence_label,captured_at,notes
```

Maintain `coverage-ledger.csv` as the execution source of truth and `用户补充体验清单.md` for sensitive or dependency-blocked continuations. Follow `references/single-run-completion.md` for their schemas and completion rules.

Maintain `resume-state.json` and `断点续体验.md` throughout the session so work survives context or device interruption. Follow `references/resume-protocol.md`; keep prior evidence immutable when environment drift requires a continuation session.

Maintain `evidence/<session-id>/README.md` as the visual session index. Include:

1. Session metadata and test boundary.
2. Links to the feature inventory and test record.
3. Coverage summary by feature ID and terminal status, with links to the coverage ledger, user continuation list, and latest resume handoff.
4. Evidence table with feature ID, page/state, evidence label, and relative file link.
5. Embedded screenshots grouped by feature ID using relative Markdown image links.

Example:

```markdown
### SEA-03 搜索结果

| 状态 | 截图 | UI dump | 结论 |
|---|---|---|---|
| 空状态 | [原图](screenshots/01-发现/SEA-03_搜索/01-主线/0002_搜索结果_空状态_E2.png) | [XML](ui-dumps/01-发现/SEA-03_搜索/01-主线/0002_搜索结果_空状态_E2.xml) | 提供改词建议 |

![SEA-03 搜索结果空状态](screenshots/01-发现/SEA-03_搜索/01-主线/0002_搜索结果_空状态_E2.png)
```

The app-level `README.md` links the research brief, journeys, finding inventory, evolution inventory, every version inventory, all documents and sessions, summarizes current coverage, and embeds a curated set of representative screenshots. Keep full galleries at session level to avoid an unreadably large app homepage.

Before delivery, verify relative links resolve, every screenshot opens, filenames match manifest rows, and every manifest feature ID exists in both the analyzed version inventory and app evolution inventory.
