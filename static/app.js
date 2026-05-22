/* ═══════════════════════════════════════════════════════════
   PROJECT CMD — Frontend Logic
   ═══════════════════════════════════════════════════════════ */

const API = '';  // same origin

// ── Chart.js 全局配置 ──
Chart.defaults.color = '#94a3b8';
Chart.defaults.font.family = "'JetBrains Mono', monospace";
Chart.defaults.font.size = 11;

// ── 图表实例 ──
let stabilityChart = null;
let complexityChart = null;
let langChart = null;

// ── DOM 引用 ──
const $ = (sel) => document.querySelector(sel);
const scanInput    = $('#scanInput');
const scanBtn      = $('#scanBtn');
const statusDot    = $('#statusDot');
const statusLabel  = $('#statusLabel');
const loading      = $('#loadingOverlay');
const loadingText  = $('#loadingText');
const aiOutput     = $('#aiOutput');
const taskProgress = $('#taskProgress');
const progressLabel = $('#progressLabel');
const progressSteps = $('#progressSteps');
const progressFill  = $('#progressFill');

// ════════════════════════════════════════════════════════════
//  API 调用
// ════════════════════════════════════════════════════════════

async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

// ════════════════════════════════════════════════════════════
//  按钮状态管理
// ════════════════════════════════════════════════════════════

function setAIButtonsEnabled(enabled) {
  document.querySelectorAll('.ai-btn').forEach(btn => {
    btn.disabled = !enabled;
  });
  const changeInput = $('#changeInput');
  if (changeInput) changeInput.disabled = !enabled;
}

function setAIButtonsRunning(running) {
  document.querySelectorAll('.ai-btn').forEach(btn => {
    btn.disabled = running;
  });
  const changeInput = $('#changeInput');
  if (changeInput) changeInput.disabled = running;
}

// ════════════════════════════════════════════════════════════
//  进度条
// ════════════════════════════════════════════════════════════

function showProgress(label) {
  progressLabel.textContent = label;
  progressSteps.textContent = '';
  progressFill.style.width = '0%';
  taskProgress.classList.add('active');
}

function updateProgress(steps) {
  if (steps.length > 0) {
    progressSteps.textContent = steps[steps.length - 1];
    progressFill.style.width = Math.min(90, steps.length * 30) + '%';
  }
}

function hideProgress() {
  progressFill.style.width = '100%';
  setTimeout(() => {
    taskProgress.classList.remove('active');
  }, 500);
}

// ════════════════════════════════════════════════════════════
//  任务轮询
// ════════════════════════════════════════════════════════════

async function pollTaskStatus() {
  while (true) {
    await new Promise(r => setTimeout(r, 1000));
    try {
      const status = await apiFetch('/api/task/status');
      updateProgress(status.progress || []);
      if (!status.running) {
        if (status.error) throw new Error(status.error);
        return status.result;
      }
    } catch (e) {
      if (e.message && !e.message.includes('fetch')) throw e;
    }
  }
}

// ════════════════════════════════════════════════════════════
//  扫描项目
// ════════════════════════════════════════════════════════════

async function scanProject(path) {
  if (!path) return;
  showLoading('正在扫描项目...');
  setStatus('scanning', '扫描中...');

  try {
    const summary = await apiFetch('/api/scan', {
      method: 'POST',
      body: JSON.stringify({ path }),
    });

    // 加载黑板数据
    const bb = await apiFetch('/api/blackboard');

    updateOverviewCards(summary);
    updateCharts(bb);
    updateArchitecture(bb);
    updateIssues(bb);

    // 加载热点
    const hotspots = await apiFetch('/api/hotspots?top_n=10');
    updateHotspots(hotspots);

    setStatus('online', summary.project || '已连接');
    appendAI('项目扫描完成', `项目 "${summary.project}" 扫描完成。\n文件: ${summary.files}  行数: ${summary.lines}  模块: ${summary.modules}\n稳定性评分: ${summary.stability_score?.toFixed(1) || '--'}  风险等级: ${summary.risk_level || '--'}`);

    // 启用 AI 分析按钮
    setAIButtonsEnabled(true);
  } catch (e) {
    setStatus('offline', '扫描失败');
    appendAI('扫描失败', e.message, true);
  } finally {
    hideLoading();
  }
}

// ════════════════════════════════════════════════════════════
//  Agent 分析（非阻塞）
// ════════════════════════════════════════════════════════════

async function runAgent(endpoint, label) {
  setAIButtonsRunning(true);
  showProgress(label);
  try {
    // 启动后台任务
    await apiFetch(endpoint, { method: 'POST' });
    // 轮询等待完成
    const result = await pollTaskStatus();
    // 显示结果
    appendAI(label, result || '分析完成');
    // 刷新黑板数据
    const bb = await apiFetch('/api/blackboard');
    updateCharts(bb);
    updateArchitecture(bb);
    updateIssues(bb);
    const hotspots = await apiFetch('/api/hotspots?top_n=10');
    updateHotspots(hotspots);
  } catch (e) {
    appendAI(label + ' 失败', e.message, true);
  } finally {
    hideProgress();
    setAIButtonsRunning(false);
  }
}

async function runChangeAnalysis(desc) {
  if (!desc) return;
  setAIButtonsRunning(true);
  showProgress('变更影响分析');
  try {
    await apiFetch('/api/analyze/change', {
      method: 'POST',
      body: JSON.stringify({ description: desc }),
    });
    const result = await pollTaskStatus();
    appendAI('变更影响分析', result || '分析完成');
  } catch (e) {
    appendAI('变更分析失败', e.message, true);
  } finally {
    hideProgress();
    setAIButtonsRunning(false);
  }
}

async function generateReport() {
  showLoading('正在生成报告...');
  try {
    const data = await apiFetch('/api/report');
    // 尝试保存
    try {
      await apiFetch('/api/report/save', {
        method: 'POST',
        body: JSON.stringify({ content: data.content }),
      });
    } catch (_) {}

    appendAI('分析报告', data.content);
  } catch (e) {
    appendAI('报告生成失败', e.message, true);
  } finally {
    hideLoading();
  }
}

// ════════════════════════════════════════════════════════════
//  UI 更新
// ════════════════════════════════════════════════════════════

function updateOverviewCards(summary) {
  $('#mFiles').textContent = summary.files ?? '--';
  $('#mLines').textContent = summary.lines ? summary.lines.toLocaleString() : '--';
  $('#mFuncs').textContent = summary.modules ?? '--';
  // issues 数量从黑板获取
}

function updateCharts(bb) {
  // 更新概览卡片的 issues
  if (bb.code) {
    $('#mIssues').textContent = bb.code.issue_count ?? '--';
  }

  // ── 稳定性雷达图 ──
  if (bb.stability) {
    const dims = bb.stability.dimensions || {};
    const labels = Object.keys(dims).map(k => {
      const map = { code_quality: '代码质量', architecture: '架构', functionality: '功能' };
      return map[k] || k;
    });
    const values = Object.values(dims);

    if (stabilityChart) stabilityChart.destroy();
    stabilityChart = new Chart($('#stabilityChart'), {
      type: 'radar',
      data: {
        labels,
        datasets: [{
          label: '评分',
          data: values,
          backgroundColor: 'rgba(6, 182, 212, 0.15)',
          borderColor: '#22d3ee',
          borderWidth: 2,
          pointBackgroundColor: '#22d3ee',
          pointBorderColor: '#22d3ee',
          pointRadius: 4,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            beginAtZero: true,
            max: 100,
            ticks: { stepSize: 20, display: false },
            grid: { color: 'rgba(148, 163, 184, 0.1)' },
            pointLabels: { color: '#cbd5e1', font: { size: 12 } },
          },
        },
        plugins: { legend: { display: false } },
      },
    });
  }

  // ── 复杂度分布柱状图 ──
  if (bb.code && bb.code.complexity_distribution) {
    const dist = bb.code.complexity_distribution;
    const labels = Object.keys(dist);
    const values = Object.values(dist);
    const colors = labels.map(l => {
      if (l.includes('low') || l.includes('Low') || l.includes('简单')) return '#22c55e';
      if (l.includes('high') || l.includes('High') || l.includes('复杂')) return '#fbbf24';
      if (l.includes('critical') || l.includes('Critical') || l.includes('严重')) return '#ef4444';
      return '#22d3ee';
    });

    if (complexityChart) complexityChart.destroy();
    complexityChart = new Chart($('#complexityChart'), {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: '函数数量',
          data: values,
          backgroundColor: colors.map(c => c + '33'),
          borderColor: colors,
          borderWidth: 1,
          borderRadius: 4,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: 'rgba(148, 163, 184, 0.08)' } },
        },
        plugins: { legend: { display: false } },
      },
    });
  }

  // ── 语言分布饼图 ──
  if (bb.project && bb.project.languages) {
    const langs = bb.project.languages;
    const labels = Object.keys(langs);
    const values = Object.values(langs);
    const palette = ['#22d3ee', '#4ade80', '#fbbf24', '#f87171', '#a78bfa', '#f472b6', '#fb923c'];

    if (langChart) langChart.destroy();
    langChart = new Chart($('#langChart'), {
      type: 'doughnut',
      data: {
        labels,
        datasets: [{
          data: values,
          backgroundColor: palette.slice(0, labels.length).map(c => c + '66'),
          borderColor: palette.slice(0, labels.length),
          borderWidth: 2,
          hoverOffset: 8,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '60%',
        plugins: {
          legend: {
            position: 'right',
            labels: { padding: 12, usePointStyle: true, pointStyleWidth: 8 },
          },
        },
      },
    });
  }
}

function updateArchitecture(bb) {
  if (!bb.arch) {
    $('#couplingBar').style.width = '0%';
    $('#cohesionBar').style.width = '0%';
    $('#debtBar').style.width = '0%';
    $('#couplingVal').textContent = '--';
    $('#cohesionVal').textContent = '--';
    $('#debtVal').textContent = '--';
    $('#antiPatterns').innerHTML = '';
    return;
  }

  const a = bb.arch;

  setMeter('couplingBar', 'couplingVal', a.coupling_score, 100, 'cyan');
  setMeter('cohesionBar', 'cohesionVal', a.cohesion_score, 100, 'green');
  setMeter('debtBar', 'debtVal', a.arch_debt_index, 100, 'amber');

  // 反模式
  const ap = $('#antiPatterns');
  if (a.anti_patterns && a.anti_patterns.length > 0) {
    ap.innerHTML = '<div style="font-size:12px;color:var(--text-500);margin-bottom:8px;">反模式</div>' +
      a.anti_patterns.map(p => `<div class="anti-pattern-item">${p}</div>`).join('');
  } else {
    ap.innerHTML = '<div style="font-size:12px;color:var(--text-500);text-align:center;">未检测到反模式</div>';
  }
}

function setMeter(barId, valId, value, max, colorClass) {
  const pct = Math.min(100, (value / max) * 100);
  const bar = $(`#${barId}`);
  bar.className = `meter-fill ${colorClass}`;
  // 动画延迟
  setTimeout(() => { bar.style.width = pct + '%'; }, 100);
  $(`#${valId}`).textContent = typeof value === 'number' ? value.toFixed(1) : '--';
}

function updateHotspots(hotspots) {
  const list = $('#hotspotList');
  if (!hotspots || hotspots.length === 0) {
    list.innerHTML = '<div class="empty-state">无热点数据</div>';
    return;
  }
  list.innerHTML = hotspots.map((h, i) => {
    const level = h.critical > 0 ? 'critical' : h.warning > 0 ? 'warning' : 'info';
    return `
      <div class="hotspot-item ${level}">
        <span class="hotspot-rank">${i + 1}</span>
        <span class="hotspot-name" title="${h.file}">${h.file}</span>
        <span class="hotspot-score ${level}">${h.score?.toFixed(1) || '--'}</span>
      </div>`;
  }).join('');
}

function updateIssues(bb) {
  const list = $('#issueList');
  if (!bb.code) {
    list.innerHTML = '<div class="empty-state">扫描项目后显示问题</div>';
    return;
  }

  // 从黑板获取问题列表
  const issues = bb.code;
  let html = '';
  if (issues.critical > 0) {
    html += `<div class="issue-item"><span class="issue-severity critical">CRITICAL</span><span class="issue-text">${issues.critical} 个严重问题</span></div>`;
  }
  if (issues.warning > 0) {
    html += `<div class="issue-item"><span class="issue-severity warning">WARNING</span><span class="issue-text">${issues.warning} 个警告</span></div>`;
  }
  if (issues.info > 0) {
    html += `<div class="issue-item"><span class="issue-severity info">INFO</span><span class="issue-text">${issues.info} 个信息提示</span></div>`;
  }
  if (!html) {
    html = '<div class="empty-state">未检测到问题</div>';
  }
  list.innerHTML = html;
}

// ════════════════════════════════════════════════════════════
//  AI 输出
// ════════════════════════════════════════════════════════════

function appendAI(title, content, isError = false) {
  // 移除欢迎信息
  const welcome = aiOutput.querySelector('.ai-welcome');
  if (welcome) welcome.remove();

  const div = document.createElement('div');
  div.className = 'ai-message';
  div.innerHTML = `<h4 style="${isError ? 'color:var(--red-400)' : ''}">${title}</h4><pre>${escapeHtml(content)}</pre>`;
  aiOutput.appendChild(div);
  aiOutput.scrollTop = aiOutput.scrollHeight;
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// ════════════════════════════════════════════════════════════
//  状态 & Loading
// ════════════════════════════════════════════════════════════

function setStatus(state, label) {
  statusDot.className = 'status-indicator ' + (state === 'online' ? 'online' : state === 'scanning' ? 'scanning' : '');
  statusLabel.textContent = label;
}

function showLoading(text) {
  loadingText.textContent = text || '正在处理...';
  loading.classList.add('active');
}

function hideLoading() {
  loading.classList.remove('active');
}

// ════════════════════════════════════════════════════════════
//  事件绑定
// ════════════════════════════════════════════════════════════

scanBtn.addEventListener('click', () => scanProject(scanInput.value.trim()));
scanInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') scanProject(scanInput.value.trim());
});

$('#btnAnalyze').addEventListener('click', () => runAgent('/api/analyze', '全面洞察'));
$('#btnCode').addEventListener('click', () => runAgent('/api/analyze/code', '代码建议'));
$('#btnArch').addEventListener('click', () => runAgent('/api/analyze/arch', '架构建议'));
$('#btnStability').addEventListener('click', () => runAgent('/api/analyze/stability', '风险建议'));
$('#btnChange').addEventListener('click', () => runChangeAnalysis($('#changeInput').value.trim()));
$('#changeInput').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') runChangeAnalysis($('#changeInput').value.trim());
});
$('#btnReport').addEventListener('click', generateReport);
$('#btnClear').addEventListener('click', () => {
  aiOutput.innerHTML = '<div class="ai-welcome"><p>输出已清空</p></div>';
});

// ════════════════════════════════════════════════════════════
//  初始化
// ════════════════════════════════════════════════════════════

(async function init() {
  try {
    const status = await apiFetch('/api/status');
    if (status.has_project && status.current_path) {
      scanInput.value = status.current_path;
      setStatus('online', status.project_name || '已连接');
      setAIButtonsEnabled(true);
      // 加载已有数据
      const bb = await apiFetch('/api/blackboard');
      updateCharts(bb);
      updateArchitecture(bb);
      updateIssues(bb);
      try {
        const hotspots = await apiFetch('/api/hotspots?top_n=10');
        updateHotspots(hotspots);
      } catch (_) {}
    } else {
      setStatus('', '未连接');
    }
  } catch (_) {
    setStatus('', '服务未启动');
  }
})();
