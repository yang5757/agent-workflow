# Agent Workflow

一套随项目分发的 AI 开发规范。每个项目独立保存规则、任务流程、技能与交接记录。安装器仅依赖 Python 3.10+ 标准库，支持新建空目录和已有项目，无需联网、管理员权限或 Git。安装后阅读规范不需要 Python，也不依赖本仓库。

## 主控与内置技能

[poteto-mode](skills/poteto-mode/SKILL.md) 根据目标选择 [16 种任务流程](skills/poteto-mode/references/task-routing.md)，按需读取 [20 条工程原则](skills/poteto-mode/principles/index.md)，跟踪步骤、验收与交接。13 个主控及专项技能外，保留 `dev-mode` 兼容旧调用，并附带独立的显式学习技能 [teach](skills/teach/SKILL.md)（仅在用户显式调用 `/teach` 或点名时触发，不接入 `poteto-mode` 路由）。原有 6 个流程路径和原则索引都能继续访问。

- 日常开发直接提出需求。指定“用 poteto-mode 严格模式修复这个问题，先复现再验证”可为单次任务提高检查强度。
- 只要计划时说明“先给迁移计划，不改文件”。接手时可说“核对交接记录与当前代码，继续上次未完成的步骤”。
- 从 Git 克隆后可直接用源码安装。便携包不进入 Git，先在源码根目录执行 `python build.py` 即可生成。

## 从项目目录导入

在**目标项目根目录**打开终端。已有 Git 仓库建议先查看 `git status --short`，便于区分原来的工作。假设工作流源码放在 `D:\code\agent-workflow`，可使用下列命令。

```powershell
$wf = 'D:\code\agent-workflow\workflow.py'
python "$wf" init . --dry-run
python "$wf" init .
python "$wf" check .
```

已设置 `$wf` 后执行 `init .` 即可安装。使用便携包时将 `$wf` 指向 `dist\agent-workflow.pyz`。也可以在工作流源码根目录执行 `python workflow.py init "D:\code\my-project"`。目标目录需要已存在。macOS 和 Linux 可使用 `python3 /path/to/agent-workflow.pyz init .`。

1. 在项目根目录新开对话。可先让 Agent 做一次只读检查。
   > 读取 AGENTS.md 和项目工作流，找出本项目的启动、测试和构建命令，说明依据。不要修改文件。
2. 把确认过的命令写到 [项目配置](project/workflow.yaml) 对应字段，也可留空让 Agent 自行核实。空项目在确定技术栈后再补。命令不应包含凭据。配置由 Agent 阅读，安装器不执行项目代码，也不解析自定义 YAML 的语义。
3. 正常提出开发需求。例如“修复购物车九折仍显示原价的问题，并验证取整行为”。换 Agent 时先让前一个执行“为当前任务写交接记录”，再让新的执行“根据交接记录核实状态并继续”。
4. 团队协作时检查 `git status --short --untracked-files=all`，确保 `AGENTS.md` 与 `.agents/` 未被忽略。检查内容后再自行提交。不要将密钥、私有对话、原始日志或客户数据写进共享记录。

## 运行方式

- Codex 与 DeepSeek Harness 可共用根目录的 `AGENTS.md` 和 `.agents/skills/<name>/SKILL.md`。从实际项目根目录打开工作区。DeepSeek Harness 按最近的 Git 根查找项目技能，无 Git 时以当前目录为准。
- 原生技能发现和模型实际遵循指令是两个环节。自定义运行环境可能禁用本地发现，也可能有同名技能或其他规则覆盖本项目。检查会话中的技能来源，必要时明确指定路径。
- 其他能读文件的 Agent 可在会话开头使用下面的提示。若平台有自己的指令文件，可在其中引用项目入口。无需为每个平台复制技能正文。
  > 先读项目根目录 AGENTS.md。处理开发任务时依据 .agents/skills/poteto-mode/SKILL.md 选择流程。没有技能调度工具就按相对路径读文件，用当前环境可用的工具完成并报告验证范围。
- 本项目不写入或禁用全局规则。权限控制、自动触发、并发调度和后台运行由各自平台提供。没有授权的外部操作不能仅凭项目指令执行。

参见 [Codex 项目指令](https://developers.openai.com/codex/guides/agents-md/)、[Codex Skills](https://developers.openai.com/codex/skills/)、[DSH 项目指令](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/context/agent-instructions/README.md) 和 [DSH Skills](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md)。

## 配置主控

在目标项目 `.agents/workflow.yaml` 设置 controller.mode。只改需要的字段，具体见 [等级和旧版映射](skills/poteto-mode/references/execution-levels.md)。

| 模式 | 适合场景 | 执行要求 |
|---|---|---|
| lite | 低风险小改动 | 短路径和针对性检查，仍保留高风险约束 |
| standard | 默认日常开发 | 按 L0 至 L4 风险等级选择清单、设计和审查 |
| strict | 迁移、疑难缺陷、严格交付 | 展开适用步骤、保留跳过原因、非简单代码深审、复核验收 |

`controller.entry: manual` 表示仅在明确调用时进入。默认 `automatic` 由项目 AGENTS.md 引导。若安装时已有 `schema: 1` 配置，升级不改写它。旧版 `workflow.review`、`workflow.delegation`、`workflow.learning` 继续有效，缺省使用 standard。

[分工协议](skills/poteto-mode/references/delegation.md) 区分主控、实施、审查和验证。仅在平台和授权允许时委托。没有子 Agent 时顺序执行、披露单人复查。没有可用的浏览器或后台机制时保留证据缺口。流程由 Agent 根据 Markdown 执行，不保证模型一定遵循，也不会安装系统级 Hooks。

## 项目可以修改哪些文件

| 安装后的位置 | 归属和更新行为 |
|---|---|
| `AGENTS.md` | 安装时保留原文并追加标记段。项目约定写在 `agent-workflow:begin` 与 `agent-workflow:end` 标记之外。采用 UTF-8，兼容 BOM 和 CRLF |
| `.agents/skills/poteto-mode/`、`.agents/skills/dev-*/` 与 `.agents/skills/teach/` | 由 [通用技能](skills) 中列出的文件管理。自定义技能请用不同名字新建同级目录 |
| `.agents/workflow.yaml` | 项目选项与命令。默认按需审查、按需测试先行、只建议经验沉淀 |
| `.agents/memory/` | 项目背景、架构、决策和经验，优先链接已有文档 |
| `.agents/tasks/` | 跨会话任务及交接记录。多人开发按任务或分支分段 |
| `.agents/checkpoints/`、`.agents/audit/` | 仅在需要时按任务创建，安装器不接管这些记录。共享前检查内容，临时记录默认不提交 |
| `.agents/workflow.lock.json` | 安装器生成的版本号与通用文件摘要。随项目保留，不手工修改 |

配置、记忆和交接记录仅在文件缺失时提供空白模板。升级不合并这些文件的内容。如需新字段，比较 [project/](project) 中的新版样例，按需补充。

### 查看决策记录

在已安装的项目根目录运行以下命令，将 `cart-fix` 替换为已有任务 ID。审计脚本只验证日志格式，证据要在实际产物上复核。没有 Python 时按 [记录规范](skills/dev-audit/SKILL.md) 手工填写。

```powershell
python .agents/skills/dev-audit/scripts/audit.py validate cart-fix
python .agents/skills/dev-audit/scripts/audit.py summary cart-fix
```

## 检查和升级

将 `$wf` 指向新版安装器。每个项目单独升级，未执行升级的项目保持自己的版本。

```powershell
python "$wf" --version
python "$wf" check .
python "$wf" update . --dry-run
python "$wf" update .
python "$wf" check .
```

| 命令 | 行为 |
|---|---|
| `init` | 首次安装。重复执行且内容一致时无写入。已安装且有待同步文件时提示使用 update |
| `check` | 只读比较当前安装包与项目。检查模板链接、入口段、通用文件和项目文件是否存在。不会检查项目测试是否通过 |
| `update` | 预检全部路径和冲突后，更新无冲突的通用内容、补回缺失文件、最后写清单。拒绝降级 |
| `--dry-run` | 预览新增和变更文件，不写入 |

退出码 0 表示成功，1 表示 check 发现待同步项，2 表示冲突、输入错误或无法执行。使用与已安装版本相同的包可单独检查本地完整性。版本号相同也会比较内容。

### 处理冲突

- 同名文件、修改过的通用内容或损坏的入口标记会阻止写入。先保存差异。把项目专属要求迁至管理段外或独立技能，然后将冲突文件恢复到已安装版本或与新版一致，再预览升级。
- 新版移除的通用文件由维护者确认后手动移出原路径。工具不会根据旧清单删除项目文件。缺失的记忆文件只能补模板，原有记录需从备份或 Git 恢复。
- 安装目标中的符号链接或目录联接会被拒绝。避免并发执行安装或升级。逐文件原子替换，常规写入失败时尝试回滚文件，可能保留空目录。中途断电后请核对差异并重新检查。

## 独立维护与发布

本目录是独立 Git 仓库。项目内的技能和文档没有回指这里的绝对路径。

| 源文件 | 用途 |
|---|---|
| [entry.md](entry.md) | 根目录 AGENTS.md 的通用段落 |
| [主控](skills/poteto-mode/SKILL.md) 与 [旧版入口](skills/dev-mode/SKILL.md) | 任务分级、调度、授权边界与完成判定 |
| [How](skills/dev-how/SKILL.md)、[Why](skills/dev-why/SKILL.md)、[定制流程](skills/dev-figure-it-out/SKILL.md) | 追踪调用链、调查历史动机和设计复杂任务 |
| [深审](skills/dev-interrogate/SKILL.md)、[精简](skills/dev-deslop/SKILL.md)、[审计](skills/dev-audit/SKILL.md) | 反例复核、清理本次差异和结构化记录 |
| [设计](skills/dev-architect/SKILL.md)、[测试先行](skills/dev-tdd/SKILL.md)、[审查](skills/dev-review/SKILL.md)、[验证](skills/dev-verify/SKILL.md) | 实现前后的可执行检查 |
| [复盘](skills/dev-reflect/SKILL.md)、[交接](skills/dev-handoff/SKILL.md) | 经验去重与跨会话恢复 |
| [教学](skills/teach/SKILL.md) | 独立显式技能，引导多会话学习、测验与进度记录（不接入 `poteto-mode` 路由） |
| [project/](project) | 项目可编辑文件的首次安装模板 |
| [workflow.py](workflow.py)、[build.py](build.py) | 安装逻辑与便携包构建 |

修改通用内容后更新 [VERSION](VERSION) 的三段数字，运行以下命令。技能名称使用小写英文、数字和短横线。技能目录与 name 一致，元数据开头依次为 name 和 description。模板里的链接以安装后的目录结构为准。发布包收集 skills 和 project 下的 Markdown 与 YAML、技能 scripts 下的 `.py`/`.mjs`、references 下的 `.tsv`、assets 下的 `.js`/`.css`，以及入口、版本和安装器。另见 [行为验证样例](tests/scenarios.md)。

```powershell
python -m unittest discover -s tests -v
python build.py
python dist/agent-workflow.pyz --version
```

构建产物为 `dist/agent-workflow.pyz`，可独立拷贝。安装器是本地工具，不会自动提交、上传、更新其他仓库或修改 Agent 的用户级设置。

流程设计参考了 [pstack](https://github.com/cursor/plugins/tree/main/pstack) 的任务分流、根因验证与分阶段执行理念。这里使用独立编写的中文规则和 Python 安装器，运行时不依赖 Cursor 插件。
