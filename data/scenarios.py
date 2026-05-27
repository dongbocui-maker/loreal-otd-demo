"""
Scripted scenario data for the L'Oréal OTD Demo.
All responses are pre-written — no live LLM calls at demo time.
"""

# ---------------------------------------------------------------------------
# ACT 1 — Credit Block Routing: Without Knowledge Base (4 parallel steps)
# ---------------------------------------------------------------------------

ACT1_WITHOUT_KB_STEPS = [
    {
        "title": "Step 1 — 查询信用状态",
        "icon": "🔍",
        "delay": 1.2,
        "content": [
            "_LLM 无法接入 SAP / NEO，只能基于提示词回答_",
            "**回答**: 「订单被冻结可能是因为信用额度不足或客户有逾期账款，建议联系 Finance 团队核实详情。」",
            "❌ 无具体额度数字、无逾期账龄、无 Block 类型",
        ],
        "gap": "无法触达企业系统中的真实业务对象 (Customer / CreditLine)",
    },
    {
        "title": "Step 2 — 解析付款截图",
        "icon": "📷",
        "delay": 1.5,
        "content": [
            "_LLM 不具备图像理解 + 业务对账能力_",
            "**回答**: 「请人工核对截图中的转账金额，并确认付款方与客户主体是否一致。」",
            "❌ 无金额、无付款方匹配判断、无清算状态推断",
        ],
        "gap": "无法把截图实体绑定到知识库中的 PaymentEvent / Customer",
    },
    {
        "title": "Step 3 — 匹配规则",
        "icon": "⚙️",
        "delay": 1.8,
        "content": [
            "_LLM 没有规则库 ID，也无法做条件推理_",
            "**回答**: 「不同公司对信用冻结的处理流程不同，建议查阅内部信用政策手册。」",
            "❌ 无 R-CREDIT-019 这种可追溯的规则编号",
        ],
        "gap": "回答可能听起来合理，但 CSR 无法拿到下一步 action",
    },
    {
        "title": "Step 4 — 生成行动",
        "icon": "✉️",
        "delay": 1.2,
        "content": [
            "_LLM 不知道审批人、截止时间、所需材料_",
            "**回答**: 「您可以起草一封邮件给信用经理，说明情况并请求协助处理。」",
            "❌ 无收件人姓名、无截止时间、无规则依据",
        ],
        "gap": "动作不可执行 — 没有 deadline、approver、reference 三要素",
    },
]

# ---------------------------------------------------------------------------
# ACT 1 — Credit Block Routing: With Knowledge Base (step-by-step)
# ---------------------------------------------------------------------------

ACT1_WITH_KB_STEPS = [
    {
        "title": "Step 1 — 查询信用状态",
        "icon": "🔍",
        "delay": 1.2,
        "content": [
            "**客户**: 屈臣氏 (WX001)",
            "**信用额度**: ¥200万",
            "**已用额度**: ¥166万 → **可用**: ¥34万",
            "**逾期应收**: 2笔 共 ¥68万（账龄 32天、41天）",
            "**Block 类型**: CCJ Credit Block — `CreditState: InsufficientLimit`",
        ],
        "kb_path": "屈臣氏 WX001 → creditLimit(¥200万) → usedCredit(¥166万) → blockType(CCJ-CREDIT)",
    },
    {
        "title": "Step 2 — 解析付款截图",
        "icon": "📷",
        "delay": 1.5,
        "content": [
            "**图像来源**: 客户微信截图（09:24 AM）",
            "**识别结果**: 招商银行转账回单",
            "**金额**: ¥150万",
            "**付款方**: 屈臣氏 (深圳) 有限公司 ✅ 匹配",
            "**收款方**: 欧莱雅（中国）有限公司 ✅ 匹配",
            "**状态**: 转账处理中（预计 2-4 小时到账）",
            "→ **识别为**: `CreditState: PendingCashApplication`",
        ],
        "kb_path": "PendingCashApplication → 付款在途，银行清算未完成 → 非违约状态",
    },
    {
        "title": "Step 3 — 匹配知识库规则",
        "icon": "⚙️",
        "delay": 1.8,
        "content": [
            "**查询条件**: CreditBlock + PendingCashApplication + shipTime(16:00)",
            "**命中规则**: `R-CREDIT-019`",
            "  › 条件: 付款凭证在途 + 转账金额 ≥ 逾期欠款",
            "  › 资格: 可申请 **Early Release（提前释放）**",
            "**审批人**: 信用经理（王经理）",
            "**截止时间**: 发车前 30 分钟 → **15:30**",
            "**所需材料**: 银行转账截图 + SO 编号",
        ],
        "kb_path": "R-CREDIT-019 → EarlyRelease → approver: CreditManager → deadline: shipTime − 30min",
    },
    {
        "title": "Step 4 — 生成审批邮件草稿",
        "icon": "✉️",
        "delay": 1.2,
        "content": [
            "**收件人**: 王经理（Credit Manager）",
            "**主题**: [紧急] 申请提前释放信用冻结 — SO-2026-0891 屈臣氏",
            "**截止**: **今日 15:30**（发车 16:00 前 30 分钟）",
            "**规则依据**: R-CREDIT-019（付款在途早释申请）",
            "**附件**: 银行转账截图、订单明细",
            "",
            "✅ **草稿已就绪，一键发送**",
        ],
        "kb_path": "Action: send_approval_email → recipient(CreditManager) → reference(R-CREDIT-019) → deadline(15:30)",
    },
]

# Rich ontology metadata — every node is an instance of an Ontology Class.
# This drives the hover tooltips in components/knowledge_graph.py and the
# generalized explanation of "what is an ontology platform".
ACT1_GRAPH_ONTOLOGY = {
    "SO0891": {
        "kind": "Instance",
        "class": "otd:SalesOrder",
        "parent": "otd:BusinessTransaction",
        "label_zh": "销售订单",
        "summary": "屈臣氏 2026-05-27 提交的 KA 订单，金额 ¥128万",
        "properties": {
            "orderId": "SO-2026-0891",
            "amount": "¥1,280,000",
            "blockType": "CCJ-CREDIT",
            "shipTime": "2026-05-27T16:00",
        },
    },
    "WX001": {
        "kind": "Instance",
        "class": "otd:KeyAccountCustomer",
        "parent": "otd:Customer ⊏ otd:LegalEntity",
        "label_zh": "关键客户 — 屈臣氏",
        "summary": "Watson's (Shenzhen) Co., Ltd. — 集团 Sold-To: Group_WX",
        "properties": {
            "customerId": "WX001",
            "creditLimit": "¥2,000,000",
            "usedCredit": "¥1,660,000",
            "overdueBalance": "¥680,000",
        },
    },
    "CreditLimit": {
        "kind": "Property",
        "class": "otd:CreditLine",
        "parent": "otd:FinancialConstraint",
        "label_zh": "信用额度",
        "summary": "Credit team 半年评审，写入 NEO；与 SAP 实时余额对比",
        "properties": {
            "totalLimit": "¥2,000,000",
            "reviewCycle": "180d",
            "lastReview": "2026-03-15",
        },
    },
    "PendingCash": {
        "kind": "State",
        "class": "otd:CreditState",
        "parent": "otd:EnumeratedState",
        "label_zh": "付款在途",
        "summary": "客户已转账但银行清算未完成 — 非违约状态",
        "properties": {
            "value": "PendingCashApplication",
            "evidenceType": "BankTransferScreenshot",
            "validatedBy": "OCR + 付款方匹配",
        },
    },
    "R_CREDIT_019": {
        "kind": "Rule",
        "class": "otd:BusinessRule",
        "parent": "otd:Policy",
        "label_zh": "规则 — 付款在途早释",
        "summary": "If creditState == PendingCash AND amount ≥ overdue THEN EarlyRelease",
        "properties": {
            "ruleId": "R-CREDIT-019",
            "version": "v2.3.1",
            "source": "VSM Credit Blocks, ID 380",
            "deadline": "shipTime − 30min",
        },
    },
    "CreditMgr": {
        "kind": "Instance",
        "class": "otd:CreditManager",
        "parent": "otd:Role ⊏ otd:Person",
        "label_zh": "信用经理",
        "summary": "WX001 所属集团的授权审批人",
        "properties": {
            "name": "王经理",
            "approvalLimit": "¥500,000",
            "team": "Credit · GC",
        },
    },
    "Shipment": {
        "kind": "Event",
        "class": "otd:ShipmentSchedule",
        "parent": "otd:LogisticsEvent",
        "label_zh": "发车计划",
        "summary": "上海 DC → 屈臣氏 RDC，KA 配送窗口固定",
        "properties": {
            "scheduledTime": "2026-05-27 16:00",
            "lane": "上海 → 深圳 RDC",
            "cutoff": "shipTime − 30min",
        },
    },
}

# Reasoning path for expandable chain view
ACT1_REASONING_CHAIN = [
    {
        "step": "实体识别",
        "path": "屈臣氏 → soldTo → SO-2026-0891",
        "detail": "客户主数据匹配：屈臣氏 (深圳) → 统一编码 WX001",
    },
    {
        "step": "信用状态查询",
        "path": "WX001 → creditState → InsufficientLimit → PendingCashApplication",
        "detail": "检测到付款截图，状态从 InsufficientLimit 升级为 PendingCashApplication",
    },
    {
        "step": "规则路径推理",
        "path": "PendingCashApplication → eligible → R-CREDIT-019 → EarlyRelease",
        "detail": "规则 R-CREDIT-019：付款凭证在途 + 金额覆盖逾期欠款 → 具备提前释放资格",
    },
    {
        "step": "审批路由",
        "path": "EarlyRelease → approver → CreditManager → deadline(shipTime − 30min)",
        "detail": "发车时间 16:00，审批截止 15:30，收件人：信用经理",
    },
    {
        "step": "行动生成",
        "path": "Action: draft_email(CreditManager, R-CREDIT-019, deadline=15:30)",
        "detail": "自动生成审批邮件草稿，包含规则引用和附件清单",
    },
]

# Scenario design rationale — shown below the comparison + graph.
# Three angles: business pain, ontology capability mapping, vs GraphRAG / Vector RAG.
ACT1_SCENARIO_DESIGN = {
    "pain_points": {
        "title": "为什么选这个场景",
        "subtitle": "BUSINESS PAIN · 真实高频问题",
        "summary": (
            "OTD 三类 Block (Credit / Delivery / Pricing) 占异常处理 80%+，每一笔都跨 "
            "NEO · SAP · 微信 · 邮件 多个系统，且受发车时间硬约束。Credit Block 尤其典型 — "
            "处理它不是简单的额度对比，而是 <b>实体识别 → 状态推断 → 规则匹配 → 审批路由</b> "
            "的完整推理链路，正好覆盖本体平台的全部核心能力。"
        ),
        "items": [
            {
                "metric": "≈ 30%",
                "label": "KA 订单触发 Block",
                "detail": "Credit / Delivery / Pricing 三类 Block 占 OTD 异常 80%+",
            },
            {
                "metric": "90 min",
                "label": "单笔平均处理时长",
                "detail": "CSR 在 SAP / NEO / 邮件 / 微信 间反复切换",
            },
            {
                "metric": "shipTime −30min",
                "label": "硬截止",
                "detail": "错过窗口 → 客户违约金 + 仓位错配 + KA 关系受损",
            },
        ],
    },
    "ontology_capability": {
        "title": "本体平台到底做了什么",
        "subtitle": "ONTOLOGY CAPABILITY · 不是检索，是推理",
        "items": [
            {
                "tag": "实体识别 + 别名归一",
                "detail": "Watson's China / 屈臣氏 / WX001 → 同一 KeyAccountCustomer 实例",
            },
            {
                "tag": "类型化关系推理",
                "detail": "Customer →(creditState)→ State →(eligibleFor)→ Rule →(approver)→ Role",
            },
            {
                "tag": "SHACL 约束 + 规则路径",
                "detail": "命中规则不是相似度，是约束满足：amount ≥ overdue AND creditState == PendingCash",
            },
            {
                "tag": "可追溯到规则 ID",
                "detail": "每一步都能反查到 VSM 文件 ID，审计可重放",
            },
        ],
    },
    "vs_other": {
        "title": "对照 Vector RAG / GraphRAG 的差异",
        "subtitle": "WHY NOT GRAPHRAG · 客户 IT 必问",
        "items": [
            {
                "method": "Pure LLM",
                "weakness": "听起来合理，但无业务对象、无规则编号",
                "verdict": "❌ 不可执行",
            },
            {
                "method": "Vector RAG",
                "weakness": "召回相似文本段落，但「相似」≠「正确路径」",
                "verdict": "⚠ 单跳问答可，多跳路径不行",
            },
            {
                "method": "GraphRAG (Microsoft)",
                "weakness": "图谱由文档抽取生成，schema 漂移、缺约束、无类型化关系",
                "verdict": "⚠ 阅读理解强，规则推理弱",
            },
            {
                "method": "Ontology Agent",
                "weakness": "Schema 由业务定义 + SHACL 约束 + OWL 推理",
                "verdict": "✅ 可推理、可审计、可演进",
            },
        ],
    },
}


RULE_DEFINITIONS = {
    "R-CREDIT-019": {
        "name": "付款在途早释规则",
        "condition": "creditState == PendingCashApplication AND paymentAmount >= overdueBalance",
        "action": "申请 Early Release，由 CreditManager 审批",
        "deadline": "shipTime − 30分钟",
        "source": "VSM Template - Credit Blocks, ID 380",
    },
    "R-CONTRACT-007": {
        "name": "KA客户最低账期规则",
        "condition": "customerType == KA AND paymentTerm < Net60",
        "action": "拒绝合同条款，要求调整为 Net 60 或以上",
        "source": "VSM Template - Credit Blocks, ID 290 / KA框架合同标准条款",
    },
}

# ---------------------------------------------------------------------------
# ACT 2 — Knowledge Base Health Check
# ---------------------------------------------------------------------------

ACT2_UPLOAD_FILENAME = "屈臣氏_合同_2026_更新版.pdf"

ACT2_PROGRESS_MESSAGES = [
    (10, "📄 解析合同 PDF..."),
    (25, "🔍 提取关键条款..."),
    (40, "🧩 实体识别与标准化..."),
    (55, "⚖️  对比现有知识库规则..."),
    (70, "🔗 检测概念别名一致性..."),
    (85, "📊 生成检测报告..."),
    (100, "✅ 检测完成"),
]

ACT2_CONFLICTS = [
    {
        "id": "CONFLICT-001",
        "type": "rule_conflict",
        "severity": "warning",
        "title": "规则冲突 — 付款账期",
        "new_value": "新合同条款: **Net 45**",
        "existing_rule": "现有规则 `R-CONTRACT-007`: KA 客户最低 **Net 60**",
        "impact": "影响 3 张待处理订单（SO-2026-0892、SO-2026-0894、SO-2026-0901）",
        "actions": ["确认例外（本次合同适用）", "退回修改（要求调整为 Net 60）"],
    },
    {
        "id": "CONFLICT-002",
        "type": "alias_conflict",
        "severity": "question",
        "title": "待确认实体 — 客户名称别名",
        "new_value": "合同签署方: **Watson's China**",
        "existing_rule": "知识库现有实体: 屈臣氏 WX001（相似度 **94%**）",
        "impact": "如为同一实体，历史信用记录、合同条款将自动关联",
        "actions": ["确认为同一实体（屈臣氏 WX001）", "新建独立实体"],
    },
]

ACT2_PASSES = [
    "✅ 定价条款 — 与现有价格协议一致，无冲突",
    "✅ 交货条款 — DAP 上海仓，符合 KA 标准配置",
    "✅ 退货条款 — 30日无理由退货，与 R-RETURN-003 一致",
]

ACT2_VERSION_BEFORE = "v2.3.1"
ACT2_VERSION_AFTER = "v2.4.0"

ACT2_SCENARIO_DESIGN = {
    "pain_points": {
        "title": "为什么需要自检",
        "subtitle": "BUSINESS PAIN · 文档变更频繁",
        "summary": (
            "知识库不是一次建好的静态产物，而是随业务持续演进的活资产。合同、价格、规则的"
            "滚动更新是常态，但传统流程里冲突往往要到下单环节才被暴露，造成阻塞放大。"
            "这个场景检验的是 — 知识库能否在新内容进入时<b>立即检测冲突、给出影响面、"
            "并以可审计方式合入新版本</b>，这是「自演进」的最低门槛。"
        ),
        "items": [
            {
                "metric": "200+",
                "label": "/年合同更新",
                "detail": "KA / 经销商 / Family Sales 合同滚动修订",
            },
            {
                "metric": "≈ 12%",
                "label": "更新含规则冲突",
                "detail": "账期 / 退货 / 价格阶梯条款最常见",
            },
            {
                "metric": "T+14 天",
                "label": "传统人工排查",
                "detail": "冲突往往在下单阶段才被发现",
            },
        ],
    },
    "ontology_capability": {
        "title": "知识库自己校验自己",
        "subtitle": "ONTOLOGY CAPABILITY · Self-Audit",
        "items": [
            {
                "tag": "SHACL 形状约束",
                "detail": "新条款必须满足 KA 类客户的最低账期约束，否则触发 violation",
            },
            {
                "tag": "实体别名候选生成",
                "detail": "Watson's China 通过字符串 + 业务上下文（合同号、税号）匹配到 WX001",
            },
            {
                "tag": "影响面回算",
                "detail": "规则一旦变更，自动列出 dependent SO / KA / 已生效订单",
            },
            {
                "tag": "版本化语义层",
                "detail": "v2.3.1 → v2.4.0 — 变更可 diff、可回滚、可审计",
            },
        ],
    },
    "vs_other": {
        "title": "传统方式 vs 本体平台",
        "subtitle": "WHY NOT MANUAL · 不是简单 OCR + 关键词",
        "items": [
            {
                "method": "人工审查",
                "weakness": "依赖审查者经验，跨条款冲突容易漏",
                "verdict": "❌ T+14d、依赖人",
            },
            {
                "method": "关键词扫描",
                "weakness": "只能找「Net 60」这种字符串，找不到「30 天月结」语义等价",
                "verdict": "⚠ 高漏报",
            },
            {
                "method": "Vector RAG / GraphRAG",
                "weakness": "可以「找到相似条款」，但不会触发约束 violation",
                "verdict": "⚠ 检索 ≠ 校验",
            },
            {
                "method": "Ontology + SHACL",
                "weakness": "条款 → 类型化属性 → 约束求值 → 违规结果",
                "verdict": "✅ T+0、可重放",
            },
        ],
    },
}

# ---------------------------------------------------------------------------
# Scenario metadata (for dropdown selection in Act 1)
# ---------------------------------------------------------------------------

SCENARIOS = {
    "credit_block": {
        "label": "Credit Block 路由",
        "subtitle": "订单 SO-2026-0891（屈臣氏 ¥128万）信用冻结",
        "description": (
            "**场景背景**\n\n"
            "客户屈臣氏 (WX001) 的订单 SO-2026-0891 被 SAP 系统冻结，"
            "订单金额 **¥128万**，计划今日 **16:00 发车**。\n\n"
            "客户 CSR 收到微信消息：客户已于 09:24 转账 ¥150万，附有银行截图。\n\n"
            "**当前状态**：信用冻结中 | 距发车 **6小时20分钟**"
        ),
        "order_id": "SO-2026-0891",
        "customer": "屈臣氏 (WX001)",
        "amount": "¥1,280,000",
        "ship_time": "今日 16:00",
        "urgency": "🔴 紧急",
    }
}


if __name__ == "__main__":
    print("=== ACT 1: WITHOUT KB (Steps) ===")
    for i, step in enumerate(ACT1_WITHOUT_KB_STEPS, 1):
        print(f"\n{step['icon']} {step['title']}")
        for line in step["content"]:
            print(f"  {line}")
        print(f"  GAP: {step['gap']}")

    print("\n=== ACT 1: WITH KB (Steps) ===")
    for i, step in enumerate(ACT1_WITH_KB_STEPS, 1):
        print(f"\n{step['icon']} {step['title']}")
        for line in step["content"]:
            print(f"  {line}")
        print(f"  KB路径: {step['kb_path']}")

    print("\n=== ACT 2: CONFLICTS ===")
    for c in ACT2_CONFLICTS:
        print(f"\n[{c['severity'].upper()}] {c['title']}")
        print(f"  新值: {c['new_value']}")
        print(f"  现有: {c['existing_rule']}")
        print(f"  影响: {c['impact']}")

    print("\n=== ACT 2: PASSES ===")
    for p in ACT2_PASSES:
        print(f"  {p}")

    print(f"\n=== VERSION UPDATE: {ACT2_VERSION_BEFORE} → {ACT2_VERSION_AFTER} ===")
    print("All scenario data loaded successfully.")
