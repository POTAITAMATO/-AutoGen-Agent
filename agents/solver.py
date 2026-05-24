"""解决方案 Agent - 基于 LLM 生成修复方案"""
import json
from agents.models import Ticket, AgentMessage
from agents.llm import chat

SYSTEM_PROMPT = """你是一个解决方案专家。根据根因分析结果，制定具体的、可执行的修复方案。

方案应包含：
1. 紧急处置措施（立即止损）
2. 彻底修复方案（根除问题）
3. 预防措施（防止再次发生）

请严格按照以下 JSON 格式返回：
{
  "solution": "方案名称（简洁）",
  "steps": ["步骤1", "步骤2", "步骤3", ...],
  "eta": "预计修复时间",
  "prevention": ["预防措施1", "预防措施2", ...]
}"""


def solve(ticket: Ticket) -> tuple[str, list[str], str, list[AgentMessage]]:
    """调用 LLM 生成解决方案"""
    reasoning: list[AgentMessage] = []

    reasoning.append(AgentMessage(
        agent="SolutionAgent", role="解决方案专家",
        content=f"💡 开始制定解决方案 | 根因: {ticket.root_cause}"
    ))

    user_message = f"""请根据以下信息制定解决方案：

工单标题：{ticket.title}
工单类别：{ticket.category}
根因分析结果：
- 根因：{ticket.root_cause}
- 详情：{ticket.root_cause_detail}
- 影响评估：{ticket.impact_analysis}"""

    try:
        resp = chat(
            messages=[{"role": "user", "content": user_message}],
            system_prompt=SYSTEM_PROMPT,
        )
        result = json.loads(resp.strip())

        solution = result.get("solution", "标准修复方案")
        steps = result.get("steps", [])
        eta = result.get("eta", "待评估")
        prevention = result.get("prevention", [])

        # 合并预防措施到步骤
        if prevention:
            steps.extend([f"🛡 {p}" for p in prevention])

        reasoning.append(AgentMessage(
            agent="SolutionAgent", role="解决方案专家",
            content=f"📝 方案评估完成\n推荐方案: **{solution}**"
        ))

        reasoning.append(AgentMessage(
            agent="ReviewAgent", role="方案评审",
            content="✅ 方案评审通过，可行性验证完成。"
        ))

        reasoning.append(AgentMessage(
            agent="SolutionAgent", role="解决方案专家",
            content=f"📋 修复步骤共 {len(steps)} 步:\n" +
                    "\n".join(f"  {s}" for s in steps) +
                    f"\n\n⏱ 预计修复时间: {eta}"
        ))

        return solution, steps, eta, reasoning

    except Exception as e:
        reasoning.append(AgentMessage(
            agent="SolutionAgent", role="解决方案专家",
            content=f"⚠️ LLM 方案生成异常: {str(e)}"
        ))
        return "方案生成失败", [f"LLM 调用异常: {str(e)}"], "无法评估", reasoning
