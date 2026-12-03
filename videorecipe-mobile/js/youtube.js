// YouTube Data API v3 (무료 할당량: 하루 10,000 유닛)
import { quota } from './store.js';

const BASE = 'https://www.googleapis.com/youtube/v3/';
const COST = { search: 100, videos: 1, channels: 1, playlistItems: 1, commentThreads: 1 };

// 간단 메모리 캐시 (같은 요청 반복 시 쿼터 절약)
const cache = new Map();

export class YouTubeAPI {
  constructor(key) { this.key = key; }

  async call(endpoint, params) {
    if (!this.key) throw new Error('YouTube API 키가 없습니다. [설정] 탭에서 입력해 주세요.');
    const qs = new URLSearchParams({ ...params, key: this.key });
    const url = BASE + endpoint + '?' + qs.toString();
    if (cache.has(url)) return cache.get(url);
    const res = await fetch(url);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const reason = data?.error?.errors?.[0]?.reason || '';
      const msg = data?.error?.message || res.statusText;
      if (reason === 'quotaExceeded') throw new Error('오늘의 YouTube API 무료 할당량을 모두 사용했습니다. 한국시간 오후 4~5시경 초기화됩니다.');
      if (reason === 'keyInvalid' || /API key not valid/i.test(msg)) throw new Error('YouTube API 키가 올바르지 않습니다. 설정을 확인해 주세요.');
      if (/referer|referrer/i.test(msg)) throw new Error('API 키의 웹사이트 제한(HTTP 리퍼러)에 현재 주소가 등록되어 있지 않습니다.');
      throw new Error('YouTube API 오류: ' + msg);
    }
    quota.add(COST[endpoint] || 1);
    cache.set(url, data);
    return data;
  }

  // ── 영상 검색 ──────────────────────────────
  async searchVideos(q, f = {}) {
    const params = {
      part: 'snippet', type: 'video', q,
      maxResults: Math.min(50, f.maxResults || 50),
      order: f.order || 'relevance',
      regionCode: f.region || 'KR',
      relevanceLanguage: f.lang || 'ko',
      safeSearch: 'none',
    };
    if (f.publishedAfter) params.publishedAfter = f.publishedAfter;
    if (f.duration && f.duration !== 'any') params.videoDuration = f.duration;
    if (f.pageToken) params.pageToken = f.pageToken;
    const s = await this.call('search', params);
    const ids = (s.items || []).map(i => i.id.videoId).filter(Boolean);
    const videos = await this.videoDetails(ids);
    return { videos, nextPageToken: s.nextPageToken || null };
  }

  // 영상 상세 + 채널 구독자 → 조회수 배율 계산
  async videoDetails(ids) {
    if (!ids.length) return [];
    const out = [];
    for (let i = 0; i < ids.length; i += 50) {
      const v = await this.call('videos', {
        part: 'snippet,statistics,contentDetails', id: ids.slice(i, i + 50).join(','),
      });
      out.push(...(v.items || []));
    }
    const chMap = await this.channelMap([...new Set(out.map(v => v.snippet.channelId))]);
    return out.map(v => normalizeVideo(v, chMap[v.snippet.channelId]));
  }

  async channelMap(ids) {
    const map = {};
    for (let i = 0; i < ids.length; i += 50) {
      const c = await this.call('channels', {
        part: 'snippet,statistics,contentDetails', id: ids.slice(i, i + 50).join(','),
      });
      (c.items || []).forEach(ch => { map[ch.id] = normalizeChannel(ch); });
    }
    return map;
  }

  // ── 채널 검색 ──────────────────────────────
  async searchChannels(q, f = {}) {
    // @핸들 또는 채널ID 직접 입력 지원 (쿼터 1유닛)
    const t = q.trim();
    if (/^UC[\w-]{22}$/.test(t)) return Object.values(await this.channelMap([t]));
    if (t.startsWith('@')) {
      const c = await this.call('channels', { part: 'snippet,statistics,contentDetails', forHandle: t });
      return (c.items || []).map(normalizeChannel);
    }
    const s = await this.call('search', {
      part: 'snippet', type: 'channel', q: t, maxResults: 50,
      regionCode: f.region || 'KR', relevanceLanguage: f.lang || 'ko',
      order: f.order || 'relevance',
    });
    const ids = (s.items || []).map(i => i.id.channelId || i.snippet.channelId).filter(Boolean);
    const map = await this.channelMap(ids);
    return ids.map(id => map[id]).filter(Boolean);
  }

  // ── 채널 최근 업로드 분석 ───────────────────
  async channelVideos(channel, count = 30) {
    let uploads = channel.uploads;
    if (!uploads) {
      const m = await this.channelMap([channel.id]);
      uploads = m[channel.id]?.uploads;
      channel = m[channel.id] || channel;
    }
    if (!uploads) return [];
    const ids = [];
    let pageToken;
    while (ids.length < count) {
      const p = await this.call('playlistItems', {
        part: 'contentDetails', playlistId: uploads, maxResults: 50, ...(pageToken ? { pageToken } : {}),
      });
      (p.items || []).forEach(i => ids.push(i.contentDetails.videoId));
      pageToken = p.nextPageToken;
      if (!pageToken) break;
    }
    return this.videoDetails(ids.slice(0, count));
  }

  // ── 댓글 (AI 반응 분석용) ───────────────────
  async comments(videoId, max = 50) {
    try {
      const c = await this.call('commentThreads', {
        part: 'snippet', videoId, maxResults: max, order: 'relevance', textFormat: 'plainText',
      });
      return (c.items || []).map(i => ({
        text: i.snippet.topLevelComment.snippet.textDisplay,
        likes: i.snippet.topLevelComment.snippet.likeCount,
      }));
    } catch { return []; } // 댓글 사용 중지 영상
  }
}

// ── 정규화 & 지표 ───────────────────────────
export function normalizeChannel(ch) {
  const s = ch.statistics || {};
  return {
    id: ch.id,
    title: ch.snippet.title,
    handle: ch.snippet.customUrl || '',
    description: ch.snippet.description || '',
    thumb: ch.snippet.thumbnails?.medium?.url || ch.snippet.thumbnails?.default?.url || '',
    country: ch.snippet.country || '',
    publishedAt: ch.snippet.publishedAt,
    subs: s.hiddenSubscriberCount ? null : Number(s.subscriberCount || 0),
    views: Number(s.viewCount || 0),
    videoCount: Number(s.videoCount || 0),
    uploads: ch.contentDetails?.relatedPlaylists?.uploads || '',
  };
}

export function normalizeVideo(v, ch) {
  const st = v.statistics || {};
  const views = Number(st.viewCount || 0);
  const subs = ch?.subs ?? null;
  const seconds = parseDuration(v.contentDetails?.duration);
  const publishedAt = v.snippet.publishedAt;
  const days = Math.max(1, (Date.now() - new Date(publishedAt)) / 86400000);
  return {
    id: v.id,
    title: v.snippet.title,
    description: (v.snippet.description || '').slice(0, 1500),
    tags: (v.snippet.tags || []).slice(0, 30),
    thumb: v.snippet.thumbnails?.high?.url || v.snippet.thumbnails?.medium?.url || '',
    channelId: v.snippet.channelId,
    channelTitle: v.snippet.channelTitle,
    channelThumb: ch?.thumb || '',
    publishedAt,
    views,
    likes: Number(st.likeCount || 0),
    comments: Number(st.commentCount || 0),
    subs,
    seconds,
    isShorts: seconds > 0 && seconds <= 180,
    multiplier: subs ? views / subs : null,        // 조회수 배율 = 조회수 ÷ 구독자
    viewsPerDay: views / days,
    engagement: views ? (Number(st.likeCount || 0) + Number(st.commentCount || 0)) / views : 0,
  };
}

export function parseDuration(iso = '') {
  const m = iso.match(/P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/);
  if (!m) return 0;
  return (+m[1] || 0) * 86400 + (+m[2] || 0) * 3600 + (+m[3] || 0) * 60 + (+m[4] || 0);
}

// 배율 등급 (유튜브 성과 지표)
export function grade(mult) {
  if (mult == null) return { label: '비공개', cls: 'g-none' };
  if (mult >= 10) return { label: '🔥 대박', cls: 'g-s' };
  if (mult >= 3) return { label: '🚀 Great', cls: 'g-a' };
  if (mult >= 1) return { label: '👍 Good', cls: 'g-b' };
  if (mult >= 0.3) return { label: 'Normal', cls: 'g-c' };
  return { label: 'Low', cls: 'g-d' };
}
