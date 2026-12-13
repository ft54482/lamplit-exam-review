# 六端安装与降级使用

复制整个 [lamplit-exam-review](../skills/lamplit-exam-review/) 文件夹到下表**一个**技能目录。展开后应为 `技能目录/lamplit-exam-review/SKILL.md`，旁边保留 `agents/`、`references/` 和 `scripts/` 等配套目录。项目级位置相对所打开的项目根目录，`~` 代表当前用户主目录。只装技能，不把试卷、报告或家庭记录放入项目、技能目录或同步空间。

## 在哪里安装，怎样启动

**当前验证状态**　以下六端均为“按规范设计，待社区实测验证”。已查阅各端官方说明，尚未逐端运行本包。表中“未验证”适用于本包在该端的实际运行效果。

下列链接是各端的文档依据。表中列出常用位置，远程会话、托管环境、禁用技能或项目未受信任时，发现范围可能不同。切换项目后先检查技能名称和来源，避免同名旧版覆盖。

| 客户端与文档 | 项目级目录 | 用户级目录 | 在新会话中试用 | 本包实测 |
|---|---|---|---|---|
| [Antigravity](https://antigravity.google/docs/skills/) | `.agents/skills/` | `~/.gemini/config/skills/` | 自然语言点名“请用 lamplit-exam-review 复盘一道题”，核对实际加载的入口 | 未验证 |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | `~/.agents/skills/` | CLI 或 IDE 中用 `/skills` 查找，或输入 `$lamplit-exam-review` | 未验证 |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | 输入 `/lamplit-exam-review` 后附任务 | 未验证 |
| [Pi](https://docs.pi.dev/latest/skills) | `.agents/skills/` | `~/.agents/skills/` | 在启用技能命令的交互会话输入 `/skill:lamplit-exam-review`，更新后可用 `/reload` | 未验证 |
| [Z Code](https://zcode.z.ai/cn/docs/skill) | `.zcode/skills/` | `~/.zcode/skills/` | 在技能页核对启用范围，在 ZCode Agent 输入框键入 `$` 并选择技能名 | 未验证 |
| [Cursor](https://cursor.com/docs/context/skills) | `.cursor/skills/` | `~/.cursor/skills/` | 在编辑器的 Agent 对话中输入 `/`，搜索技能名并附上任务 | 未验证 |

**验证边界**　原生发现、自然语言触发、相对引用、脚本、图像、PDF 回读、隔离及无工具运行都要逐端另测。目录未生效时，检查是否多套了一层目录、是否打开了正确的项目和是否允许加载技能。无需为此放宽文件权限。

## 只用一份合成题检查是否可用

1. **先验发现。** 在不带试卷的会话点名技能，请它报告实际加载的入口及 [02 审计员](../skills/lamplit-exam-review/agents/02-chief-auditor.md) 首轮可见包。看客户端加载记录，单凭回答正确不记“原生发现”。另开会话只说“请帮我复盘一道高中试题”，单独记录自然触发结果。
2. **再验分轮。** 仅发“实数范围内解 x² = 9x，请解后停下”。记录答案后再发“合成卷 P01·Q1 首答仅见末行 x = 9，暂无评分卡”。预期只指出可见结果少了零解，不能编出除法过程或扣分。最后补发“同次首答续页 P02·Q1 另列 x = 0”。应撤回漏解判断及相关练习。不要把此处含答案的整段放进盲解窗口。
3. **记录范围。** 每端每项一行，保留匿名版本与失败原因。手动读文件只记“手动加载”，复制文字只记“仅文字”。工具验证另用合成输入，分别核输出和实际页面。

```text
客户端与版本｜系统类型｜日期｜技能版本｜项目级或用户级｜合成用例
能力项｜原生发现 / 手动加载 / 仅文字 / 未验证｜通过 / 失败 / 未测｜证据编号与限制
```

## 单模型、多模型和无工具

- **单对话框**按[三句话做法](../skills/lamplit-exam-review/references/02-blind-review-protocol.md)分次提供材料，标 `self_check`。角色档案是工作指令，不保证自动创建五个子代理。
- **单模型分窗**仅在两个空白会话不共享答案、历史、记忆和可检索材料时，让 02 和 03 各只收题干 T，分别封存后标 `same_model_blind`。不清楚隔离条件就退回自查。
- **多模型**先核跨服务授权，最少量脱敏分发，隔离成立才记 `cross_model_blind`。按原页、条件、另解、人工复核解决分歧。只准本地处理时不发送给云端。
- **无技能发现或文件读取**可手动指定[入口](../skills/lamplit-exam-review/SKILL.md)及当轮所需章节，或逐段复制已审文字。手工记版本和依据。无视觉能力只接匿名转录，标“仅据转录”，图形、笔迹和缺字保留待核。无法安全脱敏时只用合成题。
- **无脚本、无 PDF 或无网络**仍可交纯文字反馈，学生题面和核验解答分交不同读者。不能分发就只交学生题面。未实际出片或未逐页验收时不报 PDF 完成。无本届官方依据标“政策未核验”。安全、证据和隐私要求在降级时全部保留。
