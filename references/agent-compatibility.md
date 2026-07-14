# Agent Compatibility

Use this reference when installing the skill or adapting its operations to an agent platform. The workflow is platform-neutral; only discovery, tool names, permissions, and invocation syntax differ.

## Portability Contract

An agent can execute the full workflow when it can:

1. Read `SKILL.md` and linked reference files.
2. Run shell commands on the host where ADB is installed.
3. Read and write files in the analysis workspace.
4. Inspect screenshots directly, or obtain visual observations from a human/tool.
5. Parse or search UI XML and command output.
6. Pause for login, authorization, risk confirmation, or manual device actions.

Map platform-specific tools to these abstract operations:

| Abstract operation | Typical implementation |
|---|---|
| Run command | Shell, Bash, terminal, computer tool, or MCP command tool |
| Inspect image | Native multimodal input, image viewer, or human description |
| Read/write files | Filesystem tools or IDE workspace tools |
| Ask for intervention | Agent question/prompt mechanism |
| Control Android | ADB shell commands, screen mirroring, or authorized device-control MCP |

If an agent cannot perform an operation, switch to Level B human-assisted execution. Ask the user for the smallest missing artifact or action, continue from returned evidence, and label the handoff in the test record.

## Codex

Install as a personal skill:

```bash
git clone https://github.com/wuji3925/android-app-competitive-analysis.git \
  ~/.codex/skills/android-app-competitive-analysis
```

Invoke with `$android-app-competitive-analysis` or a request that matches its description. `agents/openai.yaml` contains optional Codex-facing display metadata; the workflow does not depend on it.

## Claude Code

Claude Code supports the same `SKILL.md` directory pattern and the Agent Skills open standard.

Install as a personal skill:

```bash
git clone https://github.com/wuji3925/android-app-competitive-analysis.git \
  ~/.claude/skills/android-app-competitive-analysis
```

Or install for one project under:

```text
<project>/.claude/skills/android-app-competitive-analysis/
```

Invoke with `/android-app-competitive-analysis` or describe a matching Android competitive-analysis task. Ensure Claude Code has permission to run the required ADB commands and access the evidence/output directories. Do not add Claude-only frontmatter to the shared `SKILL.md` unless it remains valid for other Agent Skills implementations.

## ChatGPT

Use the full Level A workflow only in a ChatGPT environment that exposes trusted shell/ADB execution, filesystem read/write, and image inspection. Load the complete skill directory through the host's supported instruction or skill mechanism so relative references remain available.

When ChatGPT has image/file input but no host shell, use Level B: the user or another tool operates ADB and supplies screenshots, recordings, UI dumps, ledgers, and command output. When only text/static material is available, use Level C. ChatGPT model access by itself does not grant control of a phone, local filesystem, or terminal.

Use multimodal reasoning for visual hierarchy, content, states, and comparisons, but keep measured facts separate from visual heuristics. Do not claim exact dimensions, contrast, timing, or accessibility compliance without measurement.

## Other Agents

Preferred integration order:

1. If the agent supports Agent Skills or `SKILL.md`, install this repository in its documented skill directory.
2. If it supports project instructions but not skill discovery, reference or include `SKILL.md` as a task-specific instruction and preserve links to `references/`.
3. If it supports tools through MCP, expose shell/filesystem/image operations through trusted MCP servers, then use this repository as the procedural layer.
4. If it is chat-only, use Level B or C: provide collected evidence to the model and request analysis using the workflow and evidence labels.

Do not assume that a model API alone can control a phone. A host runtime or tool bridge must execute ADB and return observable results.

## Adapter Checklist

- Skill directory and trigger syntax are documented for the platform.
- Relative links from `SKILL.md` to `references/` remain intact.
- Shell permissions are scoped to required ADB and workspace operations.
- Device authorization and test-account handling are completed outside the skill text.
- Screenshot/image input limits are understood; large evidence sets are processed in batches.
- The agent can distinguish command output from its own inference.
- Human-assisted steps and static-only limitations appear in the final report.
