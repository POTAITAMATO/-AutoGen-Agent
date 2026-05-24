"""工单分类 Agent - 基于 LLM 的智能分类"""
import json
from agents.models import Ticket, AgentMessage
from agents.llm import chat

SYSTEM_PROMPT = """你是一个工单分类专家。你的职责是分析客户工单的标题和描述，将其归类到最合适的类别。

可选的分类类别（仅返回类别名称，不要额外解释）：
- 账户与登录：账户注册、登录、密码、验证码、账号锁定等
- 支付与账单：支付失败、退款、发票、扣费、充值等
- 技术故障：系统报错、崩溃、卡顿、无法使用、API 异常等
- 产品咨询：功能使用、操作教程、产品介绍、配置方法等
- 数据与报表：数据导出、报表生成、数据同步、备份等
- 安全与权限：权限管理、安全漏洞、越权访问、审计等

请严格按照以下 JSON 格式返回：
{"category": "类别名称", "reason": "简短的分类理由"}"""


def classify(ticket: Ticket) -> tuple[str, list[AgentMessage]]:
    """调用 LLM 对工单进行分类"""
    reasoning: list[AgentMessage] = []

    reasoning.append(AgentMessage(
        agent="ClassifierAgent", role="工单分类专员",
        content=f"📥 收到工单: 「{ticket.title}」\n客户: {ticket.customer_name} | 优先级: {ticket.customer_priority}"
    ))

    user_message = f"""请分析以下工单并分类：

标题：{ticket.title}
描述：{ticket.description}
客户：{ticket.customer_name}
优先级：{ticket.customer_priority}"""

    try:
        resp = chat(
            messages=[{"role": "user", "content": user_message}],
            system_prompt=SYSTEM_PROMPT,
        )
        result = json.loads(resp.strip())
        category = result.get("category", "产品咨询")
        reason = result.get("reason", "")

        reasoning.append(AgentMessage(
            agent="ClassifierAgent", role="工单分类专员",
            content=f"🔍 LLM 分析结果: {reason}\n\n✅ 最终分类: **{category}**"
        ))

        return category, reasoning

    except Exception as e:
        reasoning.append(AgentMessage(
            agent="ClassifierAgent", role="工单分类专员",
            content=f"⚠️ LLM 调用异常: {str(e)}，使用默认分类"
        ))
        return "产品咨询", reasoning
