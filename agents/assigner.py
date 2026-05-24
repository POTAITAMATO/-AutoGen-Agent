"""工单分派 Agent - 基于 LLM 的分派决策"""
import json
from agents.models import Ticket, AgentMessage
from agents.llm import chat

SYSTEM_PROMPT = """你是一个工单分派主管。根据工单类别、优先级和现有团队信息，将工单分派到最合适的处理团队和专员。

可用团队信息：
1. 账户与登录团队 - 负责人: Alice Chen | 成员: Alice Chen, Bob Wang, Carol Li | 当前负载: 2
2. 支付与账单团队 - 负责人: David Liu | 成员: David Liu, Eva Zhang, Frank Wu | 当前负载: 1
3. 技术故障团队 - 负责人: Grace Zhou | 成员: Grace Zhou, Henry Xu, Ivy Sun, Jack Ma | 当前负载: 3
4. 产品咨询团队 - 负责人: Kate Lin | 成员: Kate Lin, Leo Yang | 当前负载: 0
5. 数据与报表团队 - 负责人: Mike Huang | 成员: Mike Huang, Nancy Bai | 当前负载: 1
6. 安全与权限团队 - 负责人: Oscar Feng | 成员: Oscar Feng, Peter Qian, Queenie Shao | 当前负载: 0

分派原则：
- 紧急工单指派团队负责人处理
- 高优工单指派负载较低的资深成员
- 普通工单按负载轮询分配
- 类别严格匹配对应团队

请严格按照以下 JSON 格式返回：
{"team": "团队名称", "agent": "专员姓名", "reason": "分派理由", "eta": "预计响应时间"}"""


def assign(ticket: Ticket) -> tuple[str, str, list[AgentMessage]]:
    """调用 LLM 进行工单分派"""
    reasoning: list[AgentMessage] = []

    reasoning.append(AgentMessage(
        agent="RouterAgent", role="工单分派主管",
        content=f"📋 收到分派请求 | 类别: {ticket.category} | 优先级: {ticket.customer_priority.upper()}"
    ))

    user_message = f"""请根据以下工单信息进行分派：

工单标题：{ticket.title}
工单描述：{ticket.description}
分类：{ticket.category}
优先级：{ticket.customer_priority}
客户名称：{ticket.customer_name}"""

    try:
        resp = chat(
            messages=[{"role": "user", "content": user_message}],
            system_prompt=SYSTEM_PROMPT,
        )
        result = json.loads(resp.strip())
        team = result.get("team", ticket.category)
        agent = result.get("agent", "")
        reason = result.get("reason", "")
        eta = result.get("eta", "2 小时内")

        reasoning.append(AgentMessage(
            agent="RouterAgent", role="工单分派主管",
            content=f"📊 LLM 分派决策: {reason}\n\n✅ 分派完成！\n  团队: {team}\n  专员: **{agent}**\n  预计响应: {eta}"
        ))

        return team, agent, reasoning

    except Exception as e:
        reasoning.append(AgentMessage(
            agent="RouterAgent", role="工单分派主管",
            content=f"⚠️ LLM 调用异常: {str(e)}，使用默认分派"
        ))
        return ticket.category, "", reasoning
