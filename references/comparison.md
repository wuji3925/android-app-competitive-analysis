# B · 从固定证据回答一个决策问题

B 离线工作。先完成[离线预检](agent-compatibility.md)，再固定主 App、对照组、任务、输入版本、批次、身份、日期和 digest。每个 App 选同条件的一版。多个角色拆成独立比较后再综合。未选主 App 时给对称比较，不指定品牌改造方向。主 App 调整后重新排序、核据和评议，不能只替换品牌名。

## 操作

“当前账号”、待核、空白、问号、N/A、UNKNOWN 等都缺少确定条件。登记时应写明可以回查的真实身份与对象状态。脚本对占位值检查全半角、空白、格式字符和大小写。两侧填成相同占位值，也不进入同条件比较。真实条件仍按原文严格核对，不自动合并相似词。只核清终点时可比较符合要求的结果字段，未核清起点时不比较步数。

演练包与研究包分别保存、分别分析。演示的预检记录仅适用合成样本。`report.json` 的 `preflight` 保留本轮模型、执行环境、能力测试结果与限制。使用不含个人信息的环境名称。

```sh
python3 -B scripts/study.py probe "$WORK/check-b" --mode compare --model "$MODEL" --harness "$HARNESS"
python3 -B scripts/study.py grade "$WORK/check-b" "$ANSWER_JSON"
python3 -B scripts/study.py verify "$A_BOOK"
python3 -B scripts/study.py verify "$B_BOOK"
python3 -B scripts/study.py compare "$A_BOOK" "$B_BOOK" --ready "$WORK/check-b/ready.json" \
  --question "试驾后，用户如何找回报告？" --primary "$KEY" \
  --only TEST_DRIVE_REPORT DRIVE_DATA DRIVE_REVIEW --out "$WORK/comparison-r01"
python3 -B scripts/study.py verify "$WORK/comparison-r01"
python3 -B scripts/study.py focus "$WORK/comparison-r01" TEST_DRIVE_REPORT --brief
```

`focus` 每次只取固定报告中的一项业务，可追加 `--pair 主代码 对照代码`。先看 `--brief` 的 `missing`、`observed` 和 `next`。缺任一方证据只补测，`observed` 为空不比较步数。去掉 `--brief` 可取完整的案例与样本，不带原评议或图片。引用和结论仍须逐项回到授权范围内的原件核实。

早期回放目录按 `verify "$BOOK" --media-root "$ORIGINAL"` 核实原图。无图包只能核对已登记文字和路径。工作台的在线快照、原始散图、版本更新日志和手工截图目录需先由 A 标清来源、缺口和证据编号。B 不主动补采或联网。输入不足两个 App 时，列明缺包、可复用事实和待补条件，先交阶段简报，不能虚拟竞品。

默认只输出文本和证据编号。如接收方获准查看全部对应原图且两方都是原图可验的本地冻结库，可加 `--include-images`。报告会按内容摘要去重，只带本轮矩阵所引的原始 PNG，点击明细中的 E 编号即可查图。分享时需携带整个目录，另核对授权，禁止将带图目录随代码自动公开。

## 跨页面旁证

同一选择在返回后是否保留，有时需要核对另一项业务。先在 `evidence` 按主目标列齐双方当次原件，另用可选的 `support` 保存其他任务给出的旁证。例如 `"support":{"DRIVE_DATA":{"DEMO_A":["E4"]}}`。键必须是本次矩阵中的另一个业务编号，品牌限于主证据中的应用，证据必须来自该品牌对应业务。品牌专项使用矩阵内完整编号。注明 `limitation`，解释哪些问题仍不能回答。旁证不改变配对结论，不能弥补主证据缺图。首次比对时可在未筛选的矩阵上 `focus` 核对每一项。

评议不接受手填的路径和步数。需要明确下一次补证时，给优先评议增加 `retest`，说明目标用户、前置条件、起点、终点和安全边界。领导简报优先使用入选评议里的首个补证计划。

## 对齐和推断边界

决策简报按 `scope_counts.pairs` 统计共同业务配对。`shared` 与 `specific` 分列共同任务与仅登记于某一品牌的补充观察。补充项可能是返回、等待或不同读数，一项不一定代表一个功能。为兼容检索，`counts`、`retest` 保留完整矩阵生成的组合，不能用来计算共同任务的缺口率。导出表按「口径」筛选，共同任务内同一配对仍可能有多条案例补测。

1. 同目标、同对象、同结果。汽车以标准业务 ID 对齐，双方原名与层级保留。通用行业审核业务定义后用共同 `alignment`。独有功能默认保留 `App代码/ID`。只看到行业候选或另一端未登记不等于功能不存在。
2. 看双方 `cases.csv`、`evidence.csv` 与原图，核对日期、账号权限、版本、入口来源、业务记录和异常条件。同一品牌的不同角色样本不能拼接。不同采集日期只说明各自样本，控制版本窗口后才讨论同期差异。无法证明同平台/角色/条件、同目标与证明层级，限定到明确可见的维度。缺少任一方本批证据时只列补测。
3. `start_key` 和 `endpoint` 分别填写跨品牌同义起点和目标结果。步数只比较同条件、同起终点、同证明类型、无断点、首次到达且有前后证据的旅程。多条同目标路线在同一案例列 `alternatives`，保留全部样本并标最短样本。多组条件混杂无法唯一配对时先缩小到对应案例。图上推导的捷径不能进决策数字。
4. 比较顺序以用户任务为主。逐行回答可发现性和层级、做出决定需要的信息、交互反馈与可恢复性、页面信息主次、业务帮助与回访。强调用户是否得到可执行的下一步。UI 评议实际看同状态原图，描述可见层次、按钮、选中与反馈。没有视觉证据时保留已核文字，不评价美观、辨识度或视觉可用性。详见[分析视角](research-and-synthesis.md)。
5. 操作步数多不一定差。识别多出的一步提供了什么，例如车型确认、价格核对或风险提示。不得从按钮数推算满意度、激活、转化率或商业收益。对比专家走查与车主体验研究时分开两类证据，可参考 [J.D. Power 的 OEM EV App 研究](https://www.jdpower.com/business/u-s-oem-ev-app-report/)及其[研究说明](https://www.jdpower.com/business/press-releases/2026-us-oem-ev-app-report/)。这里仅借鉴研究方法，不把海外分数当作本地结论。

## 评议和领导版

首轮命令生成可追踪的观察和待评审建议。由本轮执行者查看证据和补测清单，针对决策问题写 JSON 数组。复用 `demo` 输出的 `findings.json` 了解结构，换成真材实据。向同一命令加入 `--findings "$WORK/findings.json"`，输出到新的 `comparison-r02`。下例仅适合合成演练。

```json
[{"primary":"DEMO_A","feature":"TEST_DRIVE_REPORT","dimension":"信息架构","priority":1,
"observation":"模拟甲可从服务中心或消息找回报告，模拟乙首页可见入口。",
"impact":"消息被清理后，用户可能更依赖固定入口。",
"proposal":"试驾完成后在模拟甲首页增加报告入口，保留历史列表。",
"tradeoff":"首页入口可能挤占其他高频服务。",
"validation":"比较有消息和无消息时的首次找到率及回访成功率。",
"reviewer":"模拟评议","evidence":{"DEMO_A":["E1","E2","E4","E5","E6","E7"],"DEMO_B":["E1","E2"]}}]
```

- `priority` 为 1、2 或 3。依据受影响任务、影响程度和证据强度排序。主 App 明确时每条包含该方和至少一方对照。有限可比时另填 `limitation`，说清不同条件、可比较部分和不可推出的结论。UI 评议须 `images_checked:true`，人工复核须 `human_visual:true`。如由[单独的视觉助手](model-routing.md)读图，给 `compare` 加 `--visual-ready "$WORK/vision-b/ready.json"`。该模型须在同一执行环境完成 `compare` 预检。实际核图后在相应评议保留 `images_checked:true` 和 `image_reviewer`，后者等于该预检的 `model`。`reviewer` 写实际评议模型或复核角色。脚本能核对引用关系，人或具备能力的模型仍需核对文字是否符合画面。
- 领导版必交 `management.html` 和可编辑 `management.md`。先给结论，最多三条要点，给出建议、依据、影响假设、验证方式和一项优先补证。观察相同但无决策价值的细节留在附件。没有足够证据时以暂缓决策和最小补证为结论。
- `details.html` 保留各方实际名称、路径、证据、限制和取舍。`matrix.csv` 按功能对齐，`gaps.csv` 交回 A，`report.json` 用于复用，`manifest.json`、`SHA256SUMS` 便于固定输入和校验。复测时列出身份、状态、所需起点、终态与安全停止位置。补证后重新选择修订，旧报告保留。
- 交付前打开领导版、从每条结论点到对应证据行，核对明细与双方原图、输入版本及授权可见性。检查窄屏和打印预览。若项目要求可编辑 PPTX，另按项目交付；脚本自带 HTML 与 Markdown 不自动产生演示稿。
