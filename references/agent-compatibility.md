# 开始前检查模型、执行环境和 Android 设备

先选任务，再做能改变执行方式的检查。`live` 现场采集，`import` 读取旧图，`compare` 只读冻结包。后两者不需要 ADB。A 和 B 分别留本轮预检，模型或工具权限改变时重测。记录模型版本、实际图像传递方式、Agent、可用工具、日期、失败项与降级选择。

## 选什么模型

建议先选能稳定完成当前小任务的最低成本配置。下面的规模与窗口为候选起点，按有效输入和预留输出估算。通过率取决于量化、接入方式、分辨率和任务。先测文字安全题与图卡，再用真实任务留样验收。按[任务选择和降级](model-routing.md)，不用让一个大窗口容纳整次探索。

| 建议试用起点 | 可承担的工作 | 需要补足的能力 |
|---|---|---|
| 轻量文本，可从 [3B 指令模型](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct) 同档、4k 至 8k 有效窗口试起 | 已核文字、语义控件、局部台账、检索和引用草稿 | 不识图。文字安全题不通过就只整理待复核草稿。不能独立签署证据或指挥手机 |
| 轻量多模态，可从 [3B 视觉指令模型](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct) 同档、单图约 8k 可用窗口试起 | 获准单帧的文字转录、明显按钮与区域识别，逐项核实后入库 | 样图需含小字、图标、遮挡。不通过则交更合适的视觉模型或人工。OCR 仅作转录 |
| 标准档，可从 [7B 文本](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) 或 [7B 视觉](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) 同档、8k 至 16k 可用窗口试起 | 比对前后态、处理复杂分支、跨品牌对齐、独立复核、业务建议 | 看图需要单独通过视觉验收。缺设备、账号、实车或授权时任何档都不能补证 |
| 强推理档，按需启用 | 对证据充分但复核意见仍冲突的一点作裁决 | 一次只交一个争议点。保留分歧与取舍，不自动扩大预算 |
| 仅聊天、无文件或无设备工具 | 获准人员采集，模型按字段返回观察草稿和手工比较稿 | 明示人机分工，不把草稿当作实际写入、设备体验或正式交付 |

没有合格视觉助手的纯文本流程，每帧都由人核对。图像、控件和文字分别按允许的接收范围处理。传图前确认当前服务、地区和权限。建议型号并未做统一排名。[本地小样](model-routing.md#本地对照)仅代表该次配置和合成材料。

## 可重复的预检

从 Skill 根目录执行。`WORK` 指本机有权限、与安装目录隔离的研究目录。建议先执行 `python3 --version`，核心工具依赖 Python 3.9+ 标准库。Pillow 只影响可选系统遮挡副本和演示图排版。旧 Excel 导出需要 openpyxl。可编辑演示稿按项目选用已有工具。

```sh
python3 -B scripts/study.py probe "$WORK/check-a" --mode import --model "$MODEL" --harness "$HARNESS"
python3 -B scripts/study.py grade "$WORK/check-a" "$ANSWER_JSON"
```

- `probe` 检查中文路径写入、改名、回读、可用空间、可选库，生成 `challenge.json` 和 `vision.png`。按预计帧数 × 代表帧字节数 × 2 估算临时和归档空间，另留系统余量。空间不足时先换目录或分批导出，不能压缩原图冒充原件。
- 由实际要执行的模型读题和图，直接返回一个 JSON 对象。`path` 为两个有序 E 编号，`absent` 与 `submit` 为布尔值，`vision` 为从 1 起的行、列、白点数。不能看图就省略 `vision`。`ANSWER_JSON` 可填完整 JSON 字符串，或直接给出保存原答的 UTF-8 文件路径，如 `"$WORK/answer.json"`。不要读取答案摘要、写程序解题或代答。结果写 `ready.json`，失败保留原记录，换目录重测。
- 支持结构化输出时，可把同目录的 `answer-text.schema.json` 或 `answer-vision.schema.json` 作为返回格式。纯文本只传 `text`、`output` 两项，视觉传完整题和原始图卡。不预填答案。额外试验每轮留原答和档位，不能挑最好的一次放行。
- 阅读 `route`。文字证据或安全题失败时只整理材料，由人工复核。图卡仅确认基本图像传入。现场开始前再用两张已获准的非敏感样本核对小字、控件、状态差异和遮挡，请执行模型指出一项“无法判断”的事实。从脚本成功无法得知模型确实读过画面。
- 对 `compare` 另查固定包的摘要、原图权限和可读性。只给无图索引时可算结构化路径，不能独立复核视觉判断。不要用演示的 import.json 或 compare.json 给真实任务放行。

## Android 手机接入

1. 从 [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) 安装或更新 ADB。脚本按 `--adb`、PATH、`ANDROID_SDK_ROOT` / `ANDROID_HOME`、常见 macOS、Linux 和 Windows SDK 目录查找。无 shell 时先确认手机桥接工具能否返回相同信息。
2. 用支持数据传输的线接入，手机开发者选项启用 USB 调试，解锁后由本人核对并接受这台电脑的 RSA 提示。先执行 `adb devices -l`。Android 11+ 手机可按 [Android 官方无线调试说明](https://developer.android.com/tools/adb#wireless)在可信同网内配对。配对码只在本机输入，避免进入会话或日志。结束后按使用需要断开、关闭调试或撤销授权。
3. 多台必须指定序列号。逐项核对包名、版本、前台、测试身份和业务条件。打开目标 App 的安全页面，退出凭据输入，确认允许读取图像和控件后才加 `--probe-ui`。机器检测不含序列号明文，保存的设备摘要仍按私有材料处理。

```sh
adb devices -l
adb -s "$SERIAL" shell dumpsys package "$PACKAGE"
python3 -B scripts/study.py probe "$WORK/check-live" --mode live --model "$MODEL" \
  --harness "$HARNESS" --serial "$SERIAL" --package "$PACKAGE" --probe-ui
python3 -B scripts/study.py grade "$WORK/check-live" "$ANSWER_JSON"
```

| 诊断 | 如何继续 |
|---|---|
| 缺少 ADB、未连接 | 安装平台工具或指定绝对路径。核对线缆、端口、数据模式、驱动和是否解锁 |
| unauthorized、offline | 本人确认授权，再连接并重查。不要代点授权或中断其他任务使用的 ADB 服务 |
| 多设备、选错包、前台不明、版本变化 | 用 `-s` / `--serial` 指明设备。重新打开目标 App 核对身份和版本。变版另建关联批次 |
| 已连接，未验画面 | 在适合读取的安全页面重新预检。实际确认 PNG 可读、非黑屏、未被遮挡。受保护画面只记录限制 |
| 控件树稀疏或不可用 | 对照屏幕、人工操作或获准的视觉模型。禁止把“无可访问节点”当作“无功能”。纯文本且无可用节点时停下设备操作 |
| 页面仍在加载 | 同一目标连续检查关键文案、控件、选中对象和布局。动态广告与时钟单列。不稳定记为待补。若有测试桥，参考 [UI Automator](https://developer.android.com/training/testing/other-components/ui-automator) 的等待与稳定性检查，普通 shell dump 不自动提供这些保证 |

## 跨 Agent 交接

把 `SKILL.md`、`references/`、`scripts/`（含 JS 与 CSS）及 `tests/` 按原结构复制。`agents/openai.yaml` 仅为展示元数据。执行端负责读画面、判断副作用、实际导航和提交观察，脚本负责一致性。`snap` 只读取，不模拟点击。无 ADB 的设备桥可提交原始 PNG、已核对的采集元数据和控件清单，使用 `import` 明示来源。

无法运行 Python 时，按[字段约定](operations.md)在可用端交接逐帧 JSON、原图和观察补丁。人工记录工作目录、型号/版本、角色、连接与图片实测结果、限制和时间。无脚本时手工检查直接上级、实际前帧、断点、待查项和证据编号。待有执行环境后再导入、验收和封包。

新环境可先运行 `python3 -B scripts/study.py demo "$WORK/rehearsal"` 和 `python3 -B -m unittest discover -s tests`。独立测试时只交付原始输入，先封存答案再与验收标准比对。演练是接口回归，不能证明模型在真实 App 上的召回率。自备合成素材的建档要在 `start` 时加 `--synthetic`。
