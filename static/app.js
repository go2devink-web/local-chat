const chatEl = document.getElementById('chat');
const inputEl = document.getElementById('input');
const formEl = document.getElementById('composer');
const sendBtn = document.getElementById('sendBtn');
const convList = document.getElementById('convList');
const newChatBtn = document.getElementById('newChatBtn');
const topbarTitle = document.getElementById('topbarTitle');
const modelBadge = document.getElementById('modelBadge');
const modelName = document.getElementById('modelName');

let conversations = [];
let activeId = null;
let generating = false;

function uid() { return 'c_' + Math.random().toString(36).slice(2, 10); }

function newConversation() {
  const c = { id: uid(), title: 'New chat', messages: [] };
  conversations.unshift(c);
  activeId = c.id;
  renderConversations();
  renderChat();
  return c;
}

function activeConv() { return conversations.find(c => c.id === activeId); }

function renderConversations() {
  convList.innerHTML = '';
  conversations.forEach(c => {
    const div = document.createElement('div');
    div.className = 'conv-item' + (c.id === activeId ? ' active' : '');
    div.textContent = c.title;
    div.onclick = () => { activeId = c.id; renderConversations(); renderChat(); };
    convList.appendChild(div);
  });
}

function renderChat() {
  const c = activeConv();
  topbarTitle.textContent = c ? c.title : 'New chat';
  chatEl.innerHTML = '';
  if (!c || c.messages.length === 0) {
    const es = document.createElement('div');
    es.className = 'empty-state';
    es.innerHTML = '<h2>How can I help you today?</h2><p>Ask anything. Inference runs locally on your machine.</p>';
    chatEl.appendChild(es);
    return;
  }
  c.messages.forEach(m => appendMessage(m.role, m.content, false));
}

function appendMessage(role, content, streaming = false) {
  // remove empty state
  const es = chatEl.querySelector('.empty-state');
  if (es) es.remove();
  const msg = document.createElement('div');
  msg.className = 'msg ' + role;
  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  avatar.textContent = role === 'user' ? 'U' : 'AI';
  const body = document.createElement('div');
  body.className = 'body' + (streaming ? ' typing' : '');
  body.textContent = content;
  msg.appendChild(avatar);
  msg.appendChild(body);
  chatEl.appendChild(msg);
  chatEl.scrollTop = chatEl.scrollHeight;
  return body;
}

async function sendMessage(text) {
  if (generating) return;
  let c = activeConv();
  if (!c) c = newConversation();
  c.messages.push({ role: 'user', content: text });
  if (c.title === 'New chat') c.title = text.slice(0, 40);
  renderConversations();
  renderChat();
  generating = true;
  sendBtn.disabled = true;
  const body = appendMessage('assistant', '', true);
  let full = '';
  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: c.messages })
    });
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const lines = buf.split('\n');
      buf = lines.pop();
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const payload = line.slice(6).trim();
        if (payload === '[DONE]') continue;
        try {
          const obj = JSON.parse(payload);
          if (obj.delta) {
            full += obj.delta;
            body.textContent = full;
            chatEl.scrollTop = chatEl.scrollHeight;
          }
          if (obj.error) {
            full += '\n[Error: ' + obj.error + ']';
            body.textContent = full;
          }
        } catch (e) {}
      }
    }
  } catch (e) {
    full += '\n[Network error: ' + e.message + ']';
    body.textContent = full;
  }
  body.classList.remove('typing');
  c.messages.push({ role: 'assistant', content: full });
  generating = false;
  sendBtn.disabled = false;
  renderConversations();
}

formEl.addEventListener('submit', e => {
  e.preventDefault();
  const text = inputEl.value.trim();
  if (!text) return;
  inputEl.value = '';
  inputEl.style.height = 'auto';
  sendMessage(text);
});

inputEl.addEventListener('input', () => {
  inputEl.style.height = 'auto';
  inputEl.style.height = Math.min(inputEl.scrollHeight, 200) + 'px';
});
inputEl.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    formEl.requestSubmit();
  }
});

newChatBtn.addEventListener('click', () => { newConversation(); });

// init
newConversation();
// remove the auto-created empty conv? keep one
renderConversations();

// load model info
function describe(d) {
  if (d.ready) {
    return 'Ready · ' + (d.backend === 'ollama' ? 'Ollama' : 'local') + '<br>' + d.model;
  }
  return 'Loading…<br><span class="small">' + (d.status || '') + '</span>';
}
function updateHealth(d) {
  modelBadge.innerHTML = describe(d);
  modelName.textContent = d.model || '—';
  if (d.error) modelBadge.classList.add('error');
}
function pollHealth(intervalMs) {
  return fetch('/api/health').then(r => r.json()).then(d => {
    updateHealth(d);
    if (!d.ready || d.status.indexOf('first reply') !== -1) {
      setTimeout(() => pollHealth(intervalMs), intervalMs);
    }
  }).catch(() => { modelBadge.textContent = 'Backend offline'; });
}
pollHealth(3000);