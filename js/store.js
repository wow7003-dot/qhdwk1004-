// 로컬 저장소 (기기 안에만 저장됨 – 서버로 전송되지 않음)
const NS = 'vr_pro_m1_';

export const store = {
  get(key, fallback) {
    try {
      const v = localStorage.getItem(NS + key);
      return v === null ? fallback : JSON.parse(v);
    } catch { return fallback; }
  },
  set(key, value) {
    localStorage.setItem(NS + key, JSON.stringify(value));
  },
  remove(key) { localStorage.removeItem(NS + key); },
};

export const settings = {
  defaults: {
    ytKey: '',
    geminiKey: '',
    geminiModel: 'gemini-2.5-flash',
    aiMode: 'auto',        // auto | gemini | local
    region: 'KR',
    lang: 'ko',
    maxResults: 50,
  },
  load() { return { ...this.defaults, ...store.get('settings', {}) }; },
  save(s) { store.set('settings', s); },
};

// 보관함(영상) / 관심 채널
export const library = {
  videos() { return store.get('lib_videos', []); },
  hasVideo(id) { return this.videos().some(v => v.id === id); },
  toggleVideo(video) {
    let list = this.videos();
    if (list.some(v => v.id === video.id)) {
      list = list.filter(v => v.id !== video.id);
    } else {
      list.unshift({ ...video, savedAt: Date.now(), memo: '' });
    }
    store.set('lib_videos', list);
    return list.some(v => v.id === video.id);
  },
  updateMemo(id, memo) {
    const list = this.videos().map(v => v.id === id ? { ...v, memo } : v);
    store.set('lib_videos', list);
  },
  channels() { return store.get('fav_channels', []); },
  hasChannel(id) { return this.channels().some(c => c.id === id); },
  toggleChannel(ch) {
    let list = this.channels();
    if (list.some(c => c.id === ch.id)) list = list.filter(c => c.id !== ch.id);
    else list.unshift({ ...ch, savedAt: Date.now() });
    store.set('fav_channels', list);
    return list.some(c => c.id === ch.id);
  },
  exportAll() {
    return {
      app: 'VideoRecipe AI Explorer PRO MOBILE',
      version: '1.0',
      exportedAt: new Date().toISOString(),
      videos: this.videos(),
      channels: this.channels(),
      history: store.get('history', []),
    };
  },
  importAll(data) {
    if (!data || !Array.isArray(data.videos)) throw new Error('올바른 백업 파일이 아닙니다.');
    const mergeById = (a, b) => {
      const map = new Map();
      [...b, ...a].forEach(x => map.set(x.id, x));
      return [...map.values()];
    };
    store.set('lib_videos', mergeById(data.videos, this.videos()));
    store.set('fav_channels', mergeById(data.channels || [], this.channels()));
  },
};

// 검색 기록
export const history = {
  list() { return store.get('history', []); },
  add(q, type) {
    if (!q) return;
    const list = this.list().filter(h => !(h.q === q && h.type === type));
    list.unshift({ q, type, at: Date.now() });
    store.set('history', list.slice(0, 20));
  },
  clear() { store.set('history', []); },
};

// 일일 API 사용량(유튜브 쿼터 추정치, 태평양 시간 자정 리셋 기준 근사)
export const quota = {
  today() {
    const d = new Date(Date.now() - 8 * 3600 * 1000); // PT 근사
    return d.toISOString().slice(0, 10);
  },
  used() {
    const q = store.get('quota', {});
    return q.day === this.today() ? q.used : 0;
  },
  add(units) {
    const used = this.used() + units;
    store.set('quota', { day: this.today(), used });
    return used;
  },
};
