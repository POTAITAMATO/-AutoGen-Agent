/* ============================================================
   app.js - 前端交互逻辑
   ============================================================ */

let currentTicketId = null;
let tickets = [];

// ============================================================
// 初始化
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
  loadConfig();
  loadTickets();
});

// ============================================================
// Toast 通知
// ============================================================
function toast(msg, type = '') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className = 'toast ' + type;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 3500);
}

// ============================================================
// 页面切换
// ============================================================
function showCreateForm() {
  document.getElementById('welcomeView').classList.add('hidden');
  document.getElementById('ticketDetail').classList.add('hidden');
  document.getElementById('createForm').classList.remove('hidden');
}

function hideCreateForm() {
  document.getElementById('createForm').classList.add('hidden');
  document.getElementById('welcomeView').classList.remove('hidden');
}

// ============================================================
// 创建工单
// ============================================================
async function submitTicket() {
  const title = document.getElementById('formTitle').value.trim();
  const desc = document.getElementById('formDesc').value.trim();
  if (!title) { toast('请输入工单标题', 'error'); return; }

  const data = {
    title,
    description: desc || '(无详细描述)',
    customer_name: document.getElementById('formCustomer').value.trim() || '匿名用户',
    customer_priority: document.getElementById('formPriority').value,
  };

  try {
    const res = await fetch('/api/tickets', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) { toast('创建失败: ' + (await res.text()), 'error'); return; }
    const ticket = await res.json();
    toast('工单创建成功');
    document.getElementById('formTitle').value = '';
    document.getElementById('formDesc').value = '';
    hideCreateForm();
    await loadTickets();
    selectTicket(ticket.id);
  } catch (e) {
    toast('网络错误: ' + e.message, 'error');
  }
}

// ============================================================
// 加载工单列表
// ============================================================
async function loadTickets() {
  try {
    const res = await fetch('/api/tickets');
    tickets = await res.json();
    renderTicketList();
  } catch (e) {
    console.error('loadTickets error:', e);
  }
}

function renderTicketList() {
  const el = document.getElementById('ticketList');
  if (tickets.length === 0) {
    el.innerHTML = '<div class="empty-state">暂无工单，点击「新建」创建</div>';
    return;
  }
  el.innerHTML = tickets.map(t => {
    const statusClass = t.status;
    const isActive = t.id === currentTicketId ? 'active' : '';
    const priorityLabel = { low: '低', medium: '中', high: '高', urgent: '紧急' }[t.customer_priority] || '中';
    return `<div class="ticket-card ${isActive}" onclick="selectTicket('${t.id}')">
      <div class="ticket-card-title">${escHtml(t.title)}</div>
      <div class="ticket-card-meta">
        <span class="status-tag ${statusClass}">${statusLabel(t.status)}</span>
        <span>${escHtml(t.customer_name)}</span>
        <span>${t.created_at}</span>
      </div>
      <div class="ticket-card-desc">${escHtml(truncate(t.description, 60))}</div>
    </div>`;
  }).join('');
}

function statusLabel(s) {
  const map = {
    pending: '待处理', classified: '已分类', assigning: '分派中',
    assigned: '已分派', analyzing: '分析中', analyzed: '已分析',
    resolved: '已解决', closed: '已关闭',
  };
  return map[s] || s;
}

// ============================================================
// 选择工单
// ============================================================
async function selectTicket(id) {
  currentTicketId = id;
  renderTicketList();

  try {
    const res = await fetch(`/api/tickets/${id}`);
    const t = await res.json();
    showTicketDetail(t);
  } catch (e) {
    toast('加载工单详情失败', 'error');
  }
}

function showTicketDetail(t) {
  document.getElementById('welcomeView').classList.add('hidden');
  document.getElementById('createForm').classList.add('hidden');
  const detail = document.getElementById('ticketDetail');
  detail.classList.remove('hidden');

  document.getElementById('detailTitle').textContent = t.title;

  const statusEl = document.getElementById('detailStatus');
  statusEl.textContent = statusLabel(t.status);
  statusEl.className = 'status-tag ' + t.status;

  document.getElementById('detailCustomer').textContent = '👤 ' + t.customer_name;

  const pri = t.customer_priority;
  const priLabel = { low: '🟢 低', medium: '🟡 中', high: '🟠 高', urgent: '🔴 紧急' }[pri] || pri;
  document.getElementById('detailPriority').innerHTML = `<span class="priority-tag ${pri}">${priLabel}</span>`;

  document.getElementById('detailTime').textContent = '🕐 ' + t.created_at;
  document.getElementById('detailDesc').textContent = t.description;

  // 填充各 tab
  // 分派结果
  document.getElementById('resCategory').textContent = t.category || '—';
  document.getElementById('resTeam').textContent = t.assigned_team || '—';
  document.getElementById('resAgent').textContent = t.assigned_agent || '—';

  // Agent 对话
  const allReasoning = [
    ...(t.assignment_reasoning || []),
    ...(t.analysis_reasoning || []),
    ...(t.solution_reasoning || []),
  ];
  renderAgentLog(allReasoning);

  // 根因分析
  renderAnalysis(t);

  // 解决方案
  renderSolution(t);

  // 重置到分派 tab
  switchTab('assign');
}

// ============================================================
// Agent 对话日志渲染
// ============================================================
function renderAgentLog(messages) {
  const el = document.getElementById('agentLog');
  if (!messages || messages.length === 0) {
    el.innerHTML = '<div class="empty-log">等待 Agent 执行...</div>';
    return;
  }
  el.innerHTML = messages.map(m => {
    const agent = m.agent || '';
    const role = m.role || '';
    const content = m.content || '';
    const ts = m.timestamp || '';
    // 根据 agent 名称添加 class
    let cls = '';
    if (agent.includes('DataCollector')) cls = 'data';
    else if (agent.includes('RCAgent') || agent.includes('分析')) cls = 'analysis';
    else if (agent.includes('Review') || agent.includes('评审')) cls = 'review';
    else if (agent.includes('异常') || agent.includes('错误')) cls = 'error';

    return `<div class="agent-msg ${cls}">
      <div class="agent-msg-header"><strong>${escHtml(agent)}</strong> · ${escHtml(role)}${ts ? ' · ' + ts : ''}</div>
      <div class="agent-msg-body">${renderContent(content)}</div>
    </div>`;
  }).join('');
}

function renderContent(text) {
  // 把 **text** 转成 <strong>text</strong>
  return escHtml(text)
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>');
}

// ============================================================
// 根因分析渲染
// ============================================================
function renderAnalysis(t) {
  const el = document.getElementById('analysisReport');
  if (!t.root_cause) {
    el.innerHTML = '<div class="empty-log">等待根因分析...</div>';
    return;
  }
  const steps = t.analysis_reasoning || [];
  // 提取 analysis_steps 字段
  let analysisSteps = [];
  for (const s of steps) {
    if (s.agent === 'RCAgent' && s.content && s.content.includes('Q1:')) {
      // 解析出 steps
      const lines = s.content.split('\n').filter(l => l.trim().startsWith('Q'));
      analysisSteps = lines.map(l => l.trim());
    }
  }

  el.innerHTML = `
    <div class="analysis-card">
      <h4>🎯 根因</h4>
      <p><strong>${escHtml(t.root_cause)}</strong></p>
    </div>
    <div class="analysis-card">
      <h4>📝 详细分析</h4>
      <p>${escHtml(t.root_cause_detail || '')}</p>
    </div>
    ${analysisSteps.length ? `<div class="analysis-card">
      <h4>🔗 5-Why 分析链</h4>
      ${analysisSteps.map(s => `<div class="step-item">${escHtml(s)}</div>`).join('')}
    </div>` : ''}
    <div class="analysis-card">
      <h4>📊 影响评估</h4>
      <p>${escHtml(t.impact_analysis || '')}</p>
    </div>
  `;
}

// ============================================================
// 解决方案渲染
// ============================================================
function renderSolution(t) {
  const el = document.getElementById('solutionReport');
  if (!t.solution) {
    el.innerHTML = '<div class="empty-log">等待生成方案...</div>';
    return;
  }
  const steps = t.solution_steps || [];
  el.innerHTML = `
    <div class="solution-card">
      <h4>💡 推荐方案</h4>
      <p><strong>${escHtml(t.solution)}</strong></p>
    </div>
    <div class="solution-card">
      <h4>📋 执行步骤</h4>
      ${steps.map(s => `<div class="step-item">${escHtml(s)}</div>`).join('')}
      ${t.estimated_fix_time ? `<div class="eta">⏱ 预计修复时间: ${escHtml(t.estimated_fix_time)}</div>` : ''}
    </div>
  `;
}

// ============================================================
// Tab 切换
// ============================================================
function switchTab(name) {
  document.querySelectorAll('.tab').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));

  const tabMap = {
    assign: 'tabAssign',
    agent: 'tabAgent',
    analysis: 'tabAnalysis',
    solution: 'tabSolution',
  };
  const contentId = tabMap[name];
  if (contentId) {
    document.getElementById(contentId).classList.remove('hidden');
    // highlight tab
    document.querySelector(`.tab[data-tab="${name}"]`)?.classList.add('active');
  }
}

// ============================================================
// Agent 流程操作
// ============================================================

async function runPipeline() {
  if (!currentTicketId) return;
  if (!await checkConfig()) return;

  const btn = document.getElementById('btnPipeline');
  btn.disabled = true;
  btn.innerHTML = '<span class="loading"></span> 处理中...';

  try {
    const res = await fetch(`/api/tickets/${currentTicketId}/pipeline`, { method: 'POST' });
    if (!res.ok) { toast('处理失败: ' + (await res.text()), 'error'); return; }
    const t = await res.json();
    toast('全流程执行完成');
    await loadTickets();
    showTicketDetail(t);
    switchTab('analysis');
  } catch (e) {
    toast('网络错误: ' + e.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '▶ 一键全流程';
  }
}

async function runClassify() {
  if (!currentTicketId) return;
  if (!await checkConfig()) return;
  await runAgentStep(`/api/tickets/${currentTicketId}/classify`, '①');
}

async function runAssign() {
  if (!currentTicketId) return;
  if (!await checkConfig()) return;
  await runAgentStep(`/api/tickets/${currentTicketId}/assign`, '②');
}

async function runAnalyze() {
  if (!currentTicketId) return;
  if (!await checkConfig()) return;
  await runAgentStep(`/api/tickets/${currentTicketId}/analyze`, '③');
}

async function runResolve() {
  if (!currentTicketId) return;
  if (!await checkConfig()) return;
  await runAgentStep(`/api/tickets/${currentTicketId}/resolve`, '④');
}

async function runAgentStep(url, label) {
  const res = await fetch(url, { method: 'POST' });
  if (!res.ok) { toast(`${label} 失败: ` + (await res.text()), 'error'); return; }
  const result = await res.json();
  toast(`${label} 完成`);
  await loadTickets();
  // 重新加载详情
  const detailRes = await fetch(`/api/tickets/${currentTicketId}`);
  const t = await detailRes.json();
  showTicketDetail(t);
}

// ============================================================
// LLM 配置
// ============================================================
async function loadConfig() {
  try {
    const res = await fetch('/api/config');
    const cfg = await res.json();
    document.getElementById('cfgBaseUrl').value = cfg.base_url || 'https://api.deepseek.com/v1';
    document.getElementById('cfgTemperature').value = cfg.temperature || 0.3;
    updateStatusBadge(cfg.configured);
    // 用已有的模型值填充下拉
    const sel = document.getElementById('cfgModel');
    const currentVal = cfg.model || 'deepseek-v4-flash';
    if (sel.querySelector(`option[value="${currentVal}"]`)) {
      sel.value = currentVal;
    } else {
      // 如果当前模型不在下拉选项中，添加它
      const opt = document.createElement('option');
      opt.value = currentVal;
      opt.textContent = currentVal;
      sel.appendChild(opt);
      sel.value = currentVal;
    }
  } catch (e) {
    console.error('loadConfig error:', e);
  }
}

async function detectModels() {
  const apiKey = document.getElementById('cfgApiKey').value;
  const baseUrl = document.getElementById('cfgBaseUrl').value;
  if (!apiKey) { toast('请先填写 API Key', 'error'); return; }

  const btn = document.getElementById('btnDetectModels');
  const sel = document.getElementById('cfgModel');
  btn.disabled = true;
  btn.textContent = '检测中...';
  sel.innerHTML = '<option value="">正在检测可用模型...</option>';

  try {
    const res = await fetch('/api/models', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: apiKey, base_url: baseUrl }),
    });
    if (!res.ok) {
      const err = await res.json();
      sel.innerHTML = '<option value="">检测失败: ' + (err.detail || '未知错误') + '</option>';
      toast('检测失败', 'error');
      return;
    }
    const data = await res.json();
    const models = data.models || [];
    if (models.length === 0) {
      sel.innerHTML = '<option value="">未找到可用模型</option>';
      toast('未找到可用模型', 'error');
      return;
    }
    sel.innerHTML = models.map(m => `<option value="${m}">${m}</option>`).join('');
    // 自动选中常用模型
    if (models.includes('deepseek-v4-flash')) sel.value = 'deepseek-v4-flash';
    else if (models.includes('deepseek-chat')) sel.value = 'deepseek-chat';
    else if (models.includes('gpt-4o-mini')) sel.value = 'gpt-4o-mini';
    else sel.value = models[0];
    toast(`检测到 ${models.length} 个可用模型`);
  } catch (e) {
    sel.innerHTML = '<option value="">网络错误: ' + e.message + '</option>';
    toast('网络错误: ' + e.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = '🔄 检测';
  }
}

async function checkConfig() {
  try {
    const res = await fetch('/api/config');
    const cfg = await res.json();
    if (!cfg.configured) {
      toast('请先在设置中配置 LLM API', 'error');
      openSettings();
      return false;
    }
    return true;
  } catch (e) {
    toast('无法检查配置', 'error');
    return false;
  }
}

function openSettings() {
  document.getElementById('settingsModal').classList.remove('hidden');
  loadConfig();
}

function closeSettings() {
  document.getElementById('settingsModal').classList.add('hidden');
  document.getElementById('testResult').textContent = '';
}

async function saveConfig() {
  const data = {
    api_key: document.getElementById('cfgApiKey').value,
    base_url: document.getElementById('cfgBaseUrl').value,
    model: document.getElementById('cfgModel').value,
    temperature: parseFloat(document.getElementById('cfgTemperature').value) || 0.3,
  };
  try {
    const res = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) { toast('保存失败', 'error'); return; }
    toast('配置已保存');
    await loadConfig();
    closeSettings();
  } catch (e) {
    toast('网络错误: ' + e.message, 'error');
  }
}

async function testConnection() {
  const btn = document.querySelector('.modal-footer .btn-outline');
  btn.disabled = true;
  btn.textContent = '测试中...';

  // 先保存当前输入的配置
  const data = {
    api_key: document.getElementById('cfgApiKey').value,
    base_url: document.getElementById('cfgBaseUrl').value,
    model: document.getElementById('cfgModel').value,
    temperature: parseFloat(document.getElementById('cfgTemperature').value) || 0.3,
  };
  await fetch('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });

  try {
    const res = await fetch('/api/config/test', { method: 'POST' });
    const result = await res.json();
    if (res.ok) {
      document.getElementById('testResult').textContent = '✅ ' + result.message;
      updateStatusBadge(true);
    } else {
      document.getElementById('testResult').textContent = '❌ ' + (result.detail || '连接失败');
      updateStatusBadge(false);
    }
  } catch (e) {
    document.getElementById('testResult').textContent = '❌ 网络错误: ' + e.message;
  } finally {
    btn.disabled = false;
    btn.textContent = '🔌 测试连接';
  }
}

function updateStatusBadge(configured) {
  const el = document.getElementById('statusBadge');
  if (configured) {
    el.innerHTML = '🟢 已连接';
  } else {
    el.innerHTML = '⚪ 未配置';
  }
}

// ============================================================
// 工具函数
// ============================================================
function escHtml(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

function truncate(s, n) {
  if (!s) return '';
  return s.length > n ? s.slice(0, n) + '...' : s;
}
