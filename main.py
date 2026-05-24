"""FastAPI 入口 - 智能客服工单自动分派与根因分析系统"""
import os
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from config import get_llm_config, update_llm_config, is_configured
from agents.models import Ticket, TicketCreate, LLMConfigUpdate, AgentMessage, gen_id
from agents.llm import chat, reset_client as reset_llm_client

app = FastAPI(title="智能客服工单自动分派与根因分析系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== 内存存储 ==========
_tickets: dict[str, Ticket] = {}

# ========== 静态文件与模板 ==========
from fastapi.templating import Jinja2Templates
from fastapi import Request

templates = Jinja2Templates(directory="templates")

# 挂载静态文件
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory="static"), name="static")


# ============================================================
# 页面路由
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ============================================================
# LLM 配置 API
# ============================================================

@app.get("/api/config")
async def get_config():
    """获取当前 LLM 配置（API Key 脱敏）"""
    cfg = get_llm_config()
    return {
        "api_key": f"{cfg.api_key[:8]}****" if len(cfg.api_key) > 8 else "",
        "base_url": cfg.base_url,
        "model": cfg.model,
        "temperature": cfg.temperature,
        "configured": is_configured(),
    }


@app.post("/api/config")
async def set_config(update: LLMConfigUpdate):
    """更新 LLM 配置"""
    cfg = update_llm_config(
        api_key=update.api_key or None,
        base_url=update.base_url or None,
        model=update.model or None,
        temperature=update.temperature,
    )
    # 重置客户端以使用新配置
    reset_llm_client()
    return {"status": "ok", "message": "配置已更新"}


@app.post("/api/config/test")
async def test_config():
    """测试 LLM 连接"""
    if not is_configured():
        raise HTTPException(400, "请先配置 API Key")
    try:
        resp = chat(
            messages=[{"role": "user", "content": "请回复'连接成功'四个字。"}],
            system_prompt="你是一个测试助手。",
        )
        return {"status": "ok", "message": f"连接成功: {resp[:50]}"}
    except Exception as e:
        raise HTTPException(400, f"连接失败: {str(e)}")


@app.post("/api/models")
async def get_available_models(data: dict):
    """检测指定 API 地址下的可用模型列表"""
    api_key = data.get("api_key", "")
    base_url = data.get("base_url", "")
    if not api_key:
        raise HTTPException(400, "API Key 不能为空")
    try:
        from agents.llm import list_available_models
        models = list_available_models(api_key, base_url)
        return {"models": sorted(models)}
    except Exception as e:
        raise HTTPException(400, f"获取模型列表失败: {str(e)}")


# ============================================================
# 工单 API
# ============================================================

@app.post("/api/tickets")
async def create_ticket(data: TicketCreate):
    """创建新工单"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    ticket = Ticket(
        id=gen_id(),
        title=data.title,
        description=data.description,
        customer_name=data.customer_name,
        customer_priority=data.customer_priority,
        status="pending",
        created_at=now,
    )
    _tickets[ticket.id] = ticket
    return ticket.model_dump()


@app.get("/api/tickets")
async def list_tickets():
    """获取工单列表"""
    tickets = list(_tickets.values())
    # 按创建时间倒序
    tickets.sort(key=lambda t: t.created_at, reverse=True)
    return [t.model_dump() for t in tickets]


@app.get("/api/tickets/{ticket_id}")
async def get_ticket(ticket_id: str):
    """获取工单详情"""
    ticket = _tickets.get(ticket_id)
    if not ticket:
        raise HTTPException(404, "工单不存在")
    return ticket.model_dump()


# ============================================================
# Agent 流程 API
# ============================================================

@app.post("/api/tickets/{ticket_id}/classify")
async def classify_ticket(ticket_id: str):
    """Step 1: 分类 Agent - 对工单进行分类"""
    ticket = _tickets.get(ticket_id)
    if not ticket:
        raise HTTPException(404, "工单不存在")

    from agents.classifier import classify
    category, reasoning = classify(ticket)

    ticket.category = category
    ticket.assignment_reasoning = reasoning
    ticket.status = "classified"

    return {"category": category, "reasoning": [r.model_dump() for r in reasoning]}


@app.post("/api/tickets/{ticket_id}/assign")
async def assign_ticket(ticket_id: str):
    """Step 2: 分派 Agent - 分派工单到团队"""
    ticket = _tickets.get(ticket_id)
    if not ticket:
        raise HTTPException(404, "工单不存在")
    if not ticket.category:
        raise HTTPException(400, "请先执行分类")

    from agents.assigner import assign
    team, agent, reasoning = assign(ticket)

    ticket.assigned_team = team
    ticket.assigned_agent = agent
    ticket.assignment_reasoning = reasoning
    ticket.status = "assigned"

    return {"team": team, "agent": agent, "reasoning": [r.model_dump() for r in reasoning]}


@app.post("/api/tickets/{ticket_id}/analyze")
async def analyze_ticket(ticket_id: str):
    """Step 3: 分析 Agent - 根因分析"""
    ticket = _tickets.get(ticket_id)
    if not ticket:
        raise HTTPException(404, "工单不存在")
    if not ticket.category:
        raise HTTPException(400, "请先执行分类")

    from agents.analyzer import analyze
    root_cause, detail, impact, steps, reasoning = analyze(ticket)

    ticket.root_cause = root_cause
    ticket.root_cause_detail = detail
    ticket.impact_analysis = impact
    ticket.analysis_reasoning = reasoning
    ticket.status = "analyzed"

    return {
        "root_cause": root_cause,
        "detail": detail,
        "impact": impact,
        "analysis_steps": steps,
        "reasoning": [r.model_dump() for r in reasoning],
    }


@app.post("/api/tickets/{ticket_id}/resolve")
async def resolve_ticket(ticket_id: str):
    """Step 4: 解决方案 Agent - 生成修复方案"""
    ticket = _tickets.get(ticket_id)
    if not ticket:
        raise HTTPException(404, "工单不存在")
    if not ticket.root_cause:
        raise HTTPException(400, "请先执行根因分析")

    from agents.solver import solve
    solution, steps, eta, reasoning = solve(ticket)

    ticket.solution = solution
    ticket.solution_steps = steps
    ticket.estimated_fix_time = eta
    ticket.solution_reasoning = reasoning
    ticket.status = "resolved"

    return {
        "solution": solution,
        "steps": steps,
        "eta": eta,
        "reasoning": [r.model_dump() for r in reasoning],
    }


@app.post("/api/tickets/{ticket_id}/pipeline")
async def full_pipeline(ticket_id: str):
    """一键执行完整流程：分类 → 分派 → 分析 → 方案"""
    ticket = _tickets.get(ticket_id)
    if not ticket:
        raise HTTPException(404, "工单不存在")

    # Step 1: 分类
    from agents.classifier import classify
    category, cls_reasoning = classify(ticket)
    ticket.category = category
    ticket.assignment_reasoning = cls_reasoning

    # Step 2: 分派
    from agents.assigner import assign
    team, agent, asn_reasoning = assign(ticket)
    ticket.assigned_team = team
    ticket.assigned_agent = agent
    ticket.assignment_reasoning = asn_reasoning

    # Step 3: 分析
    from agents.analyzer import analyze
    root_cause, detail, impact, steps, ana_reasoning = analyze(ticket)
    ticket.root_cause = root_cause
    ticket.root_cause_detail = detail
    ticket.impact_analysis = impact
    ticket.analysis_reasoning = ana_reasoning

    # Step 4: 解决方案
    from agents.solver import solve
    solution, sol_steps, eta, sol_reasoning = solve(ticket)
    ticket.solution = solution
    ticket.solution_steps = sol_steps
    ticket.estimated_fix_time = eta
    ticket.solution_reasoning = sol_reasoning

    ticket.status = "resolved"

    return ticket.model_dump()


# ============================================================
# 启动
# ============================================================

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
