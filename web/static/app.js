const $ = (sel) => document.querySelector(sel);

const els = {
  keyword: $('#keyword'),
  btnSearch: $('#btnSearch'),
  results: $('#results'),
  resultMeta: $('#resultMeta'),
  links: $('#links'),
  linksMeta: $('#linksMeta'),
  videos: $('#videos'),
  videosMeta: $('#videosMeta'),
  btnRefreshVideos: $('#btnRefreshVideos'),
  btnHeroRefresh: $('#btnHeroRefresh'),
  video: $('#video'),
  playerMeta: $('#playerMeta'),
  playerHint: $('#playerHint'),
  toast: $('#toast'),
  navWatch: $('#navWatch'),
  navSearch: $('#navSearch'),
  navDownloads: $('#navDownloads'),
  viewWatch: $('#viewWatch'),
  viewVideos: $('#viewVideos'),
  viewSearch: $('#viewSearch'),
  viewDownloads: $('#viewDownloads'),
  downloads: $('#downloads'),
  downloadsMeta: $('#downloadsMeta'),
  btnDlRefresh: $('#btnDlRefresh'),
  chkDlAuto: $('#chkDlAuto'),
};

 const API_BASE = (location.protocol === 'file:' || location.origin === 'null')
   ? 'http://127.0.0.1:8001'
   : '';

function toast(msg) {
  els.toast.textContent = msg;
  els.toast.style.display = 'block';
  clearTimeout(toast._t);
  toast._t = setTimeout(() => {
    els.toast.style.display = 'none';
  }, 2400);
}

 if (API_BASE) {
   toast('检测到你是直接打开HTML文件，请先运行 start_all.py（或启动后端），否则接口会获取失败。');
 }

let dlTimer = null;
let dlLoading = false;

function stopDownloadsPolling() {
  if (dlTimer) {
    clearInterval(dlTimer);
    dlTimer = null;
  }
}

function startDownloadsPolling() {
  if (!els.downloads) return;
  refreshDownloads();
  stopDownloadsPolling();

  const enabled = els.chkDlAuto ? !!els.chkDlAuto.checked : true;
  if (!enabled) return;

  dlTimer = setInterval(() => {
    refreshDownloads();
  }, 2000);
}

async function qbAction(path, hashes, extra = {}) {
  const body = { hashes, ...extra };
  await apiPost(path, body);
}

function renderDownloads(items) {
  if (!els.downloads) return;
  els.downloads.innerHTML = '';

  if (!items.length) {
    els.downloads.innerHTML = `<div class="dlItem"><div class="dlMeta">没有下载任务（或 WebUI 未连接）</div></div>`;
    return;
  }

  for (const t of items) {
    const name = t.name || '(未命名)';
    const progress = Math.max(0, Math.min(1, Number(t.progress ?? 0)));
    const pct = Math.round(progress * 100);
    const state = t.state || '--';

    const div = document.createElement('div');
    div.className = 'dlItem';
    div.innerHTML = `
      <div class="dlTop">
        <div style="min-width:0;flex:1">
          <div class="dlName" title="${escapeHtml(name)}">${escapeHtml(name)}</div>
          <div class="dlMeta">
            进度：${pct}%  ·  状态：${escapeHtml(state)}  ·  速度：${escapeHtml(fmtSpeed(t.dlspeed))}  ·  ETA：${escapeHtml(fmtTime(t.eta))}
          </div>
        </div>
        <div class="dlActions">
          <button class="btn" data-act="pause">暂停</button>
          <button class="btn" data-act="resume">继续</button>
          <button class="btn btn-danger" data-act="delete">删除任务</button>
          <button class="btn btn-danger" data-act="deleteFiles">删任务+文件</button>
        </div>
      </div>
      <div class="dlBar"><div style="width:${pct}%;"></div></div>
    `;

    const hash = t.hash;
    div.querySelector('[data-act="pause"]').addEventListener('click', async () => {
      try {
        await qbAction('/api/qb/pause', hash);
        toast('已暂停');
        refreshDownloads();
      } catch (e) {
        toast(`暂停失败：${stringifyErr(e)}`);
      }
    });
    div.querySelector('[data-act="resume"]').addEventListener('click', async () => {
      try {
        await qbAction('/api/qb/resume', hash);
        toast('已继续');
        refreshDownloads();
      } catch (e) {
        toast(`继续失败：${stringifyErr(e)}`);
      }
    });
    div.querySelector('[data-act="delete"]').addEventListener('click', async () => {
      if (!confirm('确定删除任务？（不删文件）')) return;
      try {
        await qbAction('/api/qb/delete', hash, { deleteFiles: false });
        toast('已删除任务');
        refreshDownloads();
      } catch (e) {
        toast(`删除失败：${stringifyErr(e)}`);
      }
    });
    div.querySelector('[data-act="deleteFiles"]').addEventListener('click', async () => {
      if (!confirm('确定删除任务并删除文件？')) return;
      try {
        await qbAction('/api/qb/delete', hash, { deleteFiles: true });
        toast('已删除任务+文件');
        refreshDownloads();
      } catch (e) {
        toast(`删除失败：${stringifyErr(e)}`);
      }
    });

    els.downloads.appendChild(div);
  }
}

async function refreshDownloads() {
  if (dlLoading) return;
  dlLoading = true;

  try {
    const r = await apiGet('/api/qb/torrents');
    const items = r.items || [];
    if (els.downloadsMeta) {
      els.downloadsMeta.textContent = `共 ${items.length} 个任务 · 来自 qBittorrent`;
    }
    renderDownloads(items);
  } catch (e) {
    if (els.downloadsMeta) {
      els.downloadsMeta.textContent = '无法连接 qBittorrent WebUI';
    }
    renderDownloads([]);
  } finally {
    dlLoading = false;
  }
}

function setActiveNav(active) {
  if (els.navWatch) {
    els.navWatch.classList.toggle('nav__item--active', active === 'watch');
  }
  if (els.navSearch) {
    els.navSearch.classList.toggle('nav__item--active', active === 'search');
  }
  if (els.navDownloads) {
    els.navDownloads.classList.toggle('nav__item--active', active === 'downloads');
  }
}

function showView(view) {
  const isWatch = view === 'watch';
  const isSearch = view === 'search';
  const isDownloads = view === 'downloads';

  if (els.viewWatch) els.viewWatch.classList.toggle('is-hidden', !isWatch);
  if (els.viewVideos) els.viewVideos.classList.toggle('is-hidden', !isWatch);
  if (els.viewSearch) els.viewSearch.classList.toggle('is-hidden', !isSearch);
  if (els.viewDownloads) els.viewDownloads.classList.toggle('is-hidden', !isDownloads);

  if (els.headerSearch) els.headerSearch.classList.toggle('is-hidden', !isSearch);
  if (els.headerWatch) els.headerWatch.classList.toggle('is-hidden', !(isWatch || isDownloads));

  setActiveNav(view);

  if (isDownloads) startDownloadsPolling();
  else stopDownloadsPolling();
}

function route() {
  const h = (location.hash || '').toLowerCase();
  if (h === '#search') {
    showView('search');
    return;
  }
  if (h === '#downloads') {
    showView('downloads');
    return;
  }
  showView('watch');
}

function fmtBytes(bytes) {
  if (bytes == null) return '';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let v = Number(bytes);
  let i = 0;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i += 1;
  }
  return `${v.toFixed(i === 0 ? 0 : 2)} ${units[i]}`;
}

function fmtTime(sec) {
  const s = Number(sec);
  if (!Number.isFinite(s) || s < 0) return '--';
  if (s === 8640000) return '--';
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = Math.floor(s % 60);
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m ${ss}s`;
  return `${ss}s`;
}

function fmtSpeed(bps) {
  if (bps == null) return '--';
  const v = Number(bps);
  if (!Number.isFinite(v)) return '--';
  return `${fmtBytes(v)}/s`;
}

async function apiGet(url) {
  const fullUrl = url.startsWith('/') ? `${API_BASE}${url}` : url;
  const res = await fetch(fullUrl);
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(txt || `HTTP ${res.status}`);
  }
  return await res.json();
}

async function apiPost(url, body) {
  const fullUrl = url.startsWith('/') ? `${API_BASE}${url}` : url;
  const res = await fetch(fullUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(txt || `HTTP ${res.status}`);
  }
  return await res.json();
}

function renderResults(items) {
  els.results.innerHTML = '';
  if (!items.length) {
    els.results.innerHTML = `<div class="card"><div class="sub">没有结果</div></div>`;
    return;
  }

  for (const it of items) {
    const div = document.createElement('div');
    div.className = 'card';

    const subtitle = [
      it.episode ? `集数：${it.episode}` : '',
      it.subgroup ? `字幕组：${it.subgroup}` : '',
      it.publish_time ? `时间：${it.publish_time}` : '',
    ].filter(Boolean).join('  ·  ');

    div.innerHTML = `
      <div class="row">
        <div style="min-width:0;flex:1">
          <div class="title" title="${escapeHtml(it.title)}">${escapeHtml(it.title)}</div>
          <div class="sub">${escapeHtml(subtitle || '点击右侧按钮查看种子')}</div>
        </div>
        <button class="btn btn-primary">查看种子</button>
      </div>
    `;

    div.querySelector('button').addEventListener('click', () => loadLinks(it.link, it.title));
    els.results.appendChild(div);
  }
}

function renderLinks(items, contextTitle) {
  els.links.innerHTML = '';
  if (!items.length) {
    els.links.innerHTML = `<div class="card"><div class="sub">没有找到种子/磁力链接</div></div>`;
    return;
  }

  for (const it of items) {
    const type = it.type === 'magnet' ? '磁力链接' : '种子文件';
    const name = it.name || '(未命名)';

    const div = document.createElement('div');
    div.className = 'card';
    div.innerHTML = `
      <div class="row">
        <div style="min-width:0;flex:1">
          <div class="title" title="${escapeHtml(name)}">${escapeHtml(name)}</div>
          <div class="sub">${escapeHtml(type)}${contextTitle ? `  ·  ${escapeHtml(contextTitle)}` : ''}</div>
        </div>
        <button class="btn">下载</button>
      </div>
    `;

    div.querySelector('button').addEventListener('click', async () => {
      try {
        toast('正在提交下载…');
        const r = await apiPost('/api/download', { url: it.url, name });
        if (r.started) {
          toast('已添加到 qBittorrent，开始下载');
        } else {
          toast('已保存种子到 downloads/（下载器未启动或需手动确认）');
        }
      } catch (e) {
        toast(`下载失败：${stringifyErr(e)}`);
      }
    });

    els.links.appendChild(div);
  }
}

function renderVideos(items) {
  if (!els.videos) return;
  els.videos.innerHTML = '';

  if (!items || !items.length) {
    els.videos.innerHTML = '<div class="card"><div class="sub">没有视频文件</div></div>';
    return;
  }

  for (const it of items) {
    const div = document.createElement('div');
    div.className = 'card';

    const name = it.name || '(未命名)';
    const size = fmtBytes(it.size);

    div.innerHTML = `
      <div class="row">
        <div style="min-width:0;flex:1">
          <div class="title" title="${escapeHtml(name)}">${escapeHtml(name)}</div>
          <div class="sub">${escapeHtml(size)}</div>
        </div>
        <button class="btn">播放</button>
      </div>
    `;

    div.querySelector('button').addEventListener('click', () => playVideo(it.url, name));
    els.videos.appendChild(div);
  }
}

function playVideo(url, name) {
  if (!els.video) return;
  
  els.video.pause();
  els.video.removeAttribute('src');
  els.video.load();

  els.video.src = url;

  if (els.playerMeta) els.playerMeta.textContent = name;
  if (els.playerHint) els.playerHint.style.display = 'none';

  const ext = (name.split('.').pop() || '').toLowerCase();
  if (ext === 'mkv') {
    if (els.playerHint) {
      els.playerHint.textContent = '提示：浏览器通常不支持直接播放 MKV，建议用 MP4/WebM，或使用本地播放器。';
      els.playerHint.style.display = 'block';
    }
  }

  els.video.play().catch(() => {
    if (els.playerHint) {
      els.playerHint.textContent = '播放失败：可能是格式不支持或浏览器策略限制。';
      els.playerHint.style.display = 'block';
    }
  });
}

async function loadVideos() {
  try {
    const r = await apiGet('/api/videos');
    const items = r.items || [];
    if (els.videosMeta) els.videosMeta.textContent = `共 ${items.length} 个`;
    renderVideos(items);
  } catch (e) {
    toast(`获取视频失败：${stringifyErr(e)}`);
  }
}

async function loadLinks(url, title) {
  els.linksMeta.textContent = '加载中…';
  els.links.innerHTML = `<div class="card"><div class="sub">加载中…</div></div>`;
  try {
    const r = await apiGet(`/api/links?url=${encodeURIComponent(url)}`);
    const items = r.items || [];
    els.linksMeta.textContent = `${title ? title : '条目'} · ${items.length} 个`;
    renderLinks(items, title);
  } catch (e) {
    els.linksMeta.textContent = '加载失败';
    toast(`获取种子失败：${stringifyErr(e)}`);
  }
}

async function search() {
  const keyword = (els.keyword.value || '').trim();
  if (!keyword) {
    toast('请输入关键词');
    return;
  }

  els.resultMeta.textContent = '搜索中…';
  els.results.innerHTML = `<div class="card"><div class="sub">搜索中…</div></div>`;

  try {
    const r = await apiGet(`/api/search?keyword=${encodeURIComponent(keyword)}`);
    const items = r.items || [];
    els.resultMeta.textContent = `共 ${items.length} 个`;
    renderResults(items);

    els.linksMeta.textContent = '选择一个条目以查看种子';
    els.links.innerHTML = '';
  } catch (e) {
    els.resultMeta.textContent = '搜索失败';
    toast(`搜索失败：${stringifyErr(e)}`);
  }
}

function escapeHtml(s) {
  return String(s ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function stringifyErr(e) {
  if (!e) return '未知错误';
  if (typeof e === 'string') return e;
  if (e instanceof Error) return e.message;
  try {
    return JSON.stringify(e);
  } catch {
    return String(e);
  }
}

els.btnSearch.addEventListener('click', search);
els.keyword.addEventListener('keydown', (ev) => {
  if (ev.key === 'Enter') search();
});
if (els.btnRefreshVideos) {
  els.btnRefreshVideos.addEventListener('click', (ev) => {
    ev.preventDefault?.();
    loadVideos();
  });
}

if (els.btnHeroRefresh) {
  els.btnHeroRefresh.addEventListener('click', loadVideos);
}


if (els.btnDlRefresh) {
  els.btnDlRefresh.addEventListener('click', refreshDownloads);
}

if (els.chkDlAuto) {
  els.chkDlAuto.addEventListener('change', () => {
    if ((location.hash || '').toLowerCase() === '#downloads') {
      startDownloadsPolling();
    }
  });
}


loadVideos();

window.addEventListener('hashchange', route);
route();
