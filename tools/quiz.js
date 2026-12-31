/* 퀴즈 문제 검사 도구. 문제는 quiz-data.js에 사람이 직접 쓴다.
     node tools/quiz.js          형식을 검사한다. 어긋난 것이 있으면 적어 준다
     node tools/quiz.js show     질문과 보기만 뽑는다(첫 보기가 정답). 뒤에 q12나 낱말을 적으면 그 문제만 풀이까지 보여 준다
     node tools/quiz.js todo     아직 문제가 없는 작곡가 · 용어 · 악기를 보여 준다
   쓰는 방법은 CLAUDE.md '오늘의 퀴즈'에 있다. */
global.window = {};
const path = require('path');
require(path.join(__dirname, '..', 'study-data.js'));
require(path.join(__dirname, '..', 'quiz-data.js'));
const study = window.CLASSIC_STUDY_DATA, quiz = window.CLASSIC_QUIZ;
const GROUPS = ['대표곡', '작곡가', '시대', '용어', '악기 · 편성'];
const composer = (s) => study.composers.find((c) => c.short === s);
const see = {
  composer: (v) => !!composer(v),
  work: (v) => { const [s, i] = v.split('::'); return !!composer(s) && !!composer(s).works[i]; },
  era: (v) => study.eras.some((e) => e.name === v),
  term: (v) => study.terms.some((t) => t.name === v),
  'dictionary-item': (v) => {
    const [title, name] = v.split('::');
    const rows = title === '연주와 편성' ? study.instruments.sections.flatMap((s) => s.items) : study.reading.catalogues.concat(study.reading.keys || []);
    return rows.some((r) => (Array.isArray(r) ? r[0] : r.name) === name);
  }
};
const bare = (s) => s.replace(/[\s「」'·,.]/g, '');

function check() {
  const bad = [], say = (id, m) => bad.push(id + ' ' + m), ids = new Set(), asks = new Set();
  let last = 0;
  for (const q of quiz.items) {
    const id = q.id, wrong = Object.keys(q.wrong || {}), opts = [q.answer, ...wrong];
    if (!/^q\d+$/.test(id) || ids.has(id)) say(id, '번호가 겹치거나 모양이 다르다');
    if (+id.slice(1) <= last) say(id, '번호는 뒤로 갈수록 커야 한다');
    last = +id.slice(1); ids.add(id);
    if (asks.has(bare(q.ask))) say(id, '같은 질문이 또 있다'); asks.add(bare(q.ask));
    if (!GROUPS.includes(q.group)) say(id, '분야 이름이 다르다: ' + q.group);
    if (![1, 2, 3].includes(q.level)) say(id, '난이도는 1 · 2 · 3이다');
    if (!/(까요|나요|가요)\?$/.test(q.ask) || q.ask.split('?').length !== 2) say(id, '질문 한 문장이 아니다: ' + q.ask);
    if (q.ask.length < 12 || q.ask.length > 66) say(id, '질문 길이 ' + q.ask.length + '자: ' + q.ask);
    if (/_{2,}|다음 설명|이 설명에/.test(q.ask)) say(id, '빈칸이나 옛 문제 말투가 있다');
    if (opts.length !== 4 || new Set(opts.map(bare)).size !== 4) say(id, '보기는 서로 다른 넷이어야 한다');
    opts.forEach((o) => { if (o.length > 22) say(id, '보기가 길다(' + o.length + '자): ' + o); });
    if (bare(q.answer).length > 1 && bare(q.ask).includes(bare(q.answer)) && !wrong.every((o) => bare(q.ask).includes(bare(o)))) say(id, '질문에 답이 들어 있다: ' + q.answer);
    const len = wrong.map((o) => o.length), mean = len.reduce((a, b) => a + b, 0) / 3;
    if (q.answer[0] !== '「' && q.answer.length > 9 && q.answer.length > Math.max(...len) + 5 && q.answer.length > mean * 1.6) say(id, '정답만 길어서 눈에 띈다: ' + opts.join(' / '));
    if (!/다\.$/.test(q.why) || q.why.length < 15 || q.why.length > 130) say(id, '풀이 모양이 다르다(' + q.why.length + '자): ' + q.why);
    if (q.why.split(/다\. /).length > 3) say(id, '풀이가 세 문장을 넘는다');
    wrong.forEach((o) => { const m = q.wrong[o]; if (!/다\.$/.test(m) || m.length < 8 || m.length > 80) say(id, '틀린 보기의 까닭: ' + o + ' → ' + m); });
    const [kind, ...rest] = q.see.split(':');
    if (!see[kind] || !see[kind](rest.join(':'))) say(id, '출처가 노트에 없다: ' + q.see);
  }
  const events = new Set(study.timeline.map((t) => t[1]).concat(study.composers.map((c) => c.short + ' 출생'))), used = new Set();
  for (const o of quiz.order) {
    if (!events.has(o.event) || used.has(o.event)) say('순서', '연대기에 없거나 겹친다: ' + o.event); used.add(o.event);
    if (/\d{3,4}년|세기|바로크|고전 시대|낭만 시대|르네상스|중세|근현대/.test(o.title + o.about)) say('순서', '때가 드러난다: ' + o.title + ' / ' + o.about);
    if (!/다\.$/.test(o.about) || o.about.length < 20 || o.about.length > 95) say('순서', '설명 모양이 다르다(' + o.about.length + '자): ' + o.about);
  }
  const on = quiz.items.filter((q) => !q.closed), n = (f) => on.filter(f).length;
  console.log('내는 문제 ' + on.length + ' · 더 내지 않는 문제 ' + (quiz.items.length - on.length) + ' · 순서 맞추기 사건 ' + quiz.order.length);
  console.log('난이도 ' + [1, 2, 3].map((l) => l + '단계 ' + n((q) => q.level === l)).join(' · ') + ' / 분야 ' + GROUPS.map((g) => g + ' ' + n((q) => q.group === g)).join(' · '));
  const how = n((q) => /왜|어떻게|까닭|무슨 뜻|어떤 뜻|무슨 말|차이|다를까|달랐|달라|좋을까|무엇을 (하|알|뜻|나타)|어떤 (느낌|이야기|일|상황|때|차례|음악|춤|공연|곡)|무엇이 좋/.test(q.ask));
  console.log('왜 · 어떻게 · 무슨 뜻을 묻는 문제 약 ' + Math.round(how * 100 / on.length) + '%');
  if (bad.length) { console.log('\n고칠 것 ' + bad.length + '개\n' + bad.join('\n')); process.exitCode = 1; } else console.log('어긋난 것 없음');
}
function show(word) {
  for (const q of quiz.items) {
    const wrong = Object.keys(q.wrong);
    if (word && q.id !== word && !JSON.stringify(q).includes(word)) continue;
    console.log(q.id + (q.closed ? ' (더 내지 않음)' : '') + ' [' + q.level + '] ' + q.ask + '\n    ' + [q.answer, ...wrong].join(' / '));
    if (word) console.log('    풀이: ' + q.why + '\n' + wrong.map((o) => '    ✕ ' + o + ': ' + q.wrong[o]).join('\n') + '\n    출처: ' + q.see);
  }
}
function todo() {
  const all = quiz.items.map((q) => q.see), has = (s) => all.some((x) => x === s || x.startsWith(s + '::'));
  console.log('작곡가: ' + study.composers.filter((c) => !has('composer:' + c.short) && !has('work:' + c.short)).map((c) => c.short).join(', '));
  console.log('용어: ' + study.terms.filter((t) => !has('term:' + t.name)).map((t) => t.name).join(', '));
  console.log('악기 · 편성: ' + study.instruments.sections.flatMap((s) => s.items).map((r) => r[0]).filter((n) => !has('dictionary-item:연주와 편성::' + n)).join(', '));
}
const cmd = process.argv[2];
if (cmd === 'show') show(process.argv[3]); else if (cmd === 'todo') todo(); else check();
