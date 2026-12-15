// LabPinjam frontend - komunikasi ke backend lewat HTTP (fetch) ke /api
const $ = (s) => document.querySelector(s);
let token = sessionStorage.getItem('token');
let user = null;
let tab = 'alat';
let cache = { alat: [], peminjam: [], peminjaman: [] };

async function api(path, method = 'GET', body) {
  const res = await fetch(__API_BASE__ + path, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: 'Bearer ' + token } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && token) { logout(); }
    throw new Error(data.error || 'Terjadi kesalahan');
  }
  return data;
}

function toast(msg) {
  const t = $('#toast'); t.textContent = msg; t.classList.remove('hidden');
  setTimeout(() => t.classList.add('hidden'), 2500);
}
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const today = () => new Date().toISOString().slice(0, 10);
function badge(status) {
  const cls = { Tersedia: 'ok', Aktif: 'warn', Dipinjam: 'warn', Terlambat: 'bad', Dikembalikan: 'neutral' }[status] || 'neutral';
  return `<span class="badge badge-${cls}">${esc(status)}</span>`;
}

// ---------------------------------------------------------------- ROUTING
function show(view) {
  ['login', 'register', 'dashboard'].forEach((v) => $('#view-' + v).classList.toggle('hidden', v !== view));
}
async function route() {
  const h = location.hash.slice(1) || 'login';
  if (token && !user) {
    try { user = await api('/auth/me'); } catch { token = null; }
  }
  if (!token) { show(h === 'register' ? 'register' : 'login'); return; }
  show('dashboard');
  $('#user-name').textContent = user.nama;
  $('#user-role').textContent = user.role;
  renderTabs();
  await loadAll();
}
window.addEventListener('hashchange', route);

function logout() {
  api('/auth/logout', 'POST').catch(() => {});
  token = null; user = null; tab = 'alat'; sessionStorage.removeItem('token');
  location.hash = '#login'; route();
}
$('#btn-logout').onclick = logout;

// ------------------------------------------------------------ AUTH FORMS
$('#form-login').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = Object.fromEntries(new FormData(e.target));
  try {
    const r = await api('/auth/login', 'POST', f);
    token = r.token; user = r.user; sessionStorage.setItem('token', token);
    $('#login-error').textContent = ''; e.target.reset();
    location.hash = '#dashboard'; route();
  } catch (err) { $('#login-error').textContent = err.message; }
});
$('#form-register').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = Object.fromEntries(new FormData(e.target));
  try {
    await api('/auth/register', 'POST', f);
    e.target.reset(); $('#register-error').textContent = '';
    toast('Registrasi berhasil, silakan login'); location.hash = '#login';
  } catch (err) { $('#register-error').textContent = err.message; }
});

// ------------------------------------------------------------- DASHBOARD
async function loadAll() {
  const [s, alat, peminjam, peminjaman] = await Promise.all([
    api('/dashboard'), api('/alat'), api('/peminjam'), api('/peminjaman'),
  ]);
  cache = { alat, peminjam, peminjaman };
  $('#stats').innerHTML = [
    ['Total alat', s.total_alat, ''], ['Tersedia', s.tersedia, 'c-ok'],
    ['Dipinjam', s.dipinjam, 'c-warn'], ['Terlambat', s.terlambat, 'c-bad'],
  ].map(([l, n, c]) => `<div class="card ${c}"><div class="num">${n}</div><div class="lbl">${l}</div></div>`).join('');
  renderTable();
}
function renderTabs() {
  const tabs = [['alat', 'Alat'], ...(user.role === 'petugas' ? [['peminjam', 'Peminjam']] : []), ['peminjaman', user.role === 'petugas' ? 'Transaksi' : 'Riwayat saya']];
  $('#tabs').innerHTML = tabs.map(([k, l]) => `<button class="tab ${k === tab ? 'active' : ''}" data-tab="${k}">${l}</button>`).join('');
  document.querySelectorAll('.tab').forEach((b) => (b.onclick = () => { tab = b.dataset.tab; $('#search').value = ''; renderTabs(); renderTable(); }));
}
$('#search').addEventListener('input', renderTable);

function renderTable() {
  const q = $('#search').value.toLowerCase();
  const petugas = user.role === 'petugas';
  const match = (o) => JSON.stringify(Object.values(o)).toLowerCase().includes(q);
  let head, rows, actions = '';
  if (tab === 'alat') {
    head = ['ID', 'Nama', 'Kategori', 'Kondisi', 'Status', 'Aksi'];
    rows = cache.alat.filter(match).map((a) => [a.id_alat, esc(a.nama), esc(a.kategori), esc(a.kondisi), badge(a.status),
      petugas
        ? `<button class="btn btn-ghost btn-sm" data-act="edit-alat" data-id="${a.id_alat}">Ubah</button><button class="btn btn-danger btn-sm" data-act="del-alat" data-id="${a.id_alat}">Hapus</button>`
        : (a.status === 'Tersedia' && a.kondisi === 'Baik' ? `<button class="btn btn-primary btn-sm" data-act="pinjam" data-id="${a.id_alat}">Pinjam</button>` : '<span class="muted">-</span>')]);
    if (petugas) actions = '<button class="btn btn-primary" data-act="add-alat">Tambah alat</button>';
  } else if (tab === 'peminjam') {
    head = ['ID', 'Nama', 'NIM', 'Aksi'];
    rows = cache.peminjam.filter(match).map((p) => [p.id_peminjam, esc(p.nama), esc(p.nim),
      `<button class="btn btn-ghost btn-sm" data-act="edit-pem" data-id="${p.id_peminjam}">Ubah</button><button class="btn btn-danger btn-sm" data-act="del-pem" data-id="${p.id_peminjam}">Hapus</button>`]);
    actions = '<button class="btn btn-primary" data-act="add-pem">Tambah peminjam</button>';
  } else {
    head = ['ID', 'Alat', 'Peminjam', 'Tgl pinjam', 'Jatuh tempo', 'Tgl kembali', 'Status', ...(petugas ? ['Aksi'] : [])];
    rows = cache.peminjaman.filter(match).map((t) => [t.id_peminjaman, esc(t.nama_alat), esc(t.nama_peminjam), t.tanggal_pinjam, t.jatuh_tempo, t.tanggal_kembali || '-', badge(t.status),
      ...(petugas ? [(t.tanggal_kembali ? '' : `<button class="btn btn-secondary btn-sm" data-act="return" data-id="${t.id_peminjaman}">Kembalikan</button>`) +
        `<button class="btn btn-ghost btn-sm" data-act="edit-trx" data-id="${t.id_peminjaman}">Ubah</button><button class="btn btn-danger btn-sm" data-act="del-trx" data-id="${t.id_peminjaman}">Hapus</button>`] : [])]);
    if (petugas) actions = '<button class="btn btn-primary" data-act="add-trx">Catat peminjaman</button>';
  }
  $('#panel-actions').innerHTML = actions;
  $('#table').innerHTML = `<thead><tr>${head.map((h) => `<th>${h}</th>`).join('')}</tr></thead><tbody>` +
    (rows.length ? rows.map((r, i) => `<tr>${r.map((c, j) => `<td${j === r.length - 1 && head[j] === 'Aksi' ? ' class="actions"' : ''}>${c}</td>`).join('')}</tr>`).join('')
      : `<tr><td class="empty" colspan="${head.length}">Tidak ada data</td></tr>`) + '</tbody>';
}
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-act]'); if (b) actions[b.dataset.act]?.(b.dataset.id);
});

// ---------------------------------------------------------------- MODAL
let onSubmit = null;
function openForm(title, fields, submitFn, submitLabel = 'Simpan') {
  $('#modal-title').textContent = title; $('#modal-submit').textContent = submitLabel;
  $('#modal-error').textContent = '';
  $('#modal-fields').innerHTML = fields.map((f) => f.type === 'select'
    ? `<label>${f.label}<select name="${f.name}">${f.options.map(([v, t]) => `<option value="${esc(v)}" ${v === f.value ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`
    : `<label>${f.label}<input name="${f.name}" type="${f.type || 'text'}" value="${esc(f.value ?? '')}" ${f.required === false ? '' : 'required'}></label>`).join('');
  onSubmit = submitFn; $('#modal-bg').classList.remove('hidden');
}
const closeModal = () => $('#modal-bg').classList.add('hidden');
$('#modal-cancel').onclick = closeModal;
$('#modal-bg').addEventListener('mousedown', (e) => { if (e.target.id === 'modal-bg') closeModal(); });
$('#modal-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  try { await onSubmit(Object.fromEntries(new FormData(e.target))); closeModal(); await loadAll(); }
  catch (err) { $('#modal-error').textContent = err.message; }
});

// --------------------------------------------------------------- AKSI CRUD
const KONDISI = [['Baik', 'Baik'], ['Perlu Servis', 'Perlu Servis'], ['Rusak', 'Rusak']];
const actions = {
  'add-alat': () => openForm('Tambah alat', [{ name: 'nama', label: 'Nama alat' }, { name: 'kategori', label: 'Kategori' }, { type: 'select', name: 'kondisi', label: 'Kondisi', options: KONDISI }],
    async (d) => { await api('/alat', 'POST', d); toast('Alat ditambahkan'); }),
  'edit-alat': (id) => { const a = cache.alat.find((x) => x.id_alat === id);
    openForm('Ubah alat ' + id, [{ name: 'nama', label: 'Nama alat', value: a.nama }, { name: 'kategori', label: 'Kategori', value: a.kategori }, { type: 'select', name: 'kondisi', label: 'Kondisi', value: a.kondisi, options: KONDISI }],
      async (d) => { await api('/alat/' + id, 'PATCH', d); toast('Alat diperbarui'); }); },
  'del-alat': async (id) => { if (!confirm('Hapus alat ' + id + '?')) return; try { await api('/alat/' + id, 'DELETE'); toast('Alat dihapus'); loadAll(); } catch (e) { toast(e.message); } },

  'add-pem': () => openForm('Tambah peminjam', [{ name: 'nama', label: 'Nama' }, { name: 'nim', label: 'NIM' }],
    async (d) => { await api('/peminjam', 'POST', d); toast('Peminjam ditambahkan'); }),
  'edit-pem': (id) => { const p = cache.peminjam.find((x) => x.id_peminjam === id);
    openForm('Ubah peminjam ' + id, [{ name: 'nama', label: 'Nama', value: p.nama }, { name: 'nim', label: 'NIM', value: p.nim }],
      async (d) => { await api('/peminjam/' + id, 'PATCH', d); toast('Peminjam diperbarui'); }); },
  'del-pem': async (id) => { if (!confirm('Hapus peminjam ' + id + '?')) return; try { await api('/peminjam/' + id, 'DELETE'); toast('Peminjam dihapus'); loadAll(); } catch (e) { toast(e.message); } },

  pinjam: (id) => { const a = cache.alat.find((x) => x.id_alat === id);
    openForm('Pinjam: ' + a.nama, [{ name: 'jatuh_tempo', label: 'Jatuh tempo', type: 'date', value: today() }],
      async (d) => { await api('/peminjaman', 'POST', { id_alat: id, jatuh_tempo: d.jatuh_tempo }); toast('Peminjaman dicatat'); tab = 'peminjaman'; renderTabs(); }, 'Ajukan'); },
  'add-trx': () => openForm('Catat peminjaman', [
    { type: 'select', name: 'id_alat', label: 'Alat', options: cache.alat.filter((a) => a.status === 'Tersedia' && a.kondisi === 'Baik').map((a) => [a.id_alat, `${a.id_alat} - ${a.nama}`]) },
    { type: 'select', name: 'id_peminjam', label: 'Peminjam', options: cache.peminjam.map((p) => [p.id_peminjam, `${p.nama} (${p.nim})`]) },
    { name: 'jatuh_tempo', label: 'Jatuh tempo', type: 'date', value: today() }],
    async (d) => { await api('/peminjaman', 'POST', d); toast('Peminjaman dicatat'); }),
  return: async (id) => { try { await api('/peminjaman/' + id, 'PATCH', { tanggal_kembali: today() }); toast('Pengembalian dicatat'); loadAll(); } catch (e) { toast(e.message); } },
  'edit-trx': (id) => { const t = cache.peminjaman.find((x) => x.id_peminjaman === id);
    openForm('Ubah transaksi ' + id, [{ name: 'jatuh_tempo', label: 'Jatuh tempo', type: 'date', value: t.jatuh_tempo }, { name: 'tanggal_kembali', label: 'Tanggal kembali (kosongkan bila belum)', type: 'date', value: t.tanggal_kembali || '', required: false }],
      async (d) => { await api('/peminjaman/' + id, 'PATCH', d); toast('Transaksi diperbarui'); }); },
  'del-trx': async (id) => { if (!confirm('Hapus transaksi ' + id + '?')) return; try { await api('/peminjaman/' + id, 'DELETE'); toast('Transaksi dihapus'); loadAll(); } catch (e) { toast(e.message); } },
};

route();
