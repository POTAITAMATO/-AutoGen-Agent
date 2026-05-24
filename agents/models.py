"""数据模型"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid


def gen_id() -> str:
    return uuid.uuid4().hex[:12]


class AgentMessage(BaseModel):
    """Agent 之间的对话消息"""
    agent: str
    role: str
    content: str
    timestamp: str = ""


class Ticket(BaseModel):
    """工单"""
    id: str = ""
    title: str = ""
    description: str = ""
    customer_name: str = ""
    customer_priority: str = "medium"
    category: str = ""
    assigned_team: str = ""
    assigned_agent: str = ""
    status: str = "pending"
    created_at: str = ""

    # Agent 流程记录
    assignment_reasoning: list[AgentMessage] = []
    analysis_reasoning: list[AgentMessage] = []
    solution_reasoning: list[AgentMessage] = []

    # 分析结果
    root_cause: str = ""
    root_cause_detail: str = ""
    impact_analysis: str = ""
    solution: str = ""
    solution_steps: list[str] = []
    estimated_fix_time: str = ""


class TicketCreate(BaseModel):
    """创建工单请求"""
    title: str
    description: str
    customer_name: str = "匿名用户"
    customer_priority: str = "medium"


class LLMConfigUpdate(BaseModel):
    """更新 LLM 配置请求"""
    api_key: str = ""
    base_url: str = ""
    model: str = ""
    temperature: Optional[float] = None
