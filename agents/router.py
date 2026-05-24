"""工单分派 Agent - 模拟 AutoGen 多 Agent 协作分派"""
from agents.models import Ticket, AgentMessage


# ============================================================
# Agent 定义
# ============================================================

class ClassifierAgent:
    """工单分类 Agent：分析工单内容，确定所属类别"""

    name = "ClassifierAgent"
    role = "工单分类专员"
    system_prompt = (
        "你是一个专业的工单分类 Agent。你的职责是分析客户提交的工单标题和描述，"
        "将其归类到正确的类别。"
    )

    @classmethod
    def classify(cls, ticket: Ticket) -> tuple[str, list[AgentMessage]]:
        reasoning: list[AgentMessage] = []

        reasoning.append(AgentMessage(
            agent=cls.name, role=cls.role,
            content=(
                f"📥 收到工单: 「{ticket.title}」\n"
                f"客户: {ticket.customer_name} | 优先级: {ticket.customer_priority.upper()}\n"
                f"> {ticket.description[:120]}{'...' if len(ticket.description) > 120 else ''}"
            )
        ))

        # 模拟分类推理过程
        title_lower = ticket.title.lower()
        desc_lower = ticket.description.lower()
        combined = title_lower + " " + desc_lower

        # 权重打分
        scores = {
            "账户与登录": 0,
            "支付与账单": 0,
            "技术故障": 0,
            "产品咨询": 0,
            "数据与报表": 0,
            "安全与权限": 0,
        }

        keywords = {
            "账户与登录": ["登录", "密码", "账号", "账户", "注册", "验证码", "登录不上", "忘记密码", "锁定"],
            "支付与账单": ["支付", "账单", "付款", "退款", "发票", "扣费", "充值", "交易", "金额", "收费"],
            "技术故障": ["报错", "错误", "崩溃", "卡顿", "无法", "失败", "异常", "超时", "500", "bug", "宕机", "打不开"],
            "产品咨询": ["怎么用", "功能", "如何", "教程", "介绍", "使用", "配置", "设置", "操作", "方法", "流程"],
            "数据与报表": ["数据", "报表", "导出", "导入", "同步", "备份", "统计", "图表", "迁移"],
            "安全与权限": ["权限", "安全", "授权", "越权", "漏洞", "加密", "审计", "合规"],
        }

        for cat, kws in keywords.items():
            for kw in kws:
                if kw in combined:
                    scores[cat] += 1

        # Debug: also add some reasoning messages about keyword analysis
        reasoning.append(AgentMessage(
            agent=cls.name, role=cls.role,
            content=(
                f"🔍 正在分析工单内容…\n"
                f"扫描关键词命中情况:\n" +
                "\n".join(f"  · {cat}: {v} 个关键词匹配" for cat, v in scores.items() if v > 0) +
                ("\n  (无显著匹配)" if all(v == 0 for v in scores.values()) else "")
            )
        ))

        # 确定类别
        best_category = max(scores, key=scores.get)
        best_score = scores[best_category]

        if best_score == 0:
            best_category = "产品咨询"  # 默认

        reasoning.append(AgentMessage(
            agent=cls.name, role=cls.role,
            content=(
                f"✅ 分类完成！\n"
                f"判断依据: 「{best_category}」类别匹配度最高 ({best_score} 个关键词)\n"
                f"最终分类: **{best_category}**"
            )
        ))

        return best_category, reasoning


class RouterAgent:
    """分派路由 Agent：根据工单类别和优先级，分派到最优团队和专员"""

    name = "RouterAgent"
    role = "工单分派主管"
    system_prompt = (
        "你是一个工单分派主管 Agent。根据工单类别、优先级和团队负载，"
        "将工单分派到最合适的客服团队和处理专员。"
    )

    # 模拟团队信息
    TEAMS = {
        "账户与登录": {
            "lead": "Alice Chen",
            "members": ["Alice Chen", "Bob Wang", "Carol Li"],
            "current_load": 2,
        },
        "支付与账单": {
            "lead": "David Liu",
            "members": ["David Liu", "Eva Zhang", "Frank Wu"],
            "current_load": 1,
        },
        "技术故障": {
            "lead": "Grace Zhou",
            "members": ["Grace Zhou", "Henry Xu", "Ivy Sun", "Jack Ma"],
            "current_load": 3,
        },
        "产品咨询": {
            "lead": "Kate Lin",
            "members": ["Kate Lin", "Leo Yang"],
            "current_load": 0,
        },
        "数据与报表": {
            "lead": "Mike Huang",
            "members": ["Mike Huang", "Nancy Bai"],
            "current_load": 1,
        },
        "安全与权限": {
            "lead": "Oscar Feng",
            "members": ["Oscar Feng", "Peter Qian", "Queenie Shao"],
            "current_load": 0,
        },
    }

    @classmethod
    def assign(cls, ticket: Ticket) -> tuple[str, str, list[AgentMessage]]:
        reasoning: list[AgentMessage] = []
        category = ticket.category

        reasoning.append(AgentMessage(
            agent=cls.name, role=cls.role,
            content=(
                f"📋 收到分派请求 | 类别: {category} | 优先级: {ticket.customer_priority.upper()}"
            )
        ))

        if category not in cls.TEAMS:
            reasoning.append(AgentMessage(
                agent=cls.name, role=cls.role,
                content="⚠️ 未知类别，使用默认分派至「产品咨询」团队。"
            ))
            category = "产品咨询"

        team = cls.TEAMS[category]

        # 根据优先级和负载选择专员
        priority_weight = {"low": 0, "medium": 1, "high": 2, "urgent": 3}
        weight = priority_weight.get(ticket.customer_priority, 1)

        # 展示负载情况
        reasoning.append(AgentMessage(
            agent=cls.name, role=cls.role,
            content=(
                f"📊 团队负载评估:\n"
                f"  · 目标团队: 「{category}」- {team['lead']} 带领\n"
                f"  · 当前团队工单数: {team['current_load']} 个活跃工单\n"
                f"  · 专员列表: {', '.join(team['members'])}\n"
                f"  · 工单优先级权重: {weight} ({ticket.customer_priority})"
            )
        ))

        # 根据负载选择专员（负载最小的优先）
        # 模拟一个分配逻辑：lead 处理高优，成员轮询
        if ticket.customer_priority == "urgent":
            assigned_agent = team["lead"]
            reasoning.append(AgentMessage(
                agent=cls.name, role=cls.role,
                content=f"⚡ 紧急工单，直接指派给团队负责人 {team['lead']}"
            ))
        else:
            # 取负载最小的成员（这里简化，按顺序偏移）
            idx = team["current_load"] % len(team["members"])
            assigned_agent = team["members"][idx]

        reasoning.append(AgentMessage(
            agent=cls.name, role=cls.role,
            content=(
                f"✅ 分派完成！\n"
                f"  团队: {category}\n"
                f"  负责人: {team['lead']}\n"
                f"  处理专员: **{assigned_agent}**\n"
                f"  预计响应时间: { cls._eta(ticket.customer_priority) }"
            )
        ))

        return category, assigned_agent, reasoning

    @staticmethod
    def _eta(priority: str) -> str:
        return {
            "urgent": "15 分钟内",
            "high": "30 分钟内",
            "medium": "2 小时内",
            "low": "4 小时内",
        }.get(priority, "2 小时内")
