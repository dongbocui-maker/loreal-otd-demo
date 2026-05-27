# L'Oréal OTD Demo — 动态知识库 × Agentic AI

> 一个本地运行的 Streamlit 演示，论证 **动态知识库（Self-Evolving Knowledge Base）
> 是企业级 Agentic AI 的关键基础设施** — 不是为了让 LLM 更聪明，而是让它的
> 输出可信、可解释、可审计。

---

## 这个 Demo 想证明什么

客户面对 Agentic AI 时真正关心的不是"哪个技术方案更好"，而是两个问题：

1. **AI 真的懂我们的业务吗？**
   没有知识库，AI 看到的是孤立数据 — 它分不清"信用额度不足"和"付款在途"
   这两种完全不同的情况，只能给出泛化建议，业务上不可用。
   → 动态知识库把业务规则、流程路径、实体关系结构化地提供给 AI，
   让它的输出有根据、有推理链、可追溯。

2. **业务规则会变，这个系统能跟上吗？**
   合同更新、新客户加入、旧规则调整都是常态。
   → 知识库是"活的地图" — 新信息进来时它能自我校验，发现规则冲突、
   发现实体别名不一致，保证 AI 永远拿到的是校验过的地图。

**核心叙事**：
> 地图必须是对的，AI 才能导航。动态知识库就是那张地图 ——
> 它不仅提供规则，还能自我校验、保持准确。

---

## 两幕剧本

### 第一幕 — AI 决策对比（Credit Block 路由）

同一个 `CREDIT_HOLD` 状态背后是三种完全不同的业务情况：额度不足 / 有 overdue /
付款在途。处理路径完全不同，但 AI 看到的是同一个状态码。

| | 无知识库的 AI | 有知识库的 AI |
|---|---|---|
| 能识别 block 类型？ | ❌ | ✅ 命中规则 R-CREDIT-019 |
| 能处理转账截图？ | ❌ | ✅ OCR + 主数据匹配 |
| 知道截止时间？ | ❌ | ✅ 发车前 30 min |
| 知道找谁审批？ | ❌ | ✅ Credit Manager + 超时升级 |

右侧每一步都可追溯到具体的规则编号 — 三年后审计可重放。

### 第二幕 — 知识库自检（Health Check）

一份新的 KA 合同 PDF 被导入，知识库自动跑一致性校验，发现两类问题：

- ⚠️ **规则冲突** — 新合同账期 `Net 45` vs 现有规则 KA 渠道最低 `Net 60`
- ❓ **实体别名待确认** — 合同里写 `Watson's China`，库里只有 `屈臣氏`

人工确认后知识库版本从 `v2.3.1` → `v2.4.0`。这是"自演进"的最低门槛：
新内容进入时立即检测冲突、给出影响面、以可审计方式合入。

详细场景设计、Mock 数据清单、对照表见 [DEMO_SCENARIOS.md](DEMO_SCENARIOS.md)。

---

## 快速开始

```bash
git clone https://github.com/dongbocui-maker/loreal-otd-demo.git
cd loreal-otd-demo

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

# 生成 Mock 合同 PDF + 转账截图（首次运行需要）
python data/generate_assets.py

streamlit run app.py
```

浏览器打开 `http://localhost:8501`。

---

## 项目结构

```
loreal-otd-demo/
├── app.py                       Streamlit 主入口（两个 Tab）
├── requirements.txt
├── DEMO_SCENARIOS.md            场景设计说明（为什么选这两个场景）
│
├── tabs/
│   ├── act1_decision.py         第一幕 — AI 决策对比
│   └── act2_healthcheck.py      第二幕 — 知识库自检
│
├── components/
│   ├── scenario_design.py       场景设计说明卡（每 tab 顶部）
│   ├── comparison_panel.py      左右双栏对比 + 4 步动画
│   ├── knowledge_graph.py       Plotly 知识图谱（hover 显示节点属性）
│   ├── reasoning_chain.py       推理链 + 规则定义 chip
│   └── …
│
├── data/
│   ├── scenarios.py             所有脚本化数据（核心）
│   ├── generate_assets.py       生成 mock 合同 PDF + 转账截图
│   ├── mock_contract.pdf
│   └── mock_screenshot.png
│
├── assets/
│   └── style.css                Control Tower 暗色主题
│
└── docs/
    └── presenter_script.md      演示者脚本（每一步说什么）
```

---

## 技术说明

| 组件 | 选型 | 说明 |
|---|---|---|
| UI | Streamlit 1.32+ | 快速搭建 |
| 可视化 | Plotly | 知识图谱 + 推理链 |
| Mock 资产 | Faker + reportlab + Pillow | 客户/订单/合同 PDF/截图 |

**重要**：这是脚本化演示，**不调用真实 LLM**。所有"AI 输出"都来自
`data/scenarios.py` 的预写内容，目的是让演示流程稳定、可重放、不依赖网络。
真实落地的技术栈建议（Neo4j + RDFLib/pySHACL + LangGraph + LLM）见
[DEMO_SCENARIOS.md §5.3](DEMO_SCENARIOS.md)。

---

## 客户语言对照

演示时刻意避开技术术语，用业务能理解的话：

| 技术概念 | 客户语言 |
|---|---|
| Ontology / 本体 | 动态知识库 / Knowledge Base |
| SHACL constraint | 业务规则约束 |
| OWL reasoning | 规则推理 |
| Knowledge graph path | 业务流程路径图 |
| Health check | 知识库自检 / 一致性校验 |
| Self-evolving | 会自我更新、随业务演进 |

---

## 数据声明

- 演示中的客户名（屈臣氏、丝芙兰等）和品牌名（YSL、兰蔻等）是公开行业知识，
  非任何企业的专有数据
- 订单号、金额、规则编号、合同条款均为 Faker 生成或人工设计的 mock 数据
- 知识库版本号、SKU 编号、客户实体 ID 均为虚构
- 本仓库不包含任何真实企业的运营数据
