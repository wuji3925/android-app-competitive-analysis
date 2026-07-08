# Android App Competitive Analysis

这是一个用于 **Android App 真机竞品体验分析** 的 Codex Skill。它帮助 Codex 连接并操控 Android 真机或模拟器，通过 ADB、截图、UI dump、录屏和结构化走查，把 App 体验沉淀为可复用的功能清单、竞品对比、体验诊断和优化建议。

## 适用场景

适合用于：

- 跑一遍某个 Android App 的核心功能和信息架构。
- 对多个竞品 App 做横向体验对比。
- 沉淀功能清单、页面路径、截图索引和 UI dump 证据。
- 输出有证据支撑的 UX 问题、亮点和优化建议。
- 对汽车、电商、内容社区、本地生活、出行、金融、工具效率、企业 SaaS 等不同类型 App 做专项分析。

这套 Skill 的默认能力是通用 App 体验分析；行业专项能力通过 `references/industry-profiles.md` 按需补充。

## 核心原则

1. **证据优先**：所有关键判断都要区分“已实测 / 系统证据 / 强推断 / 待验证 / 未覆盖”。
2. **覆盖系统化**：先做全局入口扫描，再深挖核心任务流程。
3. **分类可复用**：同一批竞品使用稳定字段和分类，方便后续横向对比。
4. **建议可落地**：优化建议必须落到具体页面、路径、交互、文案、状态或流程规则。
5. **隐私与安全克制**：不提交支付、下单、真实服务请求、金融交易、车控指令、医疗政务申请等高风险动作。

## 目录结构

```text
android-app-competitive-analysis/
  SKILL.md
  agents/
    openai.yaml
  references/
    industry-profiles.md
```

- `SKILL.md`：通用 Android App 竞品分析主流程。
- `references/industry-profiles.md`：行业画像扩展，包括电商、内容社区、本地生活、出行、金融、医疗/教育/政务、企业/SaaS、汽车/车主服务等。
- `agents/openai.yaml`：Codex UI 展示信息和默认提示。

## 安装

将仓库放到 Codex skills 目录：

```bash
cd ~/.codex/skills
git clone https://github.com/wuji3925/android-app-competitive-analysis.git
```

如果本地已经存在该目录：

```bash
cd ~/.codex/skills/android-app-competitive-analysis
git pull
```

## 使用方式

在 Codex 中可以直接描述任务，例如：

```text
使用 android-app-competitive-analysis，连接安卓手机分析这个 App，输出功能清单、截图证据和优化建议。
```

或显式调用：

```text
Use $android-app-competitive-analysis to analyze this Android app on a connected phone and produce an evidence-backed competitive review.
```

## 典型产物

- App 基本信息：包名、版本、设备、系统、账号/角色状态、测试边界。
- 信息架构和全量功能地图。
- 核心流程走查记录。
- 截图与 UI dump 证据目录。
- 功能清单。
- 单 App 深度体验分析。
- 多 App 横向对比。
- 体验问题、亮点、机会点和优化建议。

## 维护约定

- `SKILL.md` 保持通用主流程，不把行业细节堆进主文档。
- 行业专项观察点优先更新到 `references/industry-profiles.md`。
- 每次更新后运行 Skill 校验：

```bash
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py ~/.codex/skills/android-app-competitive-analysis
```

- 本项目后续所有针对该 Skill 的优化，都需要同步提交并推送到 GitHub。
