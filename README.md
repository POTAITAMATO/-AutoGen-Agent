# 智能客服工单自动分派与根因分析系统

基于 AutoGen 多 Agent 架构的智能客服工单处理系统，实现工单自动分类、分派、根因分析与解决方案生成。

## 系统架构

```
用户提交工单 → ClassifierAgent → RouterAgent → RCAgent → SolutionAgent
                    │                │            │            │
                工单分类          团队分派      5-Why 分析    修复方案
```

- **ClassifierAgent** — 工单分类专员：分析工单内容，归类到预定义类别
- **RouterAgent** — 工单分派主管：根据类别、优先级和团队负载分派工单
- **OrchestratorAgent** — 分析调度者：协调多 Agent 协作执行根因分析
- **DataCollectorAgent** — 数据采集专员：采集系统日志、监控等相关数据
- **RCAgent** — 根因分析专家：使用 5-Why 分析法逐层深挖根本原因
- **ReviewAgent** — 评审专家：评估影响范围，评审分析结果与解决方案
- **SolutionAgent** — 解决方案专家：制定紧急处置、彻底修复和预防措施

## 功能特性

- **工单管理**：创建、查看、分类客服工单
- **智能分类**：基于 LLM 的工单自动分类（账户/支付/技术/产品/数据/安全）
- **自动分派**：根据类别、优先级和团队负载，自动分派到最佳处理团队和专员
- **根因分析**：多步 Agent 协作 + 5-Why 分析法深入定位问题根因
- **解决方案**：自动生成包含紧急处置、彻底修复和预防措施的完整方案
- **一键全流程**：一条指令完成分类 → 分派 → 分析 → 方案全流程
- **Agent 对话可视**：完整展示每个 Agent 的思考过程和推理链
- **Web 管理界面**：基于 FastAPI + Jinja2 的简洁交互页面

## 技术栈

- **Python 3.10+**
- **FastAPI** — Web 框架
- **AutoGen 多 Agent 架构**
- **OpenAI 兼容 API** — 支持 DeepSeek / OpenAI / 通义千问等
- **Jinja2** — 前端模板
- **Pydantic** — 数据模型

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/POTAITAMATO/-AutoGen-Agent.git
cd -AutoGen-Agent
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置大模型

方式一：直接修改 `config.py` 中的 `api_key`、`base_url` 和 `model` 参数。

方式二：启动后在 Web 界面右上角「设置」中配置：
- API Base URL（如 `https://api.deepseek.com/v1`）
- API Key
- 模型名称（点击「检测」获取可用模型列表）

### 4. 启动服务

```bash
python main.py
```

访问 `http://localhost:8000` 进入 Web 界面。

### 5. 创建测试工单

在「设置」中测试连接成功后，点击「新建」创建工单，填写标题和描述，然后点击「一键全流程」即可查看 Agent 团队自动处理过程。

## API 文档

### 系统配置

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/config` | 获取当前 LLM 配置 |
| POST | `/api/config` | 更新 LLM 配置 |
| POST | `/api/config/test` | 测试 LLM 连接 |
| POST | `/api/models` | 检测可用模型列表 |

### 工单管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/tickets` | 创建新工单 |
| GET | `/api/tickets` | 获取工单列表 |
| GET | `/api/tickets/{id}` | 获取工单详情 |

### Agent 流程

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/tickets/{id}/classify` | 工单分类 |
| POST | `/api/tickets/{id}/assign` | 工单分派 |
| POST | `/api/tickets/{id}/analyze` | 根因分析 |
| POST | `/api/tickets/{id}/resolve` | 生成解决方案 |
| POST | `/api/tickets/{id}/pipeline` | 一键全流程 |

## 项目结构

```
├── main.py              # FastAPI 入口 & API 路由
├── config.py            # LLM 配置管理
├── requirements.txt     # Python 依赖
├── agents/
│   ├── __init__.py      # Agent 系统入口
│   ├── models.py        # 数据模型（工单、Agent 消息等）
│   ├── llm.py           # LLM 客户端封装（OpenAI 兼容）
│   ├── classifier.py    # ClassifierAgent - 工单分类
│   ├── assigner.py      # RouterAgent - 工单分派
│   ├── analyzer.py      # RCAgent - 根因分析
│   ├── solver.py        # SolutionAgent - 解决方案
│   └── router.py        # 模拟版分派 Agent（关键词匹配）
├── templates/
│   └── index.html       # Web 管理界面
└── static/              # 静态资源（CSS/JS）
```

## 工单类别

| 类别 | 说明 |
|------|------|
| 账户与登录 | 账户注册、登录、密码、验证码、账号锁定等 |
| 支付与账单 | 支付失败、退款、发票、扣费、充值等 |
| 技术故障 | 系统报错、崩溃、卡顿、API 异常等 |
| 产品咨询 | 功能使用、操作教程、产品介绍等 |
| 数据与报表 | 数据导出、报表生成、数据同步等 |
| 安全与权限 | 权限管理、安全漏洞、越权访问等 |

## License

MIT
