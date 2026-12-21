const $ = s => document.querySelector(s);
const esc = s => (s || '').replace(/</g, '&lt;');
if(!Auth.get()){ document.getElementById('login-view').classList.remove('hidden'); }
else { enter(); }

$('#admin-login').addEventListener('submit', async e => {
  e.preventDefault();
  const r = await fetch('/api/auth/login', { method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ email: $('#auser').value.trim(), password: $('#apass').value }) });
  const d = await r.json();
  if(r.status !== 200){ $('#aerr').textContent = 'Access denied'; return; }
  Auth.set(d.token); enter();
});
function enter(){
  $('#login-view').classList.add('hidden');
  $('#panel').classList.remove('hidden');
  loadAll();
}
$('#alogout').onclick = () => { Auth.clear(); location.reload(); };

document.querySelectorAll('.tab-btn').forEach(b => b.onclick = () => {
  document.querySelectorAll('.tab-btn').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  document.querySelectorAll('.tabpane').forEach(x => x.classList.add('hidden'));
  $('#' + b.dataset.tab).classList.remove('hidden');
});

function loadAll(){ stats(); queue(); audit(); users(); policy(); }

async function stats(){
  const r = await Auth.api('/api/admin/stats'); if(r.status !== 200) return;
  const d = await r.json();
  $('#s-users').textContent = d.users;
  $('#s-pending').textContent = d.pending;
}
async function queue(){
  const r = await Auth.api('/api/admin/queue'); if(r.status !== 200) return;
  const list = await r.json();
  $('#q-list').innerHTML = list.length ? list.map(x =>
    '<div class="card row"><div><b>#' + x.id + '</b> ' + esc(x.tool) +
    ' <code>' + esc(x.args) + '</code> (user ' + x.user_id + ')</div>' +
    '<div><button class="btn-gold" onclick="approve(' + x.id + ')">Approve</button> ' +
    '<button class="btn-red" onclick="deny(' + x.id + ')">Deny</button></div></div>').join('')
    : '<p class="muted">No pending requests</p>';
}
async function approve(id){
  const scope = prompt('Enter the authorized scope; if request arguments name a target or file, include its matching host/path:');
  if(scope === null) return;
  if(!confirm('Confirm you own this asset or have explicit written authorization to run this security tool within the entered scope. The request will execute now.')) return;
  const r = await Auth.api('/api/admin/approve/' + id, { method:'POST', body: JSON.stringify({ authorized:true, scope }) });
  if(!r.ok){ const d = await r.json().catch(()=>({})); alert(d.detail || 'Approval refused; review the request and scope.'); return; }
  queue();
}
async function deny(id){
  const reason = prompt('Reason for denial:') || '';
  await Auth.api('/api/admin/deny/' + id + '?reason=' + encodeURIComponent(reason), { method:'POST' });
  queue();
}
async function audit(){
  const r = await Auth.api('/api/admin/audit'); if(r.status !== 200) return;
  const rows = await r.json();
  $('#audit-list').innerHTML = rows.length ? rows.map(x => '<div class="card"><b>#' + Number(x.request_id) + '</b> ' + esc(x.tool) + ' <code>' + esc(x.args) + '</code><br><span>Scope confirmed: ' + esc(x.authorized_scope) + ' · Admin ' + Number(x.admin_user_id) + ' · ' + esc(x.created_at) + '</span></div>').join('') : '<p class="muted">No approvals recorded.</p>';
}
async function users(){
  const r = await Auth.api('/api/admin/users'); if(r.status !== 200) return;
  const list = await r.json();
  $('#u-list').innerHTML = list.map(u =>
    '<div class="card row"><div><b>' + esc(u.username) + '</b> - ' + u.tier +
    (u.expiry ? ' · exp ' + u.expiry : '') +
    (u.suspended ? ' <span class="bad">SUSPENDED</span>' : '') +
    '</div>' +
    '<button class="btn-' + (u.suspended ? 'gold' : 'red') + '" onclick="suspend(' + u.id + ')">' +
    (u.suspended ? 'Unsuspend' : 'Suspend') + '</button></div>').join('');
}
async function suspend(id){ await Auth.api('/api/admin/users/' + id + '/suspend', { method:'POST' }); users(); }

async function policy(){
  const r = await Auth.api('/api/admin/policy'); if(r.status !== 200) return;
  const list = await r.json();
  $('#p-rules').value = list.map(x => x.text).join('\n');
}
$('#p-enforce').onclick = async () => {
  const rules = $('#p-rules').value.split('\n').map(s => s.trim()).filter(Boolean);
  await Auth.api('/api/admin/policy/enforce', { method:'POST', body: JSON.stringify({ rules }) });
  alert('Policy enforced');
};

async function runTool(){
  const tool = $('#t-tool').value;
  const raw = $('#t-args').value.trim();
  const args = raw ? raw.split(/\s+/) : [];
  const scope = prompt('Enter the authorized scope; if arguments name a target or file, include its exact host/path:');
  if(scope === null) return;
  if(!confirm('Confirm you own this asset or have explicit written authorization to run this tool within the entered scope. The tool will execute now.')) return;
  const r = await Auth.api('/api/admin/run-tool', { method:'POST', body: JSON.stringify({ tool, args, authorized:true, scope }) });
  const d = await r.json();
  $('#t-out').textContent = r.status === 200 ? (d.output || 'done') : (d.detail || 'error');
}
