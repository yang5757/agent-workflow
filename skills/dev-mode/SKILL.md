---
name: dev-mode
description: 根据开发目标选择功能、排错、重构、性能或分阶段交付流程，适用于新项目、已有项目的实质变更和跨会话接手。
---

# 开发调度

所有链接相对当前文件。打开项目根目录的 [.agents/workflow.yaml](../../workflow.yaml)，只读相关配置。项目规则与实际代码冲突时核实并指出，权限以用户授权和当前工具限制为准。

## 确定范围

1. 读任务涉及的入口、调用方、测试与局部规范。需要背景时查 [项目](../../memory/project.md)、[架构](../../memory/architecture.md)、[决策](../../memory/decisions.md) 或 [经验](../../memory/lessons.md)。不要无差别读取历史记录。
2. 区分已存在的改动与本次范围。明确可观察结果、不能破坏的行为、验证入口。能通过本地检查确认的事实自行查证，只有影响产品选择、授权或不可恢复数据的未决问题才需要人决定。
3. 只读任务保持只读。细小且可逆的修改可直接做并运行针对性检查。一般开发任务选择下表一个主要流程。涉及共享接口、持久化、权限或多个子系统时，先按 [设计](../dev-architect/SKILL.md) 澄清边界，分段验证。

## 按需选择

| 任务 | 读取 |
|---|---|
| 理解代码、评估方案、判断原因 | [调查](playbooks/investigation.md) |
| 从零开始、新增或改变行为、验证原型 | [功能开发](playbooks/feature.md) |
| 修复异常、回归、偶现问题 | [排错](playbooks/bug-fix.md) |
| 保持行为的整理与 API 迁移 | [重构](playbooks/refactoring.md) |
| 卡顿、吞吐、内存、采样分析 | [性能](playbooks/performance.md) |
| 多阶段迁移、长时间自主执行 | [分阶段执行](playbooks/phases.md)，每阶段再选主流程 |
| 暂停、恢复、更换 Agent | [交接](../dev-handoff/SKILL.md) |
| 独立审查、验证声明或复盘 | [审查](../dev-review/SKILL.md)、[验证](../dev-verify/SKILL.md) 或 [复盘](../dev-reflect/SKILL.md) |

## 实施与交付

- 复杂度上升或要增加抽象时，用 [工程原则](principles.md) 检查方案。行为可低成本自动验证时用 [测试先行](../dev-tdd/SKILL.md)。`test_first: preferred` 时优先先写测试，有障碍时说明替代验证。
- 非简单变更完成前执行 [审查](../dev-review/SKILL.md) 和 [验证](../dev-verify/SKILL.md)。修订后重跑相关检查。若发现可复用的纠正，按 [复盘](../dev-reflect/SKILL.md) 处理。
- 对用户说明实际行为变化、涉及范围、验证命令与结果、未验证项和剩余风险。问题调查只报告结论、证据和不确定性。
