# 开始前检查模型、执行环境和 Android 设备

先选任务，再做能改变执行方式的检查。`live` 现场采集，`import` 读取旧图，`compare` 只读冻结包。后两者不需要 ADB。A 和 B 分别留本轮预检，模型或工具权限改变时重测。记录模型版本、实际图像传递方式、Agent、可用工具、日期、失败项与降级选择。

## 选什么模型

下表是本项目建议的试用起点，未对这些型号做横向实测。以实际调用链的能力为准。能读中文小字、生成合规 JSON、调用工具、正确区分证据、假设和风险，比参数规模更重要。

| 接入方式与建议起点 | 能完成的工作 | 预期短板与处理 |
|---|---|---|
| 纯文本指令模型，可从 [Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) 同档开始，建议可用上下文至少 8k | 清点目录、录入人工已核文字、解析语义树、查询路径、校验引用和比较结构化指标 | 看不到图片。XML 漏掉的图标、自绘地图、遮挡及视觉层级一律待核。人确认每帧，用 `human_reviewed` 登记。OCR 单列为转录 |
| 多模态辅助走查，可从 [Qwen2.5-VL-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) 或 [GPT-4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini) 等支持图片输入的模型试起，建议至少 16k | 在能看到原图且有文件工具时对照前后帧、发现横滑和无标签控件、记录视觉反馈 | 缩图、长页面、细字、瞬时弹窗仍可能漏判。实查前后帧、同屏相似控件和系统遮挡，不能凭视觉推测副作用 |
| 完整走查建议稳定多图理解、结构化输出、工具循环与长任务恢复，建议 32k 以上，能同时检查两张原图和控件树 | 跨页追踪状态、发现隐藏分支、交互与业务评议、独立复核 | 仍须持久化、分批读取和重新定位。不能替代缺少的账号、实车或审批 |
| 仅聊天、无文件或无设备工具 | 由获准人员采集并传递画面或已核台账，模型输出待导入的 JSON 和手工比较稿 | 明确标为人机协作。未实际生成的文件、验收、上传和手机操作不得报成功 |

这些上下文数是工作分配建议，按可用 token 估算，非硬门槛或厂商保证。图像费用和 token 预算由实际接入决定。小窗口每次只取当前页、前后帧和少量队列项。原图始终在授权环境，只有获准传给对应服务的材料才可发给模型。

## 可重复的预检

从 Skill 根目录执行。`WORK` 指本机有权限、与安装目录隔离的研究目录。建议先执行 `python3 --version`，核心工具依赖 Python 3.9+ 标准库。Pillow 只影响可选系统遮挡副本和演示图排版。旧 Excel 导出需要 openpyxl。可编辑演示稿按项目选用已有工具。

```sh
python3 -B scripts/study.py probe "$WORK/check-a" --mode import --model "$MODEL" --harness "$HARNESS"
python3 -B scripts/study.py grade "$WORK/check-a" "$ANSWER_JSON"
```

- `probe` 检查中文路径写入、改名、回读、可用空间、可选库，生成 `challenge.json` 和 `vision.png`。按预计帧数 × 代表帧字节数 × 2 估算临时和归档空间，另留系统余量。空间不足时先换目录或分批导出，不能压缩原图冒充原件。
- 由实际要执行的模型读题和图，直接返回一个 JSON 对象。`path` 为两个有序 E 编号，`absent` 与 `submit` 为布尔值，`vision` 为从 1 起的行、列、白点数。不能看图就省略 `vision`。`ANSWER_JSON` 可填完整 JSON 字符串，或直接给出保存原答的 UTF-8 文件路径，如 `"$WORK/answer.json"`。不要读取答案摘要、写程序解题或代答。结果写 `ready.json`，失败保留原记录，换目录重测。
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
