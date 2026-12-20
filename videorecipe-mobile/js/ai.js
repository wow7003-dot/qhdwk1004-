// AI 분석: Gemini 무료 API 우선 → 실패/키 없음 시 로컬(기기 내) 분석으로 자동 전환
import { fmtNum, fmtDur } from './util.js';

const GEMINI = 'https://generativelanguage.googleapis.com/v1beta/models/';

export async function askGemini(prompt, s, maxTokens = 8192) {
  if (!s.geminiKey) throw new Error('Gemini API 키가 없습니다.');
  const res = await fetch(`${GEMINI}${encodeURIComponent(s.geminiModel || 'gemini-2.5-flash')}:generateContent`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': s.geminiKey },
    body: JSON.stringify({
      contents: [{ role: 'user', parts: [{ text: prompt }] }],
      generationConfig: { temperature: 0.7, maxOutputTokens: maxTokens },
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = data?.error?.message || res.statusText;
    if (res.status === 429) throw new Error('Gemini 무료 사용량 한도에 도달했습니다. 잠시 후 다시 시도하세요.');
    throw new Error('Gemini 오류: ' + msg);
  }
  const text = data?.candidates?.[0]?.content?.parts?.map(p => p.text || '').join('') || '';
  if (!text) throw new Error('Gemini 응답이 비어 있습니다.');
  return text;
}

// 모드에 따라 실행. 반환: { text, engine }
export async function runAI(kind, payload, s) {
  const useGemini = s.aiMode === 'gemini' || (s.aiMode === 'auto' && s.geminiKey);
  if (useGemini) {
    try {
      const text = await askGemini(buildPrompt(kind, payload), s, kind === 'script' ? 24000 : 8192);
      return { text, engine: 'Gemini (' + s.geminiModel + ')' };
    } catch (e) {
      if (s.aiMode === 'gemini') throw e;
      const local = localAnalyze(kind, payload);
      return { text: `> ⚠️ ${e.message}\n> 로컬 분석으로 대체했습니다.\n\n` + local, engine: '로컬 분석(대체)' };
    }
  }
  return { text: localAnalyze(kind, payload), engine: '로컬 분석 (무료·오프라인)' };
}

// ── 프롬프트 ─────────────────────────────────
function vLine(v) {
  return `- "${v.title}" | 조회수 ${fmtNum(v.views)} | 구독자 ${v.subs == null ? '비공개' : fmtNum(v.subs)} | 배율 ${v.multiplier == null ? '-' : v.multiplier.toFixed(2) + 'x'} | 길이 ${fmtDur(v.seconds)} | 게시 ${v.publishedAt.slice(0, 10)} | 좋아요 ${fmtNum(v.likes)} | 댓글 ${fmtNum(v.comments)}`;
}

function buildPrompt(kind, p) {
  const head = '너는 유튜브 콘텐츠 전략 분석가다. 한국어로, 모바일 화면에서 읽기 쉽게 마크다운 소제목과 짧은 bullet로 답해라. 근거 없는 수치는 만들지 마라.\n\n';
  if (kind === 'video') {
    const v = p.video;
    return head + `[단일 영상 분석]\n${vLine(v)}\n태그: ${v.tags.join(', ') || '없음'}\n설명(일부): ${v.description.slice(0, 800)}\n\n상위 댓글:\n${(p.comments || []).slice(0, 30).map(c => `- (${c.likes}👍) ${c.text.slice(0, 150)}`).join('\n') || '없음'}\n\n다음을 분석해라:\n1. 이 영상이 잘 된(또는 안 된) 이유 – 제목/썸네일 후킹/주제/타이밍\n2. 시청자 반응 요약 (댓글 기반 긍정·부정·요청사항)\n3. 이 영상의 "성공 레시피" 5단계\n4. 벤치마킹해서 만들 수 있는 새 영상 아이디어 5개 (제목 + 한 줄 기획)\n5. 추천 제목 5개, 추천 태그 10개`;
  }
  if (kind === 'list') {
    return head + `[검색 결과 트렌드 분석] 검색어: "${p.query}"\n상위 영상 (배율 순):\n${p.videos.slice(0, 40).map(vLine).join('\n')}\n\n다음을 분석해라:\n1. 이 키워드에서 터지는 영상의 공통 패턴 (제목 구조, 길이, 주제 각도)\n2. 구독자 대비 조회수 배율이 높은 '기회 영상' TOP 5와 이유\n3. 아직 경쟁이 약한 틈새 주제 5개\n4. 바로 만들 수 있는 영상 기획 5개 (제목 + 썸네일 문구 + 핵심 구성)`;
  }
  if (kind === 'channel') {
    const c = p.channel;
    return head + `[채널 분석] ${c.title} (${c.handle}) | 구독자 ${c.subs == null ? '비공개' : fmtNum(c.subs)} | 총 영상 ${c.videoCount} | 총 조회수 ${fmtNum(c.views)}\n채널 소개: ${c.description.slice(0, 500)}\n\n최근 영상:\n${p.videos.map(vLine).join('\n')}\n\n다음을 분석해라:\n1. 채널 콘셉트와 타깃 시청자\n2. 잘 된 영상 vs 안 된 영상의 차이\n3. 업로드 주기와 영상 길이 전략\n4. 이 채널을 벤치마킹할 때 따라 할 점 / 차별화할 점\n5. 이 채널 스타일로 만들 수 있는 새 영상 아이디어 5개`;
  }
  if (kind === 'script') {
    const refs = (p.refs || []).slice(0, 10).map(vLine).join('\n') || '없음';
    return `너는 조회수 높은 한국 유튜브 롱폼 채널의 메인 작가다. 아래 조건으로 바로 녹음할 수 있는 완성 대본을 써라.
마크다운 소제목과 bullet을 사용하고, 내레이션은 실제로 읽을 문장 그대로 써라. 사실이 불확실한 수치·사건은 지어내지 말고 [확인 필요]라고 표시해라.

[주제] ${p.topic}
[목표 길이] 약 ${p.minutes}분 (내레이션 약 ${p.minutes * 300}자 내외)
[말투] ${p.tone}
[참고한 잘 된 영상]
${refs}
${p.analysis ? `[앞서 받은 분석 요약]\n${p.analysis.slice(0, 2500)}` : ''}

반드시 아래 순서와 소제목으로 출력해라:
# 제목 후보 5개
# 썸네일 문구 3개 (각 10자 이내, 큰 글씨용)
# 0. 오프닝 후킹 (0:00~0:30)
- 내레이션: (시청자가 끝까지 볼 이유를 약속하는 문장)
- 장면: (화면에 보여줄 것)
- 이미지 프롬프트(영문): (AI 이미지 생성용, 16:9, 한 줄)
# 1~N. 본문 챕터 (챕터 ${Math.max(4, Math.round(p.minutes / 2))}개 내외, 각 챕터에 대략 시작 시간 표시)
각 챕터마다:
- 내레이션: (문단 단위로 충분히 길게)
- 장면 1, 장면 2 …: 각 장면마다 "화면 설명" + "이미지 프롬프트(영문)"
- 자막 강조 문구: (한 줄)
# 마무리 (요약 + 다음 영상 예고 + 구독·댓글 유도)
# 영상 설명란 (3~5줄 + 챕터 타임스탬프)
# 태그 15개
# 제작 체크리스트 (그림 장수, 예상 내레이션 길이, BGM 분위기)`;
  }
  if (kind === 'compare') {
    return head + `[관심 채널 비교 분석]\n${p.rows.map(r => `- ${r.title}: 구독자 ${r.subs == null ? '비공개' : fmtNum(r.subs)}, 최근 평균 조회수 ${fmtNum(r.avgViews)}, 평균 배율 ${r.avgMult == null ? '-' : r.avgMult.toFixed(2)}x, 주간 업로드 ${r.perWeek.toFixed(1)}개, 최고 영상 "${r.best?.title || '-'}"`).join('\n')}\n\n1. 채널별 강점/약점\n2. 지금 가장 성장세가 좋은 채널과 이유\n3. 이 채널들 사이에서 내가 공략할 빈 자리(포지셔닝)\n4. 4주 콘텐츠 계획 제안`;
  }
  return head + JSON.stringify(p).slice(0, 8000);
}

// ── 로컬 분석 (API 없이 기기에서 계산) ─────────
const STOP = new Set('the a an and or of to in on for with is are 이 그 저 것 수 등 및 더 를 을 이런 저런 하는 있는 없는 진짜 정말 너무 shorts short 쇼츠 ft feat vs'.split(' '));

function keywords(titles, top = 15) {
  const freq = new Map();
  titles.forEach(t => {
    const words = new Set(t.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').split(/\s+/).filter(w => w.length >= 2 && !STOP.has(w) && !/^\d+$/.test(w)));
    words.forEach(w => freq.set(w, (freq.get(w) || 0) + 1));
  });
  return [...freq.entries()].sort((a, b) => b[1] - a[1]).slice(0, top);
}

function titlePatterns(vs) {
  const n = vs.length || 1;
  const pct = f => Math.round(vs.filter(f).length / n * 100);
  return {
    number: pct(v => /\d/.test(v.title)),
    question: pct(v => /\?|까\b|나요|ㄹ까|일까/.test(v.title)),
    bracket: pct(v => /[\[\]【】()]/.test(v.title)),
    emotion: pct(v => /!|ㅋ|충격|역대|레전드|미친|최고|최악|대박|결국|드디어/.test(v.title)),
    avgLen: Math.round(vs.reduce((s, v) => s + v.title.length, 0) / n),
  };
}

const avg = a => a.length ? a.reduce((s, x) => s + x, 0) / a.length : 0;
const median = a => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y); const m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

function weekdayStats(vs) {
  const names = ['일', '월', '화', '수', '목', '금', '토'];
  const b = names.map(() => []);
  vs.forEach(v => b[new Date(v.publishedAt).getDay()].push(v.views));
  return names.map((n, i) => ({ n, c: b[i].length, avg: avg(b[i]) })).filter(x => x.c);
}

export function localAnalyze(kind, p) {
  if (kind === 'video') return localVideo(p);
  if (kind === 'channel') return localList(p.videos, `채널 「${p.channel.title}」`, p.channel);
  if (kind === 'compare') return localCompare(p.rows);
  if (kind === 'script') return localScript(p);
  return localList(p.videos, `검색어 「${p.query}」`);
}

function localVideo({ video: v, comments = [] }) {
  const g = v.multiplier;
  const verdict = g == null ? '구독자 수가 비공개라 배율을 계산할 수 없습니다.'
    : g >= 10 ? `구독자 대비 **${g.toFixed(1)}배** 조회 – 알고리즘 추천을 크게 탄 **대박 영상**입니다.`
    : g >= 3 ? `구독자 대비 **${g.toFixed(1)}배** – 구독자 밖으로 확산된 **우수 영상**입니다.`
    : g >= 1 ? `구독자 대비 **${g.toFixed(1)}배** – 평균 이상 성과입니다.`
    : `구독자 대비 **${g.toFixed(2)}배** – 주로 기존 구독자에게 소비된 영상입니다.`;
  const pos = /좋|최고|감사|대박|유익|재밌|웃|사랑|굿|good|love|great|best|👍|❤/i;
  const neg = /별로|싫|최악|실망|광고|지루|bad|worst|노잼|거짓|낚시/i;
  const req = /해주세요|해줘|부탁|다음|궁금|알려|please|next/i;
  const cp = comments.filter(c => pos.test(c.text)).length;
  const cn = comments.filter(c => neg.test(c.text)).length;
  const cr = comments.filter(c => req.test(c.text));
  const kw = keywords([v.title, ...v.tags]).slice(0, 8).map(k => k[0]);
  const pt = titlePatterns([v]);
  return `## 📊 성과 진단
- ${verdict}
- 하루 평균 조회수: **${fmtNum(Math.round(v.viewsPerDay))}회**
- 참여율(좋아요+댓글 ÷ 조회수): **${(v.engagement * 100).toFixed(2)}%** ${v.engagement >= 0.04 ? '(매우 높음)' : v.engagement >= 0.02 ? '(양호)' : '(낮음)'}
- 형식: ${v.isShorts ? '쇼츠' : '롱폼'} · ${fmtDur(v.seconds)}

## 🏷️ 제목 구조
- 길이 ${v.title.length}자 · 숫자 ${pt.number ? '✅' : '❌'} · 질문형 ${pt.question ? '✅' : '❌'} · 괄호 ${pt.bracket ? '✅' : '❌'} · 감정 단어 ${pt.emotion ? '✅' : '❌'}
- 핵심 키워드: ${kw.join(', ') || '-'}

## 💬 댓글 반응 (상위 ${comments.length}개)
- 긍정 ${cp}개 · 부정 ${cn}개 · 요청/질문 ${cr.length}개
${cr.slice(0, 3).map(c => `- 요청: "${c.text.slice(0, 80)}"`).join('\n')}

## 🍳 성공 레시피 (벤치마킹 포인트)
1. 주제 키워드 「${kw.slice(0, 3).join(' · ') || v.title.slice(0, 15)}」를 제목 앞부분에 배치
2. ${pt.number ? '숫자로 구체성 제공 (유지)' : '숫자(기간·금액·순위)를 넣어 구체성 강화'}
3. ${v.isShorts ? '첫 1초에 결론/반전 제시' : '첫 30초 안에 영상의 핵심 약속 제시'}
4. 댓글 요청사항을 다음 영상 주제로 활용
5. 비슷한 길이(${fmtDur(v.seconds)})와 형식 유지

> 💡 더 깊은 분석은 [설정]에서 Gemini 무료 키를 넣으면 자동으로 사용됩니다.`;
}

function localList(vs, label, ch) {
  if (!vs.length) return '분석할 영상이 없습니다.';
  const withM = vs.filter(v => v.multiplier != null);
  const top = [...withM].sort((a, b) => b.multiplier - a.multiplier).slice(0, 5);
  const topViews = [...vs].sort((a, b) => b.views - a.views).slice(0, Math.max(3, Math.ceil(vs.length / 4)));
  const kwAll = keywords(vs.map(v => v.title), 12);
  const kwTop = keywords(topViews.map(v => v.title), 8);
  const pAll = titlePatterns(vs), pTop = titlePatterns(topViews);
  const shorts = vs.filter(v => v.isShorts), longs = vs.filter(v => !v.isShorts);
  const wd = weekdayStats(vs).sort((a, b) => b.avg - a.avg);
  let cadence = '';
  if (ch) {
    const dates = vs.map(v => +new Date(v.publishedAt)).sort((a, b) => b - a);
    const spanDays = Math.max(1, (dates[0] - dates[dates.length - 1]) / 86400000);
    cadence = `- 업로드 주기: 약 **${(vs.length / spanDays * 7).toFixed(1)}개/주**\n- 채널 평균 조회수(최근 ${vs.length}개): **${fmtNum(Math.round(avg(vs.map(v => v.views))))}** · 중앙값 ${fmtNum(Math.round(median(vs.map(v => v.views))))}\n`;
  }
  return `## 📊 ${label} 요약 (${vs.length}개 영상)
${cadence}- 평균 배율: **${withM.length ? avg(withM.map(v => v.multiplier)).toFixed(2) + 'x' : '-'}** · 중앙값 ${withM.length ? median(withM.map(v => v.multiplier)).toFixed(2) + 'x' : '-'}
- 쇼츠 ${shorts.length}개 (평균 ${fmtNum(Math.round(avg(shorts.map(v => v.views))))}회) / 롱폼 ${longs.length}개 (평균 ${fmtNum(Math.round(avg(longs.map(v => v.views))))}회)
- 평균 참여율 ${(avg(vs.map(v => v.engagement)) * 100).toFixed(2)}%

## 🚀 기회 영상 TOP 5 (구독자 대비 조회수 배율)
${top.map((v, i) => `${i + 1}. **${v.multiplier.toFixed(1)}x** – ${v.title} (${v.channelTitle}, 구독자 ${fmtNum(v.subs)})`).join('\n') || '- 데이터 부족'}

## 🔑 키워드
- 전체 자주 쓰인 단어: ${kwAll.map(k => `${k[0]}(${k[1]})`).join(', ')}
- 상위 조회 영상 키워드: ${kwTop.map(k => k[0]).join(', ')}

## 🏷️ 제목 패턴 (전체 → 상위 영상)
- 숫자 포함: ${pAll.number}% → **${pTop.number}%**
- 질문형: ${pAll.question}% → **${pTop.question}%**
- 괄호/태그: ${pAll.bracket}% → **${pTop.bracket}%**
- 감정·자극 단어: ${pAll.emotion}% → **${pTop.emotion}%**
- 평균 제목 길이: ${pAll.avgLen}자 → **${pTop.avgLen}자**

## 📅 요일별 평균 조회수
${wd.map(d => `- ${d.n}요일: ${fmtNum(Math.round(d.avg))} (${d.c}개)`).join('\n')}

## 🍳 추천 레시피
1. 상위 키워드 「${kwTop.slice(0, 3).map(k => k[0]).join(' · ')}」 조합으로 제목 구성
2. 제목 길이 ${pTop.avgLen}자 내외, ${pTop.number >= 50 ? '숫자 포함 권장' : '숫자는 선택'}${pTop.question >= 30 ? ', 질문형 효과적' : ''}
3. ${avg(shorts.map(v => v.views)) > avg(longs.map(v => v.views)) ? '이 분야는 **쇼츠** 반응이 더 좋음' : '이 분야는 **롱폼** 반응이 더 좋음'}
4. 배율 TOP 영상의 주제를 다른 각도로 재해석
${wd[0] ? `5. 업로드 추천 요일: **${wd[0].n}요일**` : ''}

> 💡 Gemini 무료 키를 넣으면 기획안·제목 추천까지 받을 수 있습니다.`;
}

function localCompare(rows) {
  const sorted = [...rows].sort((a, b) => (b.avgMult || 0) - (a.avgMult || 0));
  return `## 📊 관심 채널 비교 (${rows.length}개)
${sorted.map((r, i) => `${i + 1}. **${r.title}** – 평균 배율 ${r.avgMult == null ? '-' : r.avgMult.toFixed(2) + 'x'}, 평균 조회수 ${fmtNum(Math.round(r.avgViews))}, 주 ${r.perWeek.toFixed(1)}회 업로드`).join('\n')}

## 🏆 요약
- 배율 1위(성장 탄력): **${sorted[0]?.title || '-'}**
- 업로드 가장 활발: **${[...rows].sort((a, b) => b.perWeek - a.perWeek)[0]?.title || '-'}**
- 평균 조회수 1위: **${[...rows].sort((a, b) => b.avgViews - a.avgViews)[0]?.title || '-'}**

## 🔥 채널별 최고 영상
${rows.map(r => `- ${r.title}: ${r.best ? `"${r.best.title}" (${fmtNum(r.best.views)}회, ${r.best.multiplier ? r.best.multiplier.toFixed(1) + 'x' : '-'})` : '-'}`).join('\n')}`;
}

// 로컬 대본 틀 (Gemini 없이) – 빈칸을 채워 쓰는 구조 가이드
function localScript(p) {
  const n = Math.max(4, Math.round(p.minutes / 2));
  const kw = keywords([p.topic, ...(p.refs || []).map(v => v.title)], 6).map(k => k[0]);
  const per = Math.round((p.minutes * 60 - 60) / n);
  const t = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  const chapters = Array.from({ length: n }, (_, i) => `## ${i + 1}. 챕터 ${i + 1} (${t(30 + i * per)}~)
- 내레이션: (약 ${Math.round(p.minutes * 300 / n)}자) 「${p.topic}」의 ${['배경/시작', '핵심 사실', '반전 포인트', '구체적 사례', '숫자로 보는 결과', '오해와 진실', '실전 팁', '정리'][i % 8]}을(를) 이야기합니다.
- 장면: 그림 ${Math.max(2, Math.round(per / 15))}장 (15초마다 1장 교체 권장)
- 이미지 프롬프트(영문): cinematic illustration of ${kw[0] || 'the topic'}, scene ${i + 1}, 16:9, detailed
- 자막 강조 문구: (이 챕터의 한 줄 요약)`).join('\n\n');
  return `> ℹ️ 로컬 모드: 완성 대본 대신 **빈칸을 채우는 대본 틀**입니다. [설정]에 Gemini 무료 키를 넣으면 내레이션까지 완성된 대본이 나옵니다.

# 제목 후보
- ${p.topic}, 아무도 몰랐던 진짜 이야기
- ${p.minutes}분 만에 정리하는 ${p.topic}
- ${p.topic}의 결말 (끝까지 보세요)

# 썸네일 문구
- ${(kw[0] || p.topic).slice(0, 8)}의 진실
- 결국 이렇게 됐다

# 0. 오프닝 후킹 (0:00~0:30)
- 내레이션: "${p.topic}… 사실 우리가 알던 것과 완전히 다릅니다. 오늘 영상 끝까지 보시면 그 이유를 알게 됩니다."
- 장면: 가장 강렬한 그림 1장 + 큰 자막
- 이미지 프롬프트(영문): dramatic cinematic shot about ${kw[0] || 'the topic'}, 16:9

${chapters}

# 마무리
- 내레이션: 오늘 내용 3줄 요약 → "다음 영상에서는 ○○를 다룹니다" → 구독·좋아요·댓글 질문 하나

# 제작 체크리스트
- 목표 길이 ${p.minutes}분 · 내레이션 약 ${p.minutes * 300}자 · 그림 약 ${p.minutes * 4}장
- 말투: ${p.tone}
- 핵심 키워드: ${kw.join(', ')}`;
}
