"""根因分析 Agent - 基于 LLM 的多步根因分析"""
import json
from agents.models import Ticket, AgentMessage
from agents.llm import chat

COLLECTOR_SYSTEM_PROMPT = """你是一个数据采集 Agent。针对客服工单问题，列出你需要收集的相关数据清单。
数据来源包括：系统日志、变更记录、监控指标、用户行为、关联工单等。

请严格按照以下 JSON 格式返回：
{"data_points": ["数据点1", "数据点2", ...], "summary": "数据采集总结"}"""

ANALYZER_SYSTEM_PROMPT = """你是一个经验丰富的根因分析专家。你使用 5-Why 分析法深入分析问题的根本原因。

请按以下步骤分析：
1. 列出 5-Why 分析链（至少 5 层追问）
2. 定位根本原因
3. 评估影响范围和业务影响

请严格按照以下 JSON 格式返回：
{
  "root_cause": "根因标题（简洁）",
  "detail": "根因详细描述",
  "impact": "影响范围与业务影响评估",
  "analysis_steps": ["Q1: xxx → xxx", "Q2: xxx → xxx", ...]
}"""


def analyze(ticket: Ticket) -> tuple[str, str, str, list[str], list[AgentMessage]]:
    """调用 LLM 执行根因分析"""
    reasoning: list[AgentMessage] = []

    reasoning.append(AgentMessage(
        agent="OrchestratorAgent", role="分析调度者",
        content=f"🔄 启动根因分析流程 | 工单: {ticket.title}"
    ))
    reasoning.append(AgentMessage(
        agent="OrchestratorAgent", role="分析调度者",
        content="🤖 激活 Agent 团队: DataCollectorAgent → RCAgent → ReviewAgent"
    ))

    # Step 1: 数据采集
    reasoning.append(AgentMessage(
        agent="DataCollectorAgent", role="数据采集专员",
        content=f"📡 开始采集工单相关数据 | 类别: {ticket.category}"
    ))

    try:
        collector_msg = f"""工单信息：
标题：{ticket.title}
描述：{ticket.description}
类别：{ticket.category}
优先级：{ticket.customer_priority}"""

        coll_resp = chat(
            messages=[{"role": "user", "content": collector_msg}],
            system_prompt=COLLECTOR_SYSTEM_PROMPT,
        )
        coll_data = json.loads(coll_resp.strip())
        data_points = coll_data.get("data_points", [])
        data_summary = coll_data.get("summary", "")

        data_report = "📊 数据采集报告:\n"
        for dp in data_points:
            data_report += f"  · {dp}\n"

        reasoning.append(AgentMessage(
            agent="DataCollectorAgent", role="数据采集专员",
            content=data_report
        ))
        reasoning.append(AgentMessage(
            agent="DataCollectorAgent", role="数据采集专员",
            content=f"✅ 采集完成: {data_summary}"
        ))

    except Exception as e:
        reasoning.append(AgentMessage(
            agent="DataCollectorAgent", role="数据采集专员",
            content=f"⚠️ 数据采集异常: {str(e)}，使用默认数据"
        ))
        data_points = []
        data_summary = ""

    # Step 2: 根因分析
    reasoning.append(AgentMessage(
        agent="RCAgent", role="根因分析专家",
        content=f"🧠 开始 5-Why 根因分析..."
    ))

    try:
        analyzer_msg = f"""工单信息：
标题：{ticket.title}
描述：{ticket.description}
类别：{ticket.category}
优先级：{ticket.customer_priority}

采集数据：{', '.join(data_points) if data_points else '无特定数据'}"""

        ana_resp = chat(
            messages=[{"role": "user", "content": analyzer_msg}],
            system_prompt=ANALYZER_SYSTEM_PROMPT,
        )
        ana_result = json.loads(ana_resp.strip())

        root_cause = ana_result.get("root_cause", "未知")
        detail = ana_result.get("detail", "")
        impact = ana_result.get("impact", "")
        analysis_steps = ana_result.get("analysis_steps", [])

        for step in analysis_steps:
            reasoning.append(AgentMessage(
                agent="RCAgent", role="根因分析专家",
                content=f"  {step}"
            ))

        reasoning.append(AgentMessage(
            agent="RCAgent", role="根因分析专家",
            content=f"🎯 根因定位完成:\n**{root_cause}**\n\n详情: {detail}"
        ))

        # Step 3: 影响评估
        reasoning.append(AgentMessage(
            agent="ReviewAgent", role="评审专家",
            content=f"📋 影响评估:\n\n{impact}"
        ))
        reasoning.append(AgentMessage(
            agent="ReviewAgent", role="评审专家",
            content="✅ 影响评估完成，根因分析报告已生成。"
        ))

        return root_cause, detail, impact, analysis_steps, reasoning

    except Exception as e:
        reasoning.append(AgentMessage(
            agent="RCAgent", role="根因分析专家",
            content=f"⚠️ LLM 分析异常: {str(e)}，请检查 LLM 配置"
        ))
        return "分析失败", str(e), "无法完成影响评估", [], reasoning
