/* ══ State ═══════════════════════════════════════════════════════════════════ */
const state = {
  mode: null,
  urgent: true,
  results: null,
  marketData: null,
  intlData: null,
  currentRole: null,
  allJobs: [],
  seekerConvos: [],
  activeChatId: null,
  activeChatName: '',
};

/* ══ Init ════════════════════════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
  renderNavUser();
  loadJobsBoard();
  loadSeekerTrends();
  initSeekerSocket();
});

/* ══ Nav User ════════════════════════════════════════════════════════════════ */
function renderNavUser() {
  const area = document.getElementById('nav-user-area');
  if (!area) return;
  if (SEEKER_USER) {
    area.innerHTML = `
      <div class="nav-user-chip">
        <div class="nav-avatar">${SEEKER_USER.name.charAt(0)}</div>
        <span>${SEEKER_USER.name}</span>
      </div>
      <button class="nav-logout-btn" onclick="doLogout()"><i class="fa-solid fa-right-from-bracket"></i> 登出</button>`;
  } else {
    area.innerHTML = `<a class="nav-login-btn" href="/"><i class="fa-solid fa-right-to-bracket"></i> 登入 / 註冊</a>`;
  }
}

async function doLogout() {
  await fetch('/api/auth/logout', { method: 'POST' });
  window.location.href = '/';
}

/* ══ Main Tab Switching ══════════════════════════════════════════════════════ */
function switchMainTab(name, el) {
  document.querySelectorAll('.main-section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.tnav-link').forEach(l => l.classList.remove('active'));
  document.getElementById('main-' + name).classList.add('active');
  if (el) el.classList.add('active');
  window.scrollTo(0, 0);
  if (name === 'myapps')   loadMyApplications();
  if (name === 'messages') loadSeekerConversations();
}

/* ══ Jobs Board ══════════════════════════════════════════════════════════════ */
async function loadJobsBoard() {
  try {
    const jobs = await fetch('/api/jobs').then(r => r.json());
    state.allJobs = jobs;
    renderJobs(jobs);
  } catch (e) {
    document.getElementById('jobs-list').innerHTML = '<div class="jobs-empty"><i class="fa-solid fa-triangle-exclamation"></i><p>載入失敗</p></div>';
  }
}

function filterJobs() {
  const q    = document.getElementById('job-search-input').value.toLowerCase();
  const loc  = document.getElementById('filter-location').value;
  const type = document.getElementById('filter-type').value;
  let jobs = state.allJobs;
  if (q)    jobs = jobs.filter(j => j.title.toLowerCase().includes(q) || (j.company_display_name||'').toLowerCase().includes(q));
  if (loc)  jobs = jobs.filter(j => j.location === loc);
  if (type) jobs = jobs.filter(j => j.job_type === type);
  renderJobs(jobs);
}

function renderJobs(jobs) {
  const container = document.getElementById('jobs-list');
  if (!jobs.length) {
    container.innerHTML = '<div class="jobs-empty"><i class="fa-solid fa-search"></i><p>沒有符合條件的職缺</p></div>';
    return;
  }
  container.innerHTML = jobs.map(j => {
    const typeLabel = {full_time:'全職','full-time':'全職',part_time:'兼職','part-time':'兼職',contract:'約聘',intern:'實習'}[j.job_type] || j.job_type;
    const salary = j.salary_min ? `NT$${j.salary_min.toLocaleString()}–${j.salary_max.toLocaleString()}` : '薪資面議';
    return `
      <div class="job-card" onclick='openJobDetail(${JSON.stringify(j).replace(/'/g,"&#39;")})'>
        <div class="job-card-header">
          <div class="job-company-avatar">${(j.company_display_name||'?').charAt(0)}</div>
          <div class="job-card-info">
            <div class="job-title">${escHtml(j.title)}</div>
            <div class="job-company">${escHtml(j.company_display_name||'')}
              ${j.industry ? `<span class="job-industry">${escHtml(j.industry)}</span>` : ''}
            </div>
          </div>
        </div>
        <div class="job-card-meta">
          <span class="jmeta"><i class="fa-solid fa-location-dot"></i> ${escHtml(j.location||'')}</span>
          <span class="jmeta"><i class="fa-solid fa-dollar-sign"></i> ${salary}</span>
          <span class="jmeta jtype">${typeLabel}</span>
        </div>
        ${j.description ? `<div class="job-desc-preview">${escHtml(j.description).substring(0,80)}${j.description.length>80?'...':''}</div>` : ''}
        <div class="job-card-footer">
          <button class="apply-btn" onclick="event.stopPropagation(); openApplyModal(${j.id},'${escHtml(j.title)}')">
            <i class="fa-solid fa-paper-plane"></i> 立即應徵
          </button>
          <button class="msg-company-btn" onclick="event.stopPropagation(); openCompanyChat(${j.company_id},'${escHtml(j.company_display_name||'')}')">
            <i class="fa-solid fa-message"></i> 詢問
          </button>
        </div>
      </div>`;
  }).join('');
}

function openJobDetail(job) {
  const salary = job.salary_min ? `NT$${job.salary_min.toLocaleString()}–${job.salary_max.toLocaleString()}` : '薪資面議';
  const typeLabel = {full_time:'全職','full-time':'全職',part_time:'兼職','part-time':'兼職',contract:'約聘',intern:'實習'}[job.job_type] || job.job_type;
  document.getElementById('job-modal-title').textContent = job.title;
  document.getElementById('job-modal-body').innerHTML = `
    <div class="jd-company-row">
      <div class="jd-company-avatar">${(job.company_display_name||'?').charAt(0)}</div>
      <div>
        <div class="jd-company-name">${escHtml(job.company_display_name||'')}</div>
        ${job.industry ? `<div class="jd-industry">${escHtml(job.industry)}</div>` : ''}
      </div>
    </div>
    <div class="jd-meta-grid">
      <div class="jd-meta"><i class="fa-solid fa-location-dot"></i> ${escHtml(job.location||'')}</div>
      <div class="jd-meta"><i class="fa-solid fa-dollar-sign"></i> ${salary}/月</div>
      <div class="jd-meta"><i class="fa-solid fa-briefcase"></i> ${typeLabel}</div>
      ${job.company_size ? `<div class="jd-meta"><i class="fa-solid fa-users"></i> ${escHtml(job.company_size)}</div>` : ''}
    </div>
    ${job.description ? `<div class="jd-section"><div class="jd-label">職缺描述</div><p>${escHtml(job.description)}</p></div>` : ''}
    ${job.requirements ? `<div class="jd-section"><div class="jd-label">應徵條件</div><p>${escHtml(job.requirements)}</p></div>` : ''}
    <div class="jd-actions">
      <button class="s-btn-primary" onclick="closeJobDetailModal(); openApplyModal(${job.id},'${escHtml(job.title)}')">
        <i class="fa-solid fa-paper-plane"></i> 立即應徵
      </button>
      <button class="s-btn-outline" onclick="closeJobDetailModal(); openCompanyChat(${job.company_id},'${escHtml(job.company_display_name||'')}')">
        <i class="fa-solid fa-message"></i> 詢問企業
      </button>
    </div>`;
  document.getElementById('job-detail-modal').classList.remove('hidden');
}

function closeJobDetailModal() {
  document.getElementById('job-detail-modal').classList.add('hidden');
}

function openApplyModal(jobId, title) {
  if (!SEEKER_USER) {
    showToast('請先登入才能應徵');
    window.location.href = '/';
    return;
  }
  document.getElementById('apply-job-id').value      = jobId;
  document.getElementById('apply-job-title').textContent = title;
  document.getElementById('apply-cover').value       = '';
  document.getElementById('apply-modal').classList.remove('hidden');
}

async function submitApplication() {
  const jobId  = document.getElementById('apply-job-id').value;
  const letter = document.getElementById('apply-cover').value.trim();
  const res = await fetch('/api/apply', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ job_id: parseInt(jobId), cover_letter: letter })
  });
  const data = await res.json();
  document.getElementById('apply-modal').classList.add('hidden');
  if (res.ok) showToast('應徵成功！企業會盡快與您聯繫');
  else showToast(data.error || '應徵失敗');
}

/* ══ My Applications ═════════════════════════════════════════════════════════ */
async function loadMyApplications() {
  if (!SEEKER_USER) {
    document.getElementById('myapps-list').innerHTML = '<div class="login-prompt"><i class="fa-solid fa-user"></i><p>請先登入查看應徵記錄</p><a href="/" class="s-btn-primary">前往登入</a></div>';
    return;
  }
  const apps = await fetch('/api/my-applications').then(r => r.json());
  if (!apps.length) {
    document.getElementById('myapps-list').innerHTML = '<div class="jobs-empty"><i class="fa-solid fa-file-lines"></i><p>尚無應徵記錄，去找工作吧！</p></div>';
    return;
  }
  const statusLabels = {pending:'待審核',viewed:'已查看',interview:'邀請面試',accepted:'已錄取',rejected:'不適合'};
  document.getElementById('myapps-list').innerHTML = `
    <div class="myapps-grid">
      ${apps.map(a => {
        const salary = a.salary_min ? `NT$${a.salary_min.toLocaleString()}–${a.salary_max.toLocaleString()}` : '薪資面議';
        return `
          <div class="myapp-card">
            <div class="myapp-company">${escHtml(a.company_name)}</div>
            <div class="myapp-title">${escHtml(a.job_title)}</div>
            <div class="myapp-meta">
              <span><i class="fa-solid fa-location-dot"></i> ${escHtml(a.location||'')}</span>
              <span><i class="fa-solid fa-dollar-sign"></i> ${salary}</span>
            </div>
            <div class="myapp-footer">
              <span class="myapp-status myapp-${a.status}">${statusLabels[a.status]||a.status}</span>
              <span class="myapp-date">${new Date(a.applied_at).toLocaleDateString('zh-TW')}</span>
            </div>
          </div>`;
      }).join('')}
    </div>`;
}

/* ══ Seeker Messaging ════════════════════════════════════════════════════════ */
let seekerSocket;
function initSeekerSocket() {
  if (!SEEKER_USER) return;
  seekerSocket = io({ auth: { user_id: SEEKER_USER.id } });
  seekerSocket.on('new_message', data => {
    const isFromOther = data.sender_id !== SEEKER_USER.id;

    // 浮動聊天視窗
    const floatVisible = !document.getElementById('float-chat').classList.contains('hidden');
    const isFloatChat  = floatChatId === data.sender_id || floatChatId === data.receiver_id;
    if (isFloatChat) {
      const container = document.getElementById('float-chat-messages');
      if (container) {
        const empty = container.querySelector('.float-chat-empty');
        if (empty) empty.remove();
        container.insertAdjacentHTML('beforeend', renderFloatMsg(data));
        scrollFloatChat();
      }
      // 最小化時顯示預覽
      if (!floatVisible && isFromOther) {
        document.getElementById('float-mini-msg').textContent = data.content.substring(0, 28);
      }
    }

    // 訊息分頁的對話列表
    if (state.activeChatId === data.sender_id || state.activeChatId === data.receiver_id) {
      appendSeekerMessage(data);
    }

    if (isFromOther && !isFloatChat) {
      updateSeekerUnread(1);
      showToast(`${data.sender_name}：${data.content.substring(0,30)}${data.content.length>30?'...':''}`);
    }

    loadSeekerConversations();
  });
  seekerSocket.on('application_status_update', data => {
    showToast(`您的應徵狀態已更新：${data.label}`);
  });
  seekerSocket.on('messages_read', data => {
    if (state.activeChatId === data.reader_id) {
      document.querySelectorAll('#s-chat-messages .s-msg-row.me .read-status').forEach(el => {
        el.textContent = ' 已讀';
      });
    }
  });
}

async function loadSeekerConversations() {
  if (!SEEKER_USER) {
    document.getElementById('s-conv-list').innerHTML = '<div class="s-empty-msg"><i class="fa-solid fa-lock"></i><p>請先登入</p></div>';
    return;
  }
  const convos = await fetch('/api/messages/conversations').then(r => r.json());
  state.seekerConvos = convos;
  renderSeekerConvos(convos);
}

function renderSeekerConvos(convos) {
  if (!convos.length) {
    document.getElementById('s-conv-list').innerHTML = '<div class="s-empty-msg"><i class="fa-solid fa-comments"></i><p>尚無訊息</p></div>';
    return;
  }
  document.getElementById('s-conv-list').innerHTML = convos.map(c => `
    <div class="s-conv-item ${state.activeChatId === c.other_id ? 'active' : ''}" onclick="openSeekerChat(${c.other_id},'${escHtml(c.other_name)}')">
      <div class="s-conv-avatar">${c.other_name.charAt(0)}</div>
      <div class="s-conv-info">
        <div class="s-conv-name">${escHtml(c.other_name)}</div>
        <div class="s-conv-last">${escHtml(c.last_message||'')}</div>
      </div>
      ${c.unread_count ? `<div class="s-conv-unread">${c.unread_count}</div>` : ''}
    </div>`).join('');
}

function filterSeekerConvos() {
  const q = document.getElementById('s-conv-search').value.toLowerCase();
  renderSeekerConvos(state.seekerConvos.filter(c => c.other_name.toLowerCase().includes(q)));
}

async function openSeekerChat(otherId, otherName) {
  state.activeChatId   = otherId;
  state.activeChatName = otherName;
  renderSeekerConvos(state.seekerConvos);

  const msgs = await fetch(`/api/messages/${otherId}`).then(r => r.json());
  document.getElementById('seeker-chat-main').innerHTML = `
    <div class="s-chat-header">
      <div class="s-chat-avatar">${otherName.charAt(0)}</div>
      <div class="s-chat-name">${escHtml(otherName)}</div>
    </div>
    <div class="s-chat-messages" id="s-chat-messages">
      ${msgs.map(m => renderSeekerMsg(m)).join('')}
    </div>
    <div class="s-chat-input-area">
      <input type="text" id="s-chat-input" placeholder="輸入訊息..." onkeydown="if(event.key==='Enter')sendSeekerMsg()">
      <button class="s-send-btn" onclick="sendSeekerMsg()"><i class="fa-solid fa-paper-plane"></i></button>
    </div>`;
  scrollSeekerChat();
  updateSeekerUnread(-999);
}

function renderSeekerMsg(m) {
  const isMe = SEEKER_USER && m.sender_id === SEEKER_USER.id;
  return `<div class="s-msg-row ${isMe ? 'me' : 'them'}">
    ${!isMe ? `<div class="s-msg-avatar">${(m.sender_name||'?').charAt(0)}</div>` : ''}
    <div class="s-msg-bubble">${escHtml(m.content)}
      <div class="s-msg-time">${formatTime(m.created_at)}${isMe ? `<span class="read-status">${m.is_read ? ' 已讀' : ''}</span>` : ''}</div>
    </div>
  </div>`;
}

function appendSeekerMessage(m) {
  const el = document.getElementById('s-chat-messages');
  if (el) { el.insertAdjacentHTML('beforeend', renderSeekerMsg(m)); scrollSeekerChat(); }
}

function sendSeekerMsg() {
  const input = document.getElementById('s-chat-input');
  if (!input) return;
  const content = input.value.trim();
  if (!content || !state.activeChatId || !seekerSocket) return;
  input.value = '';
  seekerSocket.emit('send_message', { receiver_id: state.activeChatId, content });
}

function scrollSeekerChat() {
  const el = document.getElementById('s-chat-messages');
  if (el) setTimeout(() => { el.scrollTop = el.scrollHeight; }, 50);
}

function updateSeekerUnread(delta) {
  const el = document.getElementById('tnav-msg-badge');
  let cur = parseInt(el.textContent) || 0;
  cur = delta === -999 ? 0 : Math.max(0, cur + delta);
  if (cur > 0) { el.style.display = ''; el.textContent = cur; }
  else el.style.display = 'none';
}

function openCompanyChat(companyId, companyName) {
  if (!SEEKER_USER) {
    showToast('請先登入才能發送訊息');
    window.location.href = '/';
    return;
  }
  openFloatChat(companyId, companyName);
}

/* ══ Floating Chat Widget ════════════════════════════════════════════════════ */
let floatChatId   = null;
let floatChatName = '';

async function openFloatChat(companyId, companyName) {
  floatChatId   = companyId;
  floatChatName = companyName;

  const initial = companyName.charAt(0);
  document.getElementById('float-chat-avatar').textContent = initial;
  document.getElementById('float-chat-name').textContent   = companyName;
  document.getElementById('float-mini-avatar').textContent = initial;
  document.getElementById('float-mini-name').textContent   = companyName;

  document.getElementById('float-chat').classList.remove('hidden');
  document.getElementById('float-chat-mini').classList.add('hidden');
  document.getElementById('float-chat-input').focus();

  // Load existing messages
  const msgs = await fetch(`/api/messages/${companyId}`).then(r => r.json());
  const container = document.getElementById('float-chat-messages');
  container.innerHTML = msgs.length
    ? msgs.map(m => renderFloatMsg(m)).join('')
    : '<div class="float-chat-empty"><i class="fa-solid fa-comments"></i><p>傳送訊息開始對話</p></div>';
  scrollFloatChat();
}

function renderFloatMsg(m) {
  const isMe = SEEKER_USER && m.sender_id === SEEKER_USER.id;
  return `<div class="float-msg-row ${isMe ? 'me' : 'them'}">
    ${!isMe ? `<div class="float-msg-avatar">${(m.sender_name||'企').charAt(0)}</div>` : ''}
    <div class="float-msg-bubble">
      ${escHtml(m.content)}
      <div class="float-msg-time">${formatTime(m.created_at)}</div>
    </div>
  </div>`;
}

function sendFloatMsg() {
  const input   = document.getElementById('float-chat-input');
  const content = input.value.trim();
  if (!content || !floatChatId || !seekerSocket) {
    if (!seekerSocket) showToast('連線中，請稍後再試');
    return;
  }
  input.value = '';
  seekerSocket.emit('send_message', { receiver_id: floatChatId, content });
}

function closeFloatChat() {
  document.getElementById('float-chat').classList.add('hidden');
  document.getElementById('float-chat-mini').classList.add('hidden');
  floatChatId = null;
}

function minimizeFloatChat() {
  document.getElementById('float-chat').classList.add('hidden');
  document.getElementById('float-chat-mini').classList.remove('hidden');
  document.getElementById('float-mini-msg').textContent = '點擊繼續對話';
}

function restoreFloatChat() {
  document.getElementById('float-chat').classList.remove('hidden');
  document.getElementById('float-chat-mini').classList.add('hidden');
  scrollFloatChat();
}

function scrollFloatChat() {
  const el = document.getElementById('float-chat-messages');
  if (el) setTimeout(() => { el.scrollTop = el.scrollHeight; }, 50);
}

/* ══ Career Trends (seeker side) ═════════════════════════════════════════════ */
let seekerTrendChart = null;
async function loadSeekerTrends() {
  try {
    const [trends, market] = await Promise.all([
      fetch('/api/career-trends').then(r => r.json()),
      fetch('/api/market-data').then(r => r.json()),
    ]);
    renderSeekerTrends(trends, market);
  } catch (e) { console.error(e); }
}

function renderSeekerTrends(trends, market) {
  document.getElementById('s-trend-cards').innerHTML = trends.trends.map(t => `
    <div class="s-trend-card">
      <div class="s-trend-hot">${'🔥'.repeat(t.hot)}</div>
      <div class="s-trend-role">${t.role}</div>
      <div class="s-trend-growth">${t.yoy_growth} 年增</div>
      <div class="s-trend-salary">${t.avg_salary}/月</div>
      <div class="s-trend-bar-wrap"><div class="s-trend-bar" style="width:${t.demand_score}%"></div></div>
      <div class="s-trend-score">需求指數 ${t.demand_score}</div>
      <div class="s-trend-skills">${t.top_skills.map(s=>`<span class="s-skill-tag">${s}</span>`).join('')}</div>
    </div>`).join('');

  document.getElementById('s-skill-demand').innerHTML = Object.entries(trends.skill_demand)
    .sort((a,b) => b[1]-a[1])
    .map(([skill, score]) => `
      <div class="s-skill-row">
        <div class="s-skill-name">${skill}</div>
        <div class="s-skill-bar-wrap"><div class="s-skill-bar" style="width:${score}%"></div></div>
        <div class="s-skill-score">${score}</div>
      </div>`).join('');

  if (seekerTrendChart) seekerTrendChart.destroy();
  const ctx = document.getElementById('seeker-trend-chart').getContext('2d');
  const cd  = market.chart_data;
  const colors = { 'AI/雲端運算': '#4f46e5', '半導體': '#06b6d4', '傳統製造': '#94a3b8' };
  seekerTrendChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: cd.labels,
      datasets: Object.entries(cd.datasets).map(([label, data]) => ({
        label, data,
        borderColor: colors[label] || '#666',
        backgroundColor: (colors[label]||'#666') + '18',
        borderWidth: 2.5, tension: 0.4, pointRadius: 4, fill: true,
      }))
    },
    options: {
      responsive: true,
      plugins: { legend: { position: 'bottom' } },
      scales: { y: { beginAtZero: false, grid: { color: '#f1f5f9' } }, x: { grid: { color: '#f1f5f9' } } }
    }
  });
}

/* ══ AI Analysis — Navigation ════════════════════════════════════════════════ */
function goStep(step) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  const map = { hero: 'sec-hero', mode: 'sec-mode', profile: 'sec-profile',
                loading: 'sec-loading', results: 'sec-results' };
  const el = document.getElementById(map[step]);
  if (el) {
    el.classList.add('active');
    requestAnimationFrame(() => {
      window.scrollTo(0, 0);
      document.documentElement.scrollTop = 0;
      document.body.scrollTop = 0;
      el.scrollIntoView({ block: 'start', behavior: 'instant' });
    });
  }
}

/* ══ Mode Selection ══════════════════════════════════════════════════════════ */
function selectMode(mode) {
  state.mode = mode;
  document.getElementById('card-switcher').classList.toggle('selected', mode === 'switcher');
  document.getElementById('card-unemployed').classList.toggle('selected', mode === 'unemployed');
  document.getElementById('btn-next-mode').disabled = false;
}

/* ══ Urgency ═════════════════════════════════════════════════════════════════ */
function selectUrgency(urgent) {
  state.urgent = urgent;
  document.getElementById('urg-yes').classList.toggle('active', urgent);
  document.getElementById('urg-no').classList.toggle('active', !urgent);
  document.getElementById('toggle-knob').classList.toggle('right', !urgent);
}
function toggleUrgency() { selectUrgency(!state.urgent); }
selectUrgency(true);

/* ══ Start Analysis ══════════════════════════════════════════════════════════ */
async function startAnalysis() {
  const profile = {
    current_role:     document.getElementById('f-current').value.trim(),
    target_role:      document.getElementById('f-target').value.trim(),
    skills:           document.getElementById('f-skills').value.trim(),
    education:        document.getElementById('f-edu').value,
    experience_years: document.getElementById('f-years').value,
    expected_salary:  document.getElementById('f-salary').value,
    additional_info:  document.getElementById('f-extra').value.trim(),
  };
  if (!profile.target_role && !profile.current_role) {
    showToast('請至少填寫目前職位或目標職位');
    return;
  }
  const btn = document.querySelector('#sec-profile .btn-primary.btn-lg');
  btn.disabled = true;
  btn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> AI 分析中...';

  let completed = false;
  try {
    const response = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode: state.mode, urgent: state.urgent, profile }),
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.error || `HTTP ${response.status}`);
    }
    const reader  = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        let parsed;
        try { parsed = JSON.parse(line.slice(6)); } catch { continue; }
        if (parsed.type === 'complete') {
          completed = true;
          state.results = parsed.data;
          await renderAllResults(parsed.data);
          goStep('results');
        } else if (parsed.type === 'error') {
          throw new Error(parsed.message);
        }
      }
    }
    if (!completed) throw new Error('AI 回應不完整，請重試');
  } catch (err) {
    showToast('分析失敗：' + err.message);
    console.error(err);
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="fa-solid fa-brain"></i> 開始 AI 分析';
  }
}

/* ══ Loading Animation ═══════════════════════════════════════════════════════ */
const loadingSteps = ['解析技能與背景','計算因素權重分數','匹配台灣市場職位','生成個人化學習路徑','整合股市趨勢分析','完成職涯規劃報告'];
let loadingTimer = null, loadingStep = 0;

function startLoadingAnimation() {
  loadingStep = 0;
  updateLoadingStep(0);
  loadingTimer = setInterval(() => {
    loadingStep = Math.min(loadingStep + 1, loadingSteps.length - 1);
    updateLoadingStep(loadingStep);
  }, 1800);
}

function updateLoadingStep(idx) {
  document.querySelectorAll('.ls').forEach((el, i) => {
    el.classList.remove('done','active');
    const icon = el.querySelector('i');
    if (i < idx) { el.classList.add('done'); icon.className = 'fa-solid fa-circle-check'; }
    else if (i === idx) { el.classList.add('active'); icon.className = 'fa-solid fa-circle-notch fa-spin'; }
    else { icon.className = 'fa-regular fa-circle'; }
  });
  document.getElementById('loading-bar').style.width = Math.round((idx / (loadingSteps.length - 1)) * 85) + '%';
}

function finishLoading() {
  clearInterval(loadingTimer);
  document.querySelectorAll('.ls').forEach(el => {
    el.classList.add('done'); el.classList.remove('active');
    el.querySelector('i').className = 'fa-solid fa-circle-check';
  });
  document.getElementById('loading-bar').style.width = '100%';
  document.getElementById('loading-status').textContent = '分析完成！跳轉結果中...';
}

/* ══ Render All Results ══════════════════════════════════════════════════════ */
async function renderAllResults(data) {
  renderRecommendations(data.career_recommendations || []);
  renderStrategy(data);
  renderRisk(data.risk_assessment || {});
  renderLearningPath(data.learning_path || []);
  renderActionPlan(data.action_plan || []);
  await loadMarketData();
  await loadIntlData();
}

/* ══ Career Recommendations ══════════════════════════════════════════════════ */
function renderRecommendations(recs) {
  const container = document.getElementById('rec-cards');
  container.innerHTML = recs.map((rec, i) => {
    const isTop = i === 0;
    const riskBadge = rec.risk_level === '低' ? 'badge-green' : rec.risk_level === '中' ? 'badge-yellow' : 'badge-red';
    const factorRows = Object.entries(FACTOR_WEIGHTS).map(([key, fw]) => {
      const score = (rec.factor_scores || {})[key] || 0;
      return `<div class="factor-row">
        <div class="factor-info">
          <div class="factor-label"><span>${fw.label}</span><span style="color:var(--text-muted);font-weight:400">×${fw.weight}</span></div>
          <div class="factor-track"><div class="factor-fill" style="width:0%" data-score="${score}"></div></div>
        </div>
        <span class="factor-score-text">${score}</span>
      </div>`;
    }).join('');
    const companies = (rec.key_companies || []).map(c => `<span class="company-chip">${c}</span>`).join('');
    return `
      <div class="rec-card ${isTop ? 'top' : ''}">
        ${isTop ? '<div class="rec-top-badge"><i class="fa-solid fa-crown"></i> 最佳推薦</div>' : ''}
        <div class="rec-score-row">
          <div>
            <div class="rec-score">${rec.match_score||0}<span style="font-size:24px;font-weight:600">%</span></div>
            <div class="rec-score-label">匹配度</div>
          </div>
        </div>
        <div class="rec-title">${rec.title||'—'}</div>
        <div class="rec-industry"><i class="fa-solid fa-building" style="margin-right:4px"></i>${rec.industry||'—'}</div>
        <div class="rec-salary"><i class="fa-solid fa-circle-dollar-to-slot" style="margin-right:4px"></i>${rec.salary_range||'—'}</div>
        <div class="rec-meta">
          <span class="badge ${riskBadge}">風險：${rec.risk_level||'—'}</span>
          <span class="badge badge-blue"><i class="fa-regular fa-clock"></i> ${rec.time_to_hire||'—'}</span>
        </div>
        <div class="factor-bars">${factorRows}</div>
        ${companies ? `<div class="rec-companies">${companies}</div>` : ''}
        <div class="rec-reason">${rec.reason||''}</div>
      </div>`;
  }).join('');
  requestAnimationFrame(() => {
    document.querySelectorAll('.factor-fill').forEach(el => { el.style.width = el.dataset.score + '%'; });
  });
}

/* ══ Strategy + Insights ═════════════════════════════════════════════════════ */
function renderStrategy(data) {
  document.getElementById('strategy-text').textContent = data.transition_strategy || '';
  document.getElementById('trend-text').textContent    = data.ai_trend_insights || '';
  document.getElementById('market-text').textContent   = data.taiwan_market_analysis || '';
}

/* ══ Risk Assessment ═════════════════════════════════════════════════════════ */
function renderRisk(risk) {
  const lvl  = risk.overall_risk || '中';
  const cls  = lvl === '低' ? 'low' : lvl === '高' ? 'high' : 'mid';
  const icon = lvl === '低' ? 'fa-shield' : lvl === '高' ? 'fa-triangle-exclamation' : 'fa-circle-exclamation';
  const factors = (risk.risk_factors || []).map(f =>
    `<div class="risk-factor-item"><i class="fa-solid fa-diamond"></i><span>${f}</span></div>`).join('');
  document.getElementById('risk-content').innerHTML = `
    <div class="risk-level">
      <div class="risk-dot ${cls}"><i class="fa-solid ${icon}"></i></div>
      <div><div style="font-size:18px;font-weight:800">整體風險：${lvl}</div><div style="font-size:12px;color:var(--text-muted)">綜合評估</div></div>
    </div>
    <div class="risk-factors">${factors}</div>
    <div class="subsection-title"><i class="fa-solid fa-shield-halved"></i> 風險緩解策略</div>
    <p style="font-size:13px;color:var(--text-muted);line-height:1.7">${risk.mitigation||''}</p>`;
}

/* ══ Learning Path ═══════════════════════════════════════════════════════════ */
function renderLearningPath(phases) {
  const colors = ['p1','p2','p3','p4'];
  document.getElementById('learning-timeline').innerHTML = phases.map((p, i) => {
    const skills    = (p.skills || []).map(s => `<span class="skill-chip">${s}</span>`).join('');
    const resources = (p.resources || []).map(r => `<li>${r}</li>`).join('');
    return `
      <div class="tl-item">
        <div class="tl-dot ${colors[i%colors.length]}">${p.phase||(i+1)}</div>
        <div class="tl-body">
          <div class="tl-header">
            <div class="tl-title">${p.title||'階段'}</div>
            <div style="display:flex;gap:8px;align-items:center">
              <span class="priority-badge ${p.priority||'中'}">${p.priority||'中'}優先</span>
              <span class="tl-duration"><i class="fa-regular fa-clock"></i>${p.duration||''}</span>
            </div>
          </div>
          <div class="tl-skills">${skills}</div>
          ${resources ? `<div class="tl-resources"><h5>推薦資源</h5><ul>${resources}</ul></div>` : ''}
        </div>
      </div>`;
  }).join('');
}

/* ══ Action Plan ═════════════════════════════════════════════════════════════ */
function renderActionPlan(weeks) {
  document.getElementById('action-plan').innerHTML = `
    <div class="action-plan-grid">
      ${weeks.map(w => {
        const items = (w.actions||[]).map(a => `
          <div class="action-item" onclick="toggleAction(this)">
            <div class="action-checkbox"></div>
            <span class="action-text">${a}</span>
          </div>`).join('');
        return `
          <div class="action-week">
            <div class="action-week-label"><i class="fa-solid fa-calendar-days"></i> ${w.week}</div>
            <div class="action-items">${items}</div>
          </div>`;
      }).join('')}
    </div>`;
}
function toggleAction(el) { el.classList.toggle('checked'); }

/* ══ Market Data ═════════════════════════════════════════════════════════════ */
async function loadMarketData() {
  try {
    const res = await fetch('/api/market-data');
    state.marketData = await res.json();
    renderMarketData(state.marketData);
  } catch (e) { console.error('Market data error:', e); }
}

function renderMarketData(data) {
  document.getElementById('hot-sectors').innerHTML = `
    <div class="hot-sectors">
      ${(data.top_growth_sectors||[]).map(s =>
        `<div class="sector-chip"><i class="fa-solid fa-arrow-trend-up"></i>${s}</div>`).join('')}
    </div>`;
  document.getElementById('market-sentiment').textContent = data.market_sentiment || '';
  document.getElementById('stock-grid').innerHTML = (data.stocks||[]).map(s => {
    const isUp     = s.change && s.change.startsWith('+');
    const sigClass = s.signal === 'buy' ? 'sig-buy' : s.signal === 'hold' ? 'sig-hold' : 'sig-watch';
    const sigLabel = s.signal === 'buy' ? '買入' : s.signal === 'hold' ? '持有' : '觀察';
    const growthColor = s.job_growth === '高' ? 'var(--green)' : s.job_growth === '中' ? 'var(--amber)' : 'var(--text-muted)';
    const roles   = (s.roles||[]).map(r => `<span class="role-tag">${r}</span>`).join('');
    return `
      <div class="stock-card">
        <div class="stock-header"><span class="stock-symbol">${s.symbol}</span><span class="signal-badge ${sigClass}">${sigLabel}</span></div>
        <div class="stock-name">${s.name}</div>
        <div class="stock-sector">${s.sector}</div>
        <div class="stock-change ${isUp?'up':'down'}">${isUp?'▲':'▼'} ${s.change}</div>
        <div class="stock-growth" style="color:${growthColor}"><i class="fa-solid fa-users"></i> 職缺熱度：${s.job_growth}</div>
        <div class="stock-roles">${roles}</div>
      </div>`;
  }).join('');
  renderTrendChart(data.chart_data);
}

let trendChart = null;
function renderTrendChart(chartData) {
  const ctx = document.getElementById('trend-chart').getContext('2d');
  if (trendChart) trendChart.destroy();
  const colors = { 'AI/雲端運算': '#4f46e5', '半導體': '#06b6d4', '傳統製造': '#94a3b8' };
  trendChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: chartData.labels || [],
      datasets: Object.entries(chartData.datasets||{}).map(([label, data]) => ({
        label, data,
        borderColor: colors[label]||'#000',
        backgroundColor: (colors[label]||'#000') + '15',
        borderWidth: 2.5, pointRadius: 4, pointHoverRadius: 6, tension: 0.4, fill: true,
      }))
    },
    options: {
      responsive: true,
      plugins: { legend: { position: 'bottom' }, tooltip: { callbacks: { label: ctx => ` ${ctx.dataset.label}: ${ctx.raw} (基準=100)` } } },
      scales: { y: { beginAtZero: false, grid: { color: '#f1f5f9' } }, x: { grid: { color: '#f1f5f9' } } }
    }
  });
}

/* ══ International Comparison ════════════════════════════════════════════════ */
async function loadIntlData() {
  try {
    const res = await fetch('/api/international-skills');
    state.intlData = await res.json();
    renderRoleButtons();
    const firstRole = Object.keys(state.intlData)[0];
    if (firstRole) selectIntlRole(firstRole);
  } catch (e) { console.error('Intl data error:', e); }
}

function renderRoleButtons() {
  document.getElementById('role-btns').innerHTML = Object.keys(state.intlData||{}).map(role =>
    `<button class="role-btn" onclick="selectIntlRole('${role}')">${role}</button>`).join('');
}

function selectIntlRole(role) {
  state.currentRole = role;
  document.querySelectorAll('.role-btn').forEach(b => b.classList.toggle('active', b.textContent === role));
  renderIntlComparison(role, state.intlData[role]);
}

function renderIntlComparison(role, data) {
  if (!data) return;
  const flags = { taiwan:'🇹🇼', usa:'🇺🇸', eu:'🇪🇺' };
  const countries = { taiwan:'台灣', usa:'美國', eu:'歐洲' };
  const demandColor = d => d === '非常高' ? 'var(--green)' : d === '高' ? 'var(--primary)' : 'var(--amber)';
  const gapSkills = new Set(data.skill_gaps||[]);
  const cards = ['taiwan','usa','eu'].map(country => {
    const d = data[country]||{};
    const skills = (d.top_skills||[]).map(s => `<span class="intl-skill ${gapSkills.has(s)?'gap':'local'}">${s}</span>`).join('');
    return `
      <div class="intl-card">
        <div class="intl-flag">${flags[country]}</div>
        <div class="intl-country">${countries[country]}</div>
        <div class="intl-salary">${d.avg_salary||'—'}</div>
        <div class="intl-demand"><i class="fa-solid fa-circle-dot" style="color:${demandColor(d.demand)}"></i> 需求：<strong>${d.demand||'—'}</strong></div>
        <div class="intl-skills-list">${skills}</div>
      </div>`;
  }).join('');
  const gaps = (data.skill_gaps||[]).map(g => `<span class="gap-chip"><i class="fa-solid fa-arrow-up-right-dots"></i> ${g}</span>`).join('');
  document.getElementById('intl-content').innerHTML = `
    <div class="intl-grid">${cards}</div>
    <div class="gap-card">
      <div class="gap-title"><i class="fa-solid fa-triangle-exclamation"></i> 技能差距分析（台灣 vs 國際）</div>
      <div class="gap-chips">${gaps}</div>
      <div style="font-size:12px;color:var(--text-muted);margin-top:8px">
        <span class="intl-skill local" style="margin-right:6px">■ 台灣常見技能</span>
        <span class="intl-skill gap">■ 國際加分技能</span>
      </div>
    </div>
    <div class="tip-card"><i class="fa-solid fa-lightbulb"></i><span>${data.tip||''}</span></div>`;
}

/* ══ Tab Switching (AI results) ══════════════════════════════════════════════ */
function switchTab(tabId, btn) {
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.rtab').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + tabId).classList.add('active');
  btn.classList.add('active');
  if (tabId === 'market' && state.marketData) setTimeout(() => renderTrendChart(state.marketData.chart_data), 50);
}

/* ══ Toast ═══════════════════════════════════════════════════════════════════ */
let toastTimer = null;
function showToast(msg) {
  const toast = document.getElementById('toast');
  document.getElementById('toast-msg').textContent = msg;
  toast.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.add('hidden'), 4000);
}

/* ══ Helpers ═════════════════════════════════════════════════════════════════ */
function escHtml(s) {
  return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function formatTime(dt) {
  if (!dt) return '';
  // SQLite CURRENT_TIMESTAMP is UTC; append Z so browser converts to local time
  const s = dt.includes('T') ? dt : dt.replace(' ', 'T');
  return new Date(s.endsWith('Z') ? s : s + 'Z').toLocaleTimeString('zh-TW', {hour:'2-digit', minute:'2-digit'});
}

// Close modals on overlay click
document.addEventListener('click', e => {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.classList.add('hidden');
  }
});
