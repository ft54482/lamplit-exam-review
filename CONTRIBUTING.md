# 贡献指南 · Contributing to Lamplit Exam Review

感谢你愿意一起打磨「灯下看卷」。这套 Skill 面向正在承受巨大压力的高中生与家庭，我们在欢迎贡献的同时，**把学生隐私与学术严谨放在绝对第一位**。

## 一、不可逾越的隐私铁律（提交 Issue / PR 前必读）

1. **严禁上传任何真实学生材料**：无论是否打码，均禁止在 Issue、PR、Discussion、测试用例或日志中贴出真实考卷扫描图、学生姓名、学校名、班级、考号、座位号、真实成绩单、真实作文原句或聊天截图。
2. **所有示例与回归测试必须 100% 从零原创合成**：反馈 Bug 或建议新学科判例时，请编写极简的原创合成题（例如 `x² = 4x`）来复现问题。
3. **提交 PR 前必须运行本地测试与隐私审计**：
   ```bash
   python tests/test_suite.py
   python skills/lamplit-exam-review/scripts/privacy_audit.py scan --root . --out /tmp/lamplit_audit
   ```

## 二、我们最欢迎哪些贡献？

- **学科 Rubric 精进**：一线高中教师对九科诊断观测点、常见 AI 误判陷阱与 15 分钟平行复测题设计的补充与纠偏。
- **反向验收用例**：能抓住“AI 瞎估分、越界心理标签、单卷劝退、红黑笔混淆、跨满分画趋势线”的纯合成对抗用例。
- **六端宿主兼容性实测**：在 Antigravity、Codex、Claude Code、Pi、Z Code、Cursor、OpenCode 等宿主上的真实安装与触发验证记录（提交至 `docs/compatibility.md`）。
- **工具链体验打磨**：优化 `scripts/` 中的条带目录、隐私遮罩交互或横版 PDF 排版兼容性（坚持零重依赖、离线优先）。

## 三、沟通原则

与我们对学生一样：请对事不对人，所有修改建议尽量附带具体可复现的合成示例和理由。
