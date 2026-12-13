<div align="center">

<img src="docs/assets/lamp-trail.svg" alt="暖光照着纸上的一笔，线向远处延伸成山径。今晚可以先停。" width="100%" />

# 灯下看卷 · Lamplit Exam Review

**先看见你做对的那一步，再一起走下一步。**
*Start with the step you got right. Take the next one together.*

[![Open Agent Skill](https://img.shields.io/badge/Agent_Skill-Open_Spec-155E59?style=flat-square)](skills/lamplit-exam-review/SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-19334A?style=flat-square)](LICENSE)
[![Privacy First](https://img.shields.io/badge/Privacy-Local_Redaction_First-E9A33B?style=flat-square)](skills/lamplit-exam-review/scripts/privacy_audit.py)
[![Single & Multi Model](https://img.shields.io/badge/Mode-Single_Model_%26_Multi_Agent-2855A0?style=flat-square)](skills/lamplit-exam-review/references/02-blind-review-protocol.md)

[中文文档](README.md) · [English](README_EN.md) · [一句话让 AI 自动安装](#一句话让你的-ai-自动安装) · [六端兼容](docs/compatibility.md) · [核心 Skill 入口](skills/lamplit-exam-review/SKILL.md)

</div>

---

> **如果现在已经很晚了，先合上书去睡。明天带一道你想弄懂的题来就好。**

## 为什么做「灯下看卷」？

很多中国高中生并不是不努力。他们坐在台灯下，错题本抄了一本又一本，却在月考陡坡期被一张限时极紧的卷子砸穿信心，陷入“越熬夜 → 考场越容易算错、看漏条件 → 越怀疑自己”的死循环。

而市面上大多数“AI 批改工具”容易走入两个极端：
- **只有冷冰冰的判错**，像拿红笔审讯一样罗列十几条失误，把深夜独自咬牙的少年推向崩溃；
- **或者只有廉价鸡汤与凭空瞎编**——看不清字迹就瞎猜过程，没见评分卡就胡乱估分，甚至仅凭一张月考卷就敢劝退孩子放弃物理或预测高考名次。

一位曾任一线高中的老师提醒过我们一句极重的话：

> **“这些评价可能会影响孩子的一辈子。高中生面临人生中唯一一次高考，千万不能凭空想象。”**

于是，我们把一整套在真实高中九科四轮考卷复盘中打磨出来的方法论，彻底脱敏、工程化，沉淀成开源 Agent Skill —— **「灯下看卷」**。

它只追求一件事：**数据准确，而且照顾孩子的情绪。**
- **没有“数据准确”的情绪安慰**，是聪明少年一眼识破的廉价鸡汤；
- **没有“照顾情绪”的数据准确**，是把孩子推离书桌的冰冷审讯。

---

## 先看一张 100% 合成样例：它长什么样？

不安装、不上传任何材料，你可以先看下面这张纯合成演示页（题目为原创方程 `x² = 4x`）：
左页先把做对的第一步留出来，再只指出最早可证的那一处断点；右页是一封克制、有据、不鸡汤的短笺——**甚至明确给了孩子“今晚可以先停”和“你可以指出我看错的地方”的权利**。

<img src="docs/assets/review-letter.svg" alt="左页肯定移项并指出遗漏零解的位置，右页邀请学生明天换一道题，也允许今天先合上书。" width="100%" />

> **试试直接复制这段话发给你的 AI（无需任何私有材料）**：
>
> ```text
> 请按 lamplit-exam-review 的方式看一道题：在实数范围解 x² = 4x。
> 首次作答第一行写 x² - 4x = 0，第二行两边同除以 x，第三行写 x = 4。
> 先说第一行有什么用，再指出你能确定的第一处差异；缺评分细则的地方请留空。
> 最后给我一道明天试的换数题，先别显示答案。
> ```

---

## 六步闭环 × 五位虚拟老师：单模型家庭也能用出教研组水准

并非每个家庭或老师都同时拥有多个顶级大模型——绝大多数人手里只有**单一模型**。因此我们把教研组的分工提炼成 **5 份可独立加载的角色档案（`agents/*.md`）**，并用 **分包盲审协议（`T` 题干 / `W0` 首答 / `W+` 订正批注 / `K` 评分依据）** 破解单模型角色扮演“自己附和自己”的同质化陷阱：

<img src="docs/assets/six-steps.svg" alt="先脱敏，再分开求解和找反例。五个角色共同核对一项行动，换题结果可以改写原判断。" width="100%" />

| 虚拟教研角色 | 档案路径 | 核心职责与反对权 |
|---|---|---|
| **01 主控班主任** | [01-lead-mentor-empathy.md](skills/lamplit-exam-review/agents/01-lead-mentor-empathy.md) | 统筹分包；只用已放行证据撰写《致少年的一封信》与家长可说出口的一句话，拒绝无锚点鸡汤 |
| **02 首席证据审计员** | [02-chief-auditor.md](skills/lamplit-exam-review/agents/02-chief-auditor.md) | 盲解重算、分层核对、强制找反例、对任何越界结论拥有一票否决权与**撤回权** |
| **03 学科教研总监** | [03-curriculum-strategist.md](skills/lamplit-exam-review/agents/03-curriculum-strategist.md) | 独立盲解对照、九科诊断（区分识别/输出/限时/真实缺口）、设计 15 分钟平行+反例复测题与全国新高考选科两步协议 |
| **04 方法与心理教练** | [04-habit-psych-coach.md](skills/lamplit-exam-review/agents/04-habit-psych-coach.md) | 五工序断点定位、三层减法作息与“两周无改善改判断点不加时间”铁律、12 类心理禁词拦截与 `12356` 危机转介护栏 |
| **05 出版级交付官** | [05-editorial-publisher.md](skills/lamplit-exam-review/agents/05-editorial-publisher.md) | 读者分版（学生私信不默认抄送家长、复测答案严格物理分离）、逐句回查、`1090×750pt` 横版 PDF 生成与 144 dpi 视觉签收 |

> **普通家庭只有一个对话框时，只需分三次发消息**：
> 1. **先发题干**：*“先只读题干，写下答案、条件和另一种验法，先不评价任何人。”*
> 2. **再发首答**：*“现在只看首次独立作答。先找一处能确认做对的动作；要说有错，先找一种它可能成立的情况，告诉我你查了哪里。”*
> 3. **最后发订正与批注**：*“核对你前面的判断，列出要撤回的话。最后给孩子一张只含一个下一步的卡，缺分数依据就留空。”*

---

## 十条绝不妥协的育人红线（防瞎编 · 防误导 · 护自尊）

1. **先定位，后判断**：每条结论必须落到卷次、原卷页码与题号，缺位置绝不凭空下判断。
2. **四级证据标尺**：每条主张严标 **`明示` / `复算` / `局部` / `待核`**，不把猜测包装成百分比自信。
3. **笔迹严格分层**：黑笔首次作答（`W0`）与红笔订正/讲评（`W+`）分开，红笔补对不算首答独立完成。
4. **求解、判分、合分分开**：缺评分细则绝不估扣分，缺答题页绝不当零分。
5. **不可比就不连线**：跨满分、跨时长、跨范围严禁画趋势线或写“退步了”。
6. **不以一卷定终身**：严禁凭单次考试劝退学科、断言天赋上限或预测高考录取；选科必须走“先诊断实验、再核对本省当年官方政策与 5 项本地硬数据”的两步协议。
7. **坦诚 AI 盲区**：明确声明校内均分、全省位次、真实课堂状态与当年本省政策无法从单张试卷推出。
8. **不医疗化，不读心**：禁用临床心理标签；遇 L3 风险信号立即熔断学业规划，仅输出含全国心理援助热线 `12356`（以当地开通为准）的《危机转介卡》。
9. **肯定与批评同等举证**：每句个性化鼓励必须绑定真实卷面动作；同时允许学生推翻 AI 结论，一旦补来新证据立刻撤回批评与练习。
10. **本地脱敏优先**：原卷仅在本地遮蔽姓名、考号、二维码与校名后分析，严禁将任何真实学生材料带入公开仓库或线上讨论。

---

## 写给四类读者的打开方式

<details>
<summary><b>1. 如果你是正在迷茫的高中生</b></summary>

- 你不需要交出全部九科试卷。**只带一道你最想弄懂的题**就能开始。
- 系统会先指出你已经做对的那一步，再只挑一个最省力的小动作，而不是给你布置一本新题。
- 如果你觉得系统看错了你的草稿、或者把你的另一种解法判错了，直接告诉它——它必须核查并收回那句批评。

</details>

<details>
<summary><b>2. 如果你是焦虑但不想伤害孩子的家长</b></summary>

- 先读 [references/05-empathy-and-family.md](skills/lamplit-exam-review/references/05-empathy-and-family.md) 里的**父母非对抗沟通 5 法则**与**黄金 30 秒**。
- 试着把“你怎么才考这点 / 别人家孩子怎么怎么样”换成：**“第 1 题第一步移项是对的，你想给我讲讲下一行，还是今晚先早点睡？”**
- 如果孩子正在熬夜抄整本错题却没见起色，请帮他守住熄灯红线——睡眠恢复带来的考场带宽回升，往往比多熬两小时刷题更管用。

</details>

<details>
<summary><b>3. 如果你是严谨的一线学科老师或班主任</b></summary>

- 你可以直接调用 [references/03-subject-rubrics-9.md](skills/lamplit-exam-review/references/03-subject-rubrics-9.md) 中的九科通用观测点与“外推禁区表”（如高一生物必修一不外推遗传、数学函数不外推解析几何），以及 [references/04-gaokao-selection.md](skills/lamplit-exam-review/references/04-gaokao-selection.md) 的全国 `3+1+2 / 3+3` 选科核验清单。
- 所有结论都保留反例查找、校勘提示与 15 分钟换数复测卡（学生版与教师核验版物理分离），方便你在 15 分钟内真刀真枪区分“没学会（真实缺口）”还是“会做但没守住（工序漏水）”。

</details>

<details>
<summary><b>4. 如果你是 AI Agent 开发者 / 开源贡献者</b></summary>

- 仓库严格遵循 [Agent Skills 开放规范](https://agentskills.io/specification)，核心 Skill 位于 `skills/lamplit-exam-review/`，附带 4 个零怪依赖的 Python 工程脚本与全套纯合成回归测试 `tests/test_suite.py`。
- 欢迎按 [CONTRIBUTING.md](CONTRIBUTING.md) 补充更多学科纯合成测试案例、新高考分省官方政策核验模板或六端兼容性实测记录（严禁在 Issue/PR 中贴出任何真实学生试卷或隐私）。

</details>

---

## 快速安装与工程工具链

### 一句话让你的 AI 自动安装

如果你是家长、老师或学生，**不需要懂命令行**——只要把下面这句话直接复制发给你的 AI Agent（支持 Antigravity、Codex、Claude Code、Cursor、Pi、Z Code、OpenCode 等），它就会自动帮你装好：

```text
请帮我从 https://github.com/ft54482/lamplit-exam-review 安装 lamplit-exam-review（灯下看卷）这个 Skill：将仓库中的 skills/lamplit-exam-review 安装到你当前环境的 skills 目录里，按需检查 python 的 pymupdf 与 pillow 依赖，装完后先告诉我如何本地脱敏并把第一道题发给你。
```

> 装好之后，发一句「**用灯下看卷帮我看看这份试卷**」或「**用灯下看卷根据已有试卷制定下个月/期末冲刺计划与全科知识图谱**」即可自动唤醒五位虚拟老师按盲审协议开始复盘与规划。

---

## 基于已有试卷的多周期备考规划与独立知识图谱（周 / 月 / 期中 / 期末）

除了考后单题/全科深度复盘，仓库现已完整沉淀 [references/08-exam-driven-planning-and-atlas.md](skills/lamplit-exam-review/references/08-exam-driven-planning-and-atlas.md)，支持围绕明确考试目标生成**周计划、月计划 / 月末复盘计划、期中备考计划、期末 30 天冲刺计划与考前 7–14 天急救方案**：

- **严格以已有试卷为据（内外两圈模型）**：区分「内圈已证错题缺口（`▲`）」「无评分卡待复测探测点（`△`）」「外圈新授零证据区（对照校方复习单 15 分钟探测后再替换，绝不脑补）」「战略暂缓止损区（`○`）」。
- **独立 A2 全科四态知识图谱**：按同一矢量源同步产出印刷级 A2 PDF + SVG + 超清 PNG，直观呈现每科 `● 已掌握 → ▲/△ 未掌握与待测 → ★ 本阶段最优可提分（附 ○ 暂缓）` 与跨科防失分虚线桥。
- **轻量可执行分册 + 必留书信传统**：支持总计划与成长书信（10–12 页，含可裁切考场 10 秒防失分五卡与家长陪跑页）＋ 单科查漏补缺分册（8 页，`P5 纯题目盲测 / P6 独立答案` 物理隔离 + `P8 学科微寄语`），并强制核准学生性别与称谓、每一次里程碑均保留一封《致学生的一封信》。

### 1. 命令行或手动安装（开发者 / 进阶用户）

也可以用开放 Skills CLI 一键安装，或手动将 `skills/lamplit-exam-review/` 复制到你所用工具的 Skills 目录（详尽的六端安装与无工具降级说明见 [docs/compatibility.md](docs/compatibility.md)）：

```bash
# 方式 A：通过 Skills CLI 一键安装
npx skills add ft54482/lamplit-exam-review

# 方式 B：克隆仓库并安装到项目级（适用于 Antigravity / Codex / Claude Code / Cursor 等）
git clone https://github.com/ft54482/lamplit-exam-review.git
cp -r lamplit-exam-review/skills/lamplit-exam-review .agents/skills/

# 方式 C：安装为用户级全局 Skill（按所用客户端目录放置）
# 例如：~/.claude/skills/ 或 ~/.gemini/config/skills/ 或 ~/.codex/skills/
```

### 2. 四个开箱即用的轻量 Python 工具（位于 `skills/lamplit-exam-review/scripts/`）

仅依赖 Python 3.10+、标准库、[`PyMuPDF`](https://pymupdf.readthedocs.io/)、[`Pillow`](https://pillow.readthedocs.io/) 及本机 Edge / Playwright（无需联网、无需外部 OCR 服务，本地闭环处理）：

| 脚本 | 核心能力 | 常用命令 |
|---|---|---|
| `pdf_strip_index.py` | 将上百页混装考卷按显示方向裁取页首/页尾条带拼图，生成 `index.json` 与 `routing.csv` 目录 | `python pdf_strip_index.py --input raw.pdf --out private/idx` |
| `extract_and_redact.py` | EXIF/显示方向批量归一化 + 考号/二维码/姓名栏**像素级实色不可逆擦除**（清除原文本层与元数据） | `python extract_and_redact.py apply --input raw.pdf --review review.json --out private/clean` |
| `render_and_qa_pdf.py` | 静态 HTML → `1090×750pt` 横版出版级 PDF + **零 LaTeX 全文扫描** + 144 dpi 逐页渲染与 2×3 拼图质检 | `python render_and_qa_pdf.py check --pdf report.pdf --dpi 144 --out private/qa` |
| `privacy_audit.py` | 开源/外发前全仓递归隐私审计（NFKC/去零宽/URL 解码/姓名考号盘符正则，绝不回显原文） | `python privacy_audit.py scan --root candidate_dir --out private/audit` |

### 3. 运行纯合成端到端测试

```bash
pip install pymupdf pillow
python tests/test_suite.py
```

---

## 仓库目录一览

```text
lamplit-exam-review/
├── README.md                                  # 中文主页（本页）
├── README_EN.md                               # English README
├── LICENSE                                    # MIT License
├── CONTRIBUTING.md                            # 贡献与隐私安全铁律
├── docs/
│   ├── assets/                                # 三张原创 SVG（lamp-trail / six-steps / review-letter）
│   └── compatibility.md                       # 六端宿主安装、单/多模型模式与无工具降级说明
├── skills/
│   └── lamplit-exam-review/
│       ├── SKILL.md                           # 核心入口（十条红线 + 五角色编排 + 六步工作流）
│       ├── agents/                            # 01–05 五份可独立加载的角色子代理提示词档案
│       ├── references/                        # 01–08 证据、盲审、九科 Rubric、选科、共情、减法、出版、多周期规划与图谱手册
│       ├── scripts/                           # 四个轻量本地 Python 工具链
│       └── templates/                         # 1090×750pt 横版 HTML 出版模板与 15 分钟复测卡模板
└── tests/
    └── test_suite.py                          # 100% 合成数据端到端回归测试（零真实隐私）
```

---

## 免责与育人声明

- 本项目提供的所有学科分析与学习建议**仅供复盘参考，不能替代学校正式阅卷、一线教师面授指导、省级教育考试院当年官方政策或专业医疗/心理机构服务**。
- 本仓库内全部示范题目、笔迹分层、短笺与测试文件均为 **100% 从零原创合成**，不含任何真实学生、学校或教师信息。
- 本项目代码与文档采用 [MIT License](LICENSE) 开源；使用可选依赖 `PyMuPDF` 时请另行遵守其上游开源许可条款。

---

<div align="center">

*愿每一盏晚自习的台灯下，都有人先看见你做对的那一步。*

</div>
