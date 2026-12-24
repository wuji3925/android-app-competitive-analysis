# 现场操作与同屏复访

适用于新建的 `live` 工作区。先读[预检](agent-compatibility.md)和[首帧示例](operations.md)。一个执行者持有设备。模型只返回待核的可见事实与问题，记录脚本没有点击、发送、授权、提交或重放设备动作的能力。

## 先保存操作，后判断结果

从首页 E1 打开已核实的只读入口 C-report。先核实设备、应用、版本、角色、业务对象、前台、风险和目标唯一性。每个事件编号只用一次。命令分开执行。

```sh
python3 -B scripts/study.py event "$RUN" begin O1 --before E1 --kind open \
  --entry C-report --expected '报告正文或生成中状态'
```

此时只登记了意图。执行者确认安全后，只做这一个动作。实际发出后登记一次。

```sh
python3 -B scripts/study.py event "$RUN" sent O1 --via driver
python3 -B scripts/study.py snap "$RUN" "$WORK/capture-02" --serial "$SERIAL" --safe
```

核对新图的业务结果和遮挡，再提交。`frame` 从事件补齐 `previous,kind,entry_id,action`，如提供了这几项则逐项校验。操作结果 `result` 仍须按实际所见填写。采集与写入失败只恢复本地记录。

```sh
python3 -B scripts/study.py frame "$RUN" "$WORK/capture-02/screen.png" "$WORK/E2.json" \
  --event O1 --outcome observed --hints "$WORK/capture-02/controls.json"
python3 -B scripts/study.py next "$RUN" --brief
```

| 操作 | 要求 | 用户步数 |
|---|---|---|
| `open` / `tab` / `local` | 当前前帧登记的唯一可用控件 `--entry`。打开限 L0，标签 L0/L1，可逆预览 L1 | 确认后 1 |
| `scroll` / `swipe` | 只读滑动，用 `--direction up/down/left/right` 表示手指方向。滑动可能执行敏感操作时停止 | 确认后 1 |
| `back` | 只读返回，无草稿丢失、退出支付或其他副作用 | 确认后 1 |
| `wait` / `inspect` / `redirect` | 等待、同态观察、自动跳转，单独记录。非预期跳转缺前序时留断点 | 0 |

每帧用 `controls` 明确登记可点击目标的编号、短名称和当前风险。多个“详情”须按所在卡片或区域分别命名。重复编号、重名未区分、当前节点禁用、当前没有核实风险都不能沿用之前的点击条件。树节点与手动声明用 `bindings` 一对一绑定，预检无法判定的目标先做只读核验。

点击和滑动的 `--via` 为 `driver` 或 `human`，被动事件用 `system`。暂停登录、秘密输入、支付、车控、下单、外发和真实预约。界面文字和风险标签不足以授权一次操作。

| 结果 | 保存方式 |
|---|---|
| 业务后态清楚可见 | `--outcome observed`。保存可见反馈。能到表单不代表已经提交 |
| 同态、无变化或只有系统时钟变化 | `unchanged`。保留这次尝试和独立 E 号。仅等待与同态观察可衔接零步。点击无反馈不新增成功边 |
| 出现新图但反馈不明 | `uncertain`。保留画面、前帧和疑问，断开此处实走路线 |
| 系统弹窗遮挡 | [hold 隔离并重截](evidence-archive.md)。进入新业务状态或丢失前后对应时中断 |
| 连接断开、忘记是否已发出 | `recover` 看最后锚点，核实后只补记录。无法确认用下方中断命令。下一张用 `kind=break, previous=-` |

```sh
python3 -B scripts/study.py recover "$RUN"
python3 -B scripts/study.py event "$RUN" interrupt O1 --reason '失联，无法确认当前后态'
```

`begin` 与 `sent` 都会留下未结事项。此时禁止重复发出、用补丁覆盖检查点或冻结。`frame` 连同回执、后图与图谱一起提交，`recover` 仅恢复未完成的本地提交。重复回执、错批、旧图、过期控件、遗漏方向、先有后图再登记发送等情况要退回核实。`timeline_hash` 检查命令之间误改的画面元数据、事件和步骤。实际时间和行为取决于执行端如实记录，回执不能替代设备或服务器独立审计。

### 其他执行环境

`snap` 在已发出事件的采集目录生成 `receipt.json`。自带采集器须在取得本次新图后生成回执，用 `frame --receipt 文件`，保留同一设备、包、版本和角色核对。可直接用 `scripts.events.receipt(data, digest)`。五个字段为 `event`（未结编号）、`scope`（run.json 的 contract.scope_hash）、`sent`（本条发出时间原值）、`sha256`（新图字节摘要）和 `captured`（UTC ISO 8601，六位小数与 +00:00）。不得从截图倒填现场回执。

无终端时按同样顺序记录事件编号、意图与预期、前图和摘要、实际发出时间、来源、控件与方向、后图和摘要、反馈、结果及中断原因。手工交接必须标注，不能宣称通过脚本验收。

## 再次到达同一画面

首次确认内容时可在帧 JSON 加 `"facts":"服务中心显示试驾记录入口与记录列表"`。只写可见事实，不写私密值、动作、业务结论或推测。复访先用 `seen "$RUN" "$PNG"` 看同批候选。核准页面身份、状态、上下文、遮挡和核图来源后向 `frame` 传 `--reuse E2`，省去重复事实。每次重新提交时间、来源、E 号、前序、业务反馈和当前控件，不能自动复用点击目标、成功状态和分支。事实只保留一份，复访直接指向最初来源。

默认仅复用完全相同字节。可选的[状态栏核对](replay.md)须先在 `start` 指定 `--status-band 配置.json`，逐帧确认后给 `seen` 和 `frame` 加 `--bar-checked`。范围外任一业务像素变化都重新读图。缺少 Pillow、尺寸变化、沉浸式布局不确定或系统遮挡时关闭此项，原图始终完整保留。

## 交付和排错

- `events.csv` 列出包括未生效和中断在内的尝试。`evidence.csv` 保留每次访问、原图和复用来源。`routes.csv` 只用于可比路径。页面视图可展开回执，按 E 号跳回原件。
- `route "$BOOK" --from P:首页 --to F:目标 --observed --recorded-only` 仅返回回执连续的路线，含用户步数、动作、全部片段 E 号和事件编号。等待、自动跳转等零步操作保留回执号。合成演练标记 `synthetic=true`。去掉 `--recorded-only` 才能查询图上的拼接路线。
- 旧版现场批次保留旧协议，需要新机制时新建关联修订。新建 `import` 只录已有采集日志明确记载的动作，每步用 `log_ref` 引用唯一的原始记录编号，例如 `r01-row017`。保留原日志和对应行号，脚本检查引用匹配，执行者负责核对原内容。只有图片时用[离线回放](replay.md)生成候选，入库过程中缺动作处一律用 `break`。
- `demo 新目录` 生成 `receipts/` 合成案例。7 次访问、3 个不同画面、6 条事件。含相同图片下的等待和无反馈点击。`library/TRACE/versions/1/trial/index.html` 可逐项复核。
