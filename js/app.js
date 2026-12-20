import { settings, library, history, quota } from './store.js';
import { YouTubeAPI, grade } from './youtube.js';
import { runAI } from './ai.js';
import { fmtNum, fmtDur, timeAgo, esc, md, toCSV, download } from './util.js';

const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];

let S = settings.load();
let yt = new YouTubeAPI(S.ytKey);
const vCache = new Map();   // id → video
const cCache = new Map();   // id → channel
let state = { query: '', raw: [], nextPage: null, channels: [] };

// ── 공통 UI ─────────────────────────────────
function toast(msg, ms = 2600) {
  const t = $('#toast'); t.textContent = msg; t.classList.remove('hidden');
  clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.add('hidden'), ms);
}
const loading = () => '<div class="loading"><div class="spin"></div></div>';
const empty = (icon, msg) => `<div class="empty"><b>${icon}</b>${msg}</div>`;

function updateQuota() {
  const u = quota.used();
  const el = $('#quota');
  el.textContent = `${u.toLocaleString()} / 10,000`;
  el.classList.toggle('warn', u > 8000);
}

function openSheet(title, html) {
  $('#sheetTitle').textContent = title;
  $('#sheetBody').innerHTML = html;
  $('#sheet').classList.remove('hidden'); $('#sheetBg').classList.remove('hidden');
  $('#sheetBody').scrollTop = 0;
  document.body.style.overflow = 'hidden';
}
function closeSheet() {
  $('#sheet').classList.add('hidden'); $('#sheetBg').classList.add('hidden');
  $('#sheetBody').innerHTML = '';  // 영상 재생 중지
  document.body.style.overflow = '';
}
$('#sheetClose').onclick = closeSheet;
$('#sheetBg').onclick = closeSheet;

function switchView(name) {
  $$('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + name));
  $$('.tabbar button').forEach(b => b.classList.toggle('active', b.dataset.view === name));
  if (name === 'library') renderLibrary();
  if (name === 'favs') renderFavs();
  window.scrollTo(0, 0);
}
$$('.tabbar button').forEach(b => b.onclick = () => switchView(b.dataset.view));

function needKey() {
  if (S.ytKey) return false;
  toast('먼저 [설정]에서 YouTube API 키를 입력해 주세요.');
  switchView('settings');
  return true;
}

let lastAIText = '';
async function withAI(kind, payload, target) {
  target.innerHTML = loading();
  try {
    const r = await runAI(kind, payload, S);
    lastAIText = r.text;
    target.innerHTML = `<div class="ai">${md(r.text)}<div class="engine">분석 엔진: ${esc(r.engine)}</div><div class="btns"><button class="ghost" data-copy>결과 복사</button></div></div>`;
    target.querySelector('[data-copy]').onclick = () => navigator.clipboard?.writeText(r.text).then(() => toast('복사했습니다.'));
  } catch (e) {
    target.innerHTML = `<div class="ai">⚠️ ${esc(e.message)}</div>`;
  }
  updateQuota();
}

// ── 카드 렌더 ───────────────────────────────
function videoCard(v, opts = {}) {
  vCache.set(v.id, v);
  const g = grade(v.multiplier);
  const saved = library.hasVideo(v.id);
  return `<article class="card vcard" data-vid="${v.id}">
    <div class="thumb" data-act="open">
      <img loading="lazy" src="${esc(v.thumb)}" alt="">
      <span class="badge mult ${g.cls}">${v.multiplier == null ? '배율 -' : v.multiplier.toFixed(v.multiplier >= 10 ? 0 : 1) + 'x'} · ${g.label}</span>
      ${v.isShorts ? '<span class="badge sh">Shorts</span>' : ''}
      <span class="badge dur">${fmtDur(v.seconds)}</span>
    </div>
    <div class="info">
      <div class="title" data-act="open">${esc(v.title)}</div>
      <div class="chrow" data-act="channel">${v.channelThumb ? `<img src="${esc(v.channelThumb)}" alt="">` : ''}<span>${esc(v.channelTitle)} · 구독자 ${v.subs == null ? '비공개' : fmtNum(v.subs)}</span></div>
      <div class="meta">
        <span>조회수 <b>${fmtNum(v.views)}</b></span>
        <span>일평균 <b>${fmtNum(Math.round(v.viewsPerDay))}</b></span>
        <span>참여율 <b>${(v.engagement * 100).toFixed(1)}%</b></span>
        <span>${timeAgo(v.publishedAt)}</span>
      </div>
      ${opts.memo ? `<input class="memo" data-memo="${v.id}" placeholder="메모 입력…" value="${esc(v.memo || '')}">` : ''}
      <div class="actions">
        <button data-act="save" class="${saved ? 'on' : ''}">${saved ? '★ 저장됨' : '☆ 보관'}</button>
        <button data-act="ai">🤖 AI분석</button>
        <button data-act="channel">📺 채널</button>
        <button data-act="yt">▶ YouTube</button>
      </div>
    </div>
  </article>`;
}

function channelCard(c) {
  cCache.set(c.id, c);
  const fav = library.hasChannel(c.id);
  const avgV = c.videoCount ? c.views / c.videoCount : 0;
  return `<article class="card ccard" data-cid="${c.id}">
    <img loading="lazy" src="${esc(c.thumb)}" alt="" data-act="canalyze">
    <div class="cinfo" data-act="canalyze">
      <div class="cname">${esc(c.title)}</div>
      <div class="meta"><span>${esc(c.handle)}</span></div>
      <div class="meta">
        <span>구독자 <b>${c.subs == null ? '비공개' : fmtNum(c.subs)}</b></span>
        <span>영상 <b>${fmtNum(c.videoCount)}</b></span>
        <span>총조회 <b>${fmtNum(c.views)}</b></span>
        <span>평균 <b>${fmtNum(Math.round(avgV))}</b></span>
      </div>
    </div>
    <div class="cbtns">
      <button class="primary" data-act="canalyze">분석</button>
      <button class="ghost ${fav ? 'on' : ''}" data-act="fav">${fav ? '⭐ 관심' : '☆ 관심'}</button>
    </div>
  </article>`;
}

// 이벤트 위임 (모든 목록 공통)
document.addEventListener('click', async e => {
  const actEl = e.target.closest('[data-act]');
  if (!actEl) return;
  const act = actEl.dataset.act;
  const vEl = actEl.closest('[data-vid]');
  const cEl = actEl.closest('[data-cid]');
  if (vEl) {
    const v = vCache.get(vEl.dataset.vid);
    if (!v) return;
    if (act === 'open') return openVideo(v);
    if (act === 'ai') return openVideo(v, true);
    if (act === 'yt') return window.open(`https://www.youtube.com/watch?v=${v.id}`, '_blank');
    if (act === 'channel') return openChannel({ id: v.channelId, title: v.channelTitle });
    if (act === 'save') {
      const on = library.toggleVideo(v);
      $$(`[data-vid="${v.id}"] [data-act="save"]`).forEach(b => { b.classList.toggle('on', on); b.textContent = on ? '★ 저장됨' : '☆ 보관'; });
      toast(on ? '보관함에 저장했습니다.' : '보관함에서 삭제했습니다.');
      if (!on && $('#view-library').classList.contains('active')) renderLibrary();
    }
  }
  if (cEl) {
    const c = cCache.get(cEl.dataset.cid);
    if (!c) return;
    if (act === 'canalyze') return openChannel(c);
    if (act === 'fav') {
      const on = library.toggleChannel(c);
      $$(`[data-cid="${c.id}"] [data-act="fav"]`).forEach(b => { b.classList.toggle('on', on); b.textContent = on ? '⭐ 관심' : '☆ 관심'; });
      toast(on ? '관심 채널에 추가했습니다.' : '관심 채널에서 삭제했습니다.');
      if (!on && $('#view-favs').classList.contains('active')) renderFavs();
    }
  }
});
document.addEventListener('change', e => {
  if (e.target.dataset.memo) { library.updateMemo(e.target.dataset.memo, e.target.value); toast('메모 저장'); }
});

// ── 영상 상세 ───────────────────────────────
function openVideo(v, autoAI = false) {
  const g = grade(v.multiplier);
  openSheet(v.title, `
    <iframe class="player" src="https://www.youtube-nocookie.com/embed/${v.id}?playsinline=1" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>
    <h3 style="margin:12px 0 4px;font-size:16px">${esc(v.title)}</h3>
    <div class="chrow" data-cid-link>${esc(v.channelTitle)} · ${new Date(v.publishedAt).toLocaleDateString('ko-KR')}</div>
    <div class="stats">
      <div class="stat"><small>조회수</small><b>${fmtNum(v.views)}</b></div>
      <div class="stat"><small>구독자</small><b>${v.subs == null ? '-' : fmtNum(v.subs)}</b></div>
      <div class="stat"><small>조회수 배율</small><b>${v.multiplier == null ? '-' : v.multiplier.toFixed(2) + 'x'}</b></div>
      <div class="stat"><small>등급</small><b>${g.label}</b></div>
      <div class="stat"><small>좋아요</small><b>${fmtNum(v.likes)}</b></div>
      <div class="stat"><small>댓글</small><b>${fmtNum(v.comments)}</b></div>
    </div>
    ${v.tags.length ? `<p class="hint">🏷️ ${v.tags.slice(0, 15).map(esc).join(' · ')}</p>` : ''}
    <div class="btns">
      <button class="primary" id="vAiBtn">🤖 AI 영상 분석 (댓글 포함)</button>
      <button class="primary" id="vScriptBtn">📝 롱폼 대본 만들기</button>
      <button class="ghost" id="vCopyTitle">제목 복사</button>
      <a class="ghost filebtn" href="${esc(v.thumb.replace(/\/[^/]+$/, '/maxresdefault.jpg'))}" target="_blank" rel="noopener">썸네일 원본</a>
    </div>
    <div id="vAi"></div>`);
  $('#vCopyTitle').onclick = () => navigator.clipboard?.writeText(v.title).then(() => toast('복사했습니다.'));
  const run = async () => {
    const box = $('#vAi'); box.innerHTML = loading();
    const comments = S.ytKey ? await yt.comments(v.id) : [];
    withAI('video', { video: v, comments }, box);
  };
  $('#vAiBtn').onclick = run;
  $('#vScriptBtn').onclick = () => openScript({ topic: v.title, refs: [v], analysis: $('#vAi').innerText.trim() });
  if (autoAI) run();
}

// ── 채널 상세/분석 ──────────────────────────
async function openChannel(c) {
  if (needKey()) return;
  openSheet(c.title || '채널', loading());
  try {
    let ch = cCache.get(c.id);
    if (!ch || !ch.uploads) { ch = (await yt.channelMap([c.id]))[c.id]; }
    if (!ch) throw new Error('채널 정보를 찾을 수 없습니다.');
    cCache.set(ch.id, ch);
    const vids = await yt.channelVideos(ch, 30);
    vids.forEach(v => vCache.set(v.id, v));
    updateQuota();
    const fav = library.hasChannel(ch.id);
    const chrono = [...vids].reverse();
    const max = Math.max(1, ...vids.map(v => v.views));
    const avgViews = vids.length ? vids.reduce((s, v) => s + v.views, 0) / vids.length : 0;
    const best = [...vids].sort((a, b) => b.views - a.views);
    const avgMult = ch.subs ? avgViews / ch.subs : null;
    $('#sheetTitle').textContent = ch.title;
    $('#sheetBody').innerHTML = `
      <div class="ccard" style="padding:0" data-cid="${ch.id}">
        <img src="${esc(ch.thumb)}" alt="">
        <div class="cinfo"><div class="cname">${esc(ch.title)}</div><div class="meta">${esc(ch.handle)} · 개설 ${new Date(ch.publishedAt).getFullYear()}년 ${ch.country ? '· ' + ch.country : ''}</div></div>
        <div class="cbtns"><button class="ghost ${fav ? 'on' : ''}" data-act="fav">${fav ? '⭐ 관심' : '☆ 관심'}</button></div>
      </div>
      <div class="stats">
        <div class="stat"><small>구독자</small><b>${ch.subs == null ? '-' : fmtNum(ch.subs)}</b></div>
        <div class="stat"><small>최근 평균 조회</small><b>${fmtNum(Math.round(avgViews))}</b></div>
        <div class="stat"><small>평균 배율</small><b>${avgMult == null ? '-' : avgMult.toFixed(2) + 'x'}</b></div>
      </div>
      <p class="hint">최근 ${vids.length}개 영상 조회수 추이 (빨강 = 평균의 2배 이상)</p>
      <div class="bars">${chrono.map(v => `<div class="${v.views >= avgViews * 2 ? 'hot' : ''}" style="height:${Math.max(2, v.views / max * 100)}%" title="${esc(v.title)}"></div>`).join('')}</div>
      <h4>🔥 인기 영상</h4>
      <div class="mini">${best.slice(0, 8).map(v => `<div class="mv" data-vid="${v.id}" data-act="open"><img loading="lazy" src="${esc(v.thumb)}" alt=""><p>${fmtNum(v.views)} · ${v.multiplier == null ? '' : v.multiplier.toFixed(1) + 'x'}<br>${esc(v.title)}</p></div>`).join('')}</div>
      <div class="btns" style="margin-top:12px">
        <button class="primary" id="cAiBtn">🤖 AI 채널 분석</button>
        <button class="ghost" id="cCsv">CSV</button>
        <a class="ghost filebtn" href="https://www.youtube.com/channel/${ch.id}" target="_blank" rel="noopener">YouTube에서 보기</a>
      </div>
      <div id="cAi"></div>
      <h4>📋 최근 영상</h4>
      <div class="list">${vids.map(v => videoCard(v)).join('')}</div>`;
    $('#cAiBtn').onclick = () => withAI('channel', { channel: ch, videos: vids }, $('#cAi'));
    $('#cCsv').onclick = () => download(`${ch.title}_영상.csv`, toCSV(vids), 'text/csv');
  } catch (e) {
    $('#sheetBody').innerHTML = `<div class="ai">⚠️ ${esc(e.message)}</div>`;
  }
}

// ── 영상 검색 ───────────────────────────────
$('#filterBtn').onclick = () => $('#filters').classList.toggle('hidden');

function filtersFromUI() {
  const days = +$('#fPeriod').value;
  return {
    publishedAfter: days ? new Date(Date.now() - days * 86400000).toISOString() : '',
    duration: $('#fDuration').value, order: $('#fOrder').value,
    region: S.region, lang: S.lang, maxResults: S.maxResults,
  };
}

function applyClientFilters(list) {
  const type = $('#fType').value, minV = +$('#fMinViews').value, minM = +$('#fMinMult').value, maxS = +$('#fMaxSubs').value;
  let out = list.filter(v =>
    (type === 'all' || (type === 'shorts' ? v.isShorts : !v.isShorts)) &&
    v.views >= minV &&
    (!minM || (v.multiplier != null && v.multiplier >= minM)) &&
    (!maxS || (v.subs != null && v.subs <= maxS)));
  const sort = $('#fSort').value;
  const key = { multiplier: v => v.multiplier ?? -1, views: v => v.views, viewsPerDay: v => v.viewsPerDay, engagement: v => v.engagement, date: v => +new Date(v.publishedAt) }[sort];
  if (key) out = [...out].sort((a, b) => key(b) - key(a));
  return out;
}

function renderVideos() {
  const list = applyClientFilters(state.raw);
  $('#videoToolbar').classList.toggle('hidden', !state.raw.length);
  $('#videoCount').textContent = `${list.length}개 표시 / 전체 ${state.raw.length}개`;
  $('#videoResults').innerHTML = list.length ? list.map(v => videoCard(v)).join('') : empty('🔎', state.raw.length ? '필터 조건에 맞는 영상이 없습니다.' : '검색 결과가 없습니다.');
  $('#moreBtn').classList.toggle('hidden', !state.nextPage);
}
['#fType', '#fMinViews', '#fMinMult', '#fMaxSubs', '#fSort'].forEach(s => $(s).onchange = () => state.raw.length && renderVideos());

async function searchVideos(q, more = false) {
  if (needKey()) return;
  q = q.trim(); if (!q) return;
  if (!more) { state = { ...state, query: q, raw: [], nextPage: null }; $('#videoResults').innerHTML = loading(); history.add(q, 'v'); renderHistory(); }
  else $('#moreBtn').textContent = '불러오는 중…';
  try {
    const r = await yt.searchVideos(q, { ...filtersFromUI(), pageToken: more ? state.nextPage : undefined });
    const seen = new Set(state.raw.map(v => v.id));
    state.raw.push(...r.videos.filter(v => !seen.has(v.id)));
    state.nextPage = r.nextPageToken;
    renderVideos();
  } catch (e) {
    $('#videoResults').innerHTML = `<div class="ai">⚠️ ${esc(e.message)}</div>`;
  }
  $('#moreBtn').textContent = '더 보기 (+100 유닛)';
  updateQuota();
}
$('#videoForm').onsubmit = e => { e.preventDefault(); $('#videoQ').blur(); searchVideos($('#videoQ').value); };
$('#moreBtn').onclick = () => searchVideos(state.query, true);
$('#csvBtn').onclick = () => download(`${state.query}_검색결과.csv`, toCSV(applyClientFilters(state.raw)), 'text/csv');
$('#scriptListBtn').onclick = () => openScript({ topic: state.query, refs: applyClientFilters(state.raw).sort((a, b) => (b.multiplier ?? 0) - (a.multiplier ?? 0)) });
$('#aiListBtn').onclick = () => {
  openSheet(`AI 트렌드 분석: ${state.query}`, '<div id="listAi"></div>');
  withAI('list', { query: state.query, videos: applyClientFilters(state.raw).sort((a, b) => (b.multiplier ?? 0) - (a.multiplier ?? 0)) }, $('#listAi'));
};

function renderHistory() {
  const h = history.list().filter(x => x.type === 'v').slice(0, 10);
  $('#historyChips').innerHTML = h.map(x => `<button class="chip" data-q="${esc(x.q)}">${esc(x.q)}</button>`).join('');
  $$('#historyChips .chip').forEach(b => b.onclick = () => { $('#videoQ').value = b.dataset.q; searchVideos(b.dataset.q); });
}

// ── 롱폼 대본 만들기 ─────────────────────────
function openScript({ topic = '', refs = [], analysis = '' }) {
  openSheet('📝 롱폼 대본 만들기', `
    <label class="field">영상 주제 (자유롭게 고쳐 쓰세요)
      <input id="scTopic" value="${esc(topic)}" placeholder="예: 조선 왕들의 하루 식단">
    </label>
    <div class="row2">
      <label class="field">영상 길이<select id="scMin">
        <option value="5">약 5분</option><option value="8">약 8분</option><option value="10" selected>약 10분</option><option value="15">약 15분</option><option value="20">약 20분</option>
      </select></label>
      <label class="field">말투<select id="scTone">
        <option>차분한 다큐멘터리 내레이션</option><option>친근한 이야기꾼 (반말 섞인 구어체)</option>
        <option>긴장감 있는 미스터리·스릴러</option><option>정보 전달형 강의</option><option>유머러스한 예능 톤</option>
      </select></label>
    </div>
    ${refs.length ? `<p class="hint">참고 영상 ${Math.min(refs.length, 10)}개의 성공 패턴을 반영합니다.${analysis ? ' 앞서 받은 AI 분석도 함께 반영합니다.' : ''}</p>` : ''}
    <div class="btns"><button class="primary" id="scGo">✨ 대본 생성</button></div>
    <p class="hint">Gemini 키가 있으면 완성 대본(1~2분 소요), 없으면 빈칸을 채우는 대본 틀이 나옵니다.</p>
    <div id="scOut"></div>`);
  $('#scGo').onclick = async () => {
    const t = $('#scTopic').value.trim();
    if (!t) return toast('주제를 입력해 주세요.');
    const minutes = +$('#scMin').value, tone = $('#scTone').value;
    const out = $('#scOut');
    $('#scGo').disabled = true;
    await withAI('script', { topic: t, minutes, tone, refs, analysis }, out);
    $('#scGo').disabled = false;
    const text = out.querySelector('.ai')?.innerText || '';
    if (text && !out.querySelector('[data-dl]')) {
      const b = document.createElement('button');
      b.className = 'ghost'; b.dataset.dl = '1'; b.textContent = '📄 대본 파일(.txt) 저장';
      b.onclick = () => download(`대본_${t.slice(0, 20)}.txt`, lastAIText || text);
      out.querySelector('.btns')?.appendChild(b);
    }
  };
}

// ── 채널 검색 ───────────────────────────────
function renderChannels() {
  const min = +$('#cMinSubs').value, sort = $('#cSort').value;
  let list = state.channels.filter(c => !min || (c.subs ?? 0) >= min);
  const key = { subs: c => c.subs ?? 0, views: c => c.views, avg: c => c.videoCount ? c.views / c.videoCount : 0 }[sort];
  if (key) list = [...list].sort((a, b) => key(b) - key(a));
  $('#channelResults').innerHTML = list.length ? list.map(channelCard).join('') : empty('📺', '검색 결과가 없습니다.');
}
$('#cMinSubs').onchange = $('#cSort').onchange = () => state.channels.length && renderChannels();
$('#channelForm').onsubmit = async e => {
  e.preventDefault(); $('#channelQ').blur();
  if (needKey()) return;
  const q = $('#channelQ').value.trim(); if (!q) return;
  $('#channelResults').innerHTML = loading();
  try {
    state.channels = await yt.searchChannels(q, { region: S.region, lang: S.lang });
    history.add(q, 'c');
    renderChannels();
  } catch (err) { $('#channelResults').innerHTML = `<div class="ai">⚠️ ${esc(err.message)}</div>`; }
  updateQuota();
};

// ── 보관함 ─────────────────────────────────
function libraryList() {
  const f = $('#libFilter').value.trim().toLowerCase();
  return library.videos().filter(v => !f || [v.title, v.channelTitle, v.memo].join(' ').toLowerCase().includes(f));
}
function renderLibrary() {
  const list = libraryList();
  $('#libCount').textContent = `저장한 영상 ${library.videos().length}개`;
  $('#libraryResults').innerHTML = list.length ? list.map(v => videoCard(v, { memo: true })).join('') : empty('📁', '영상 카드의 ☆ 보관 버튼으로 저장하세요.');
}
$('#libFilter').oninput = renderLibrary;
$('#libCsvBtn').onclick = () => download('보관함.csv', toCSV(libraryList()), 'text/csv');
$('#libAiBtn').onclick = () => {
  const vs = libraryList();
  if (!vs.length) return toast('보관함이 비어 있습니다.');
  openSheet('보관함 AI 분석', '<div id="libAi"></div>');
  withAI('list', { query: '내 보관함', videos: vs }, $('#libAi'));
};

// ── 관심 채널 ───────────────────────────────
function renderFavs() {
  const list = library.channels();
  $('#favCount').textContent = `관심 채널 ${list.length}개`;
  $('#favResults').innerHTML = list.length ? list.map(channelCard).join('') : empty('⭐', '채널 검색에서 ☆ 관심 버튼으로 추가하세요.');
}
$('#compareBtn').onclick = async () => {
  if (needKey()) return;
  const favs = library.channels();
  if (!favs.length) return toast('관심 채널을 먼저 추가하세요.');
  const box = $('#compareResult');
  box.innerHTML = loading();
  try {
    const fresh = await yt.channelMap(favs.map(c => c.id));
    const rows = [];
    for (const c of favs) {
      const ch = fresh[c.id] || c;
      const vids = await yt.channelVideos(ch, 15);
      vids.forEach(v => vCache.set(v.id, v));
      const avgViews = vids.length ? vids.reduce((s, v) => s + v.views, 0) / vids.length : 0;
      const dates = vids.map(v => +new Date(v.publishedAt));
      const span = dates.length > 1 ? Math.max(1, (Math.max(...dates) - Math.min(...dates)) / 86400000) : 7;
      rows.push({ id: ch.id, title: ch.title, subs: ch.subs, avgViews, avgMult: ch.subs ? avgViews / ch.subs : null,
        perWeek: vids.length / span * 7, best: [...vids].sort((a, b) => b.views - a.views)[0] });
    }
    updateQuota();
    box.innerHTML = `<div class="card pad"><h3>📊 관심 채널 비교</h3>
      <table class="cmp"><tr><th>채널</th><th>구독자</th><th>평균조회</th><th>배율</th><th>주간업로드</th></tr>
      ${[...rows].sort((a, b) => (b.avgMult ?? 0) - (a.avgMult ?? 0)).map(r => `<tr><td>${esc(r.title)}</td><td>${r.subs == null ? '-' : fmtNum(r.subs)}</td><td>${fmtNum(Math.round(r.avgViews))}</td><td>${r.avgMult == null ? '-' : r.avgMult.toFixed(2) + 'x'}</td><td>${r.perWeek.toFixed(1)}</td></tr>`).join('')}
      </table>
      <div class="btns" style="margin-top:10px"><button class="primary" id="cmpAi">🤖 AI 비교 분석</button><button class="ghost" id="cmpClose">닫기</button></div>
      <div id="cmpAiBox"></div></div>`;
    $('#cmpAi').onclick = () => withAI('compare', { rows }, $('#cmpAiBox'));
    $('#cmpClose').onclick = () => box.innerHTML = '';
  } catch (e) { box.innerHTML = `<div class="ai">⚠️ ${esc(e.message)}</div>`; }
};

// ── 설정 ───────────────────────────────────
function fillSettings() {
  $('#sYt').value = S.ytKey; $('#sGem').value = S.geminiKey; $('#sModel').value = S.geminiModel;
  $('#sMode').value = S.aiMode; $('#sRegion').value = S.region; $('#sLang').value = S.lang;
}
function readSettings() {
  return { ...S, ytKey: $('#sYt').value.trim(), geminiKey: $('#sGem').value.trim(),
    geminiModel: $('#sModel').value.trim() || 'gemini-2.5-flash', aiMode: $('#sMode').value,
    region: $('#sRegion').value, lang: $('#sLang').value };
}
$('#saveSettings').onclick = () => {
  S = readSettings(); settings.save(S); yt = new YouTubeAPI(S.ytKey);
  toast('저장했습니다.');
};
$('#testKeys').onclick = async () => {
  S = readSettings(); settings.save(S); yt = new YouTubeAPI(S.ytKey);
  const out = $('#testResult'); out.textContent = '테스트 중…';
  const lines = [];
  try { await yt.call('videos', { part: 'id', chart: 'mostPopular', maxResults: 1, regionCode: S.region }); lines.push('✅ YouTube API 정상'); }
  catch (e) { lines.push('❌ YouTube: ' + e.message); }
  if (S.geminiKey) {
    try { const { askGemini } = await import('./ai.js'); await askGemini('한 단어로 "정상"이라고만 답해.', S); lines.push('✅ Gemini API 정상 (' + S.geminiModel + ')'); }
    catch (e) { lines.push('❌ ' + e.message); }
  } else lines.push('ℹ️ Gemini 키 없음 → 로컬 분석 사용');
  out.innerHTML = lines.map(esc).join('<br>');
  updateQuota();
};
$('#backupBtn').onclick = () => download(`videorecipe_backup_${new Date().toISOString().slice(0, 10)}.json`, JSON.stringify(library.exportAll(), null, 2), 'application/json');
$('#restoreFile').onchange = async e => {
  const f = e.target.files[0]; if (!f) return;
  try { library.importAll(JSON.parse(await f.text())); toast('복원 완료!'); }
  catch (err) { toast('복원 실패: ' + err.message); }
  e.target.value = '';
};
$('#clearHistory').onclick = () => { history.clear(); renderHistory(); toast('검색기록을 삭제했습니다.'); };

// ── PWA 설치 / 오프라인 ─────────────────────
let deferredPrompt = null;
window.addEventListener('beforeinstallprompt', e => { e.preventDefault(); deferredPrompt = e; $('#installBtn').classList.remove('hidden'); });
$('#installBtn').onclick = async () => { if (!deferredPrompt) return; deferredPrompt.prompt(); await deferredPrompt.userChoice; deferredPrompt = null; $('#installBtn').classList.add('hidden'); };
if ('serviceWorker' in navigator) window.addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
window.addEventListener('offline', () => toast('오프라인 상태입니다. 보관함은 계속 볼 수 있어요.'));

// ── 시작 ───────────────────────────────────
fillSettings(); renderHistory(); updateQuota();
if (!S.ytKey) {
  $('#videoResults').innerHTML = empty('👋', '환영합니다!<br>[설정] 탭에서 무료 YouTube API 키를 입력하면 바로 시작할 수 있어요.');
} else {
  $('#videoResults').innerHTML = empty('🔍', '키워드를 검색해 보세요.<br>배율(조회수÷구독자)이 높은 영상이 "기회 영상"입니다.');
}
