/* 안심길잡이 프론트: 화면 구조는 시안 그대로, 데이터는 모두 백엔드 API에서 받는다.
 * 서버 주소 바꾸기: 페이지 주소 뒤에 ?api=http://서버주소:8000
 * 기본값: 로컬 개발 서버(5173)나 파일로 열면 http://localhost:8000,
 * 백엔드가 화면을 함께 내보내는 배포 환경에서는 같은 주소를 쓴다. */
const { createApi, esc } = window.AnsimAPI;
const SAME_ORIGIN = location.protocol.startsWith("http") && location.port !== "5173";
const API_BASE =
  new URLSearchParams(location.search).get("api") || (SAME_ORIGIN ? location.origin : "http://localhost:8000");
const api = createApi(API_BASE);
const BANK = "KB국민은행"; // 시연용 신청 가이드가 있는 은행

const app = document.getElementById("app");
const ICON = {
  loan_block: "↗", account_block: "₩", openbanking_block: "⇄", delay_transfer: "⇢",
  designated_account: "＋", device_designation: "▣", foreign_ip_block: "◎", msafer: "☎",
  malware_scan: "✓", account_lookup: "₩", eprivacy: "@", account_stop_all: "!",
};

let st = {
  sid: null, w: [], free: "", rec: null, concerns: [],
  checks: {}, read: { svc: null, preview: null, result: null, busy: false },
  shot: {}, chat: [], busy: false, flash: "",
};
try {
  const o = JSON.parse(localStorage.getItem("ag2") || "{}");
  Object.assign(st, { sid: o.sid || null, w: o.w || [], free: o.free || "", rec: o.rec || null });
} catch (e) {}
const save = () => {
  try { localStorage.setItem("ag2", JSON.stringify({ sid: st.sid, w: st.w, free: st.free, rec: st.rec })); } catch (e) {}
};

async function ensureSession() {
  if (st.sid) return st.sid;
  st.sid = (await api.session()).session_id;
  save();
  return st.sid;
}
// 서버를 다시 켜서 세션이 사라졌으면 새로 만든다
async function withSession(fn) {
  await ensureSession();
  try { return await fn(st.sid); } catch (e) {
    if (/세션을 찾을 수 없어요/.test(e.message)) { st.sid = null; await ensureSession(); return fn(st.sid); }
    throw e;
  }
}

/* ---------- 공통 조각 ---------- */
const hd = (t, b) => `<header class="hd"><a href="#${b}" aria-label="뒤로">‹</a><b>${esc(t)}</b></header>`;
const nav = (a) =>
  `<nav class="nav">${[["home", "⌂", "홈"], ["all", "▦", "전체"], ["ask", "?", "질문"]]
    .map(([k, i, l]) => `<a href="#${k}"${a == k ? ' aria-current="page"' : ""}><span class="nav-icon" aria-hidden="true">${i}</span><span>${l}</span></a>`)
    .join("")}</nav>`;
const webHeader = (active) =>
  `<header class="web-header"><div class="web-header-inner"><a class="web-brand" href="#home"><span class="brand-mark" aria-hidden="true">✓</span><b>안심길잡이</b></a><nav class="web-links">${[["home", "홈"], ["all", "보호 서비스"], ["ask", "질문하기"]]
    .map(([k, label]) => `<a href="#${k}"${active == k ? ' aria-current="page"' : ""}>${label}</a>`)
    .join("")}</nav><span class="web-caption">금융 안전 안내</span></div></header>`;
const demoTag = (r) => (r && r.demo ? '<span class="tag demo">시연용</span>' : "");
const card = (s, extra = "") =>
  `<a class="card service-card" href="#guide-${esc(s.id)}"><span class="service-icon" aria-hidden="true">${ICON[s.id] || "•"}</span><span class="service-copy"><span class="service-labels">${extra}</span><b>${esc(s.name)}</b><span class="service-desc">${esc(s.easy_name || "")}${s.reason ? ` · ${esc(s.reason)}` : ""}</span>${s.downside ? `<span class="service-desc">알아둘 점: ${esc(s.downside)}</span>` : ""}${s.why ? `<span class="service-desc">${esc(s.why)}</span>` : ""}<span class="go">자세히 보기 <span aria-hidden="true">›</span></span></span></a>`;
const webProgress = (route) => {
  const steps = [["worry", "걱정거리 선택"], ["check", "내 상태 확인"], ["reco", "보호 설정 안내"]];
  const current = route == "worry" ? 0 : route == "check" || route == "read" ? 1 : 2;
  return `<aside class="web-progress"><p class="eyebrow">점검 진행</p><ol>${steps
    .map(([id, label], i) => `<li class="${i < current ? "complete" : i == current ? "current" : ""}"${i == current ? ' aria-current="step"' : ""}><span>${i < current ? "✓" : `0${i + 1}`}</span><a href="#${id}">${label}</a></li>`)
    .join("")}</ol><p class="web-progress-note">${st.w.length ? `${st.w.length}개 걱정거리를 선택했어요.` : "필요한 항목만 골라 차근차근 진행해요."}</p></aside>`;
};
const needStart = (title, back) =>
  `${hd(title, back)}<main><div class="card"><b>먼저 걱정거리를 골라 주세요</b><p class="mute">고른 내용에 맞춰 확인할 것과 켜 둘 것을 알려드려요.</p><a class="btn" href="#worry">걱정거리 고르기 <span aria-hidden="true">›</span></a></div></main>`;
const flash = () => (st.flash ? `<p class="note" role="alert">${esc(st.flash)}</p>` : "");
const FILE_TYPES = "image/png,image/jpeg,image/webp";

/* ---------- 화면 ---------- */
const V = {
  welcome: () =>
    `<section class="welcome-screen"><header class="appbar"><span class="brand-mark" aria-hidden="true">✓</span><b>안심길잡이</b><span class="appbar-caption">금융 안전 안내</span></header><div class="welcome-layout"><main class="welcome-main"><p class="eyebrow">오늘부터 차근차근</p><h1>불안하다면,<br>먼저 내 상태부터<br>확인해 봐요</h1><p class="welcome-copy">필요한 것만 골라 같이 켜 드릴게요.<br>한 번에 하나씩 확인해요.</p><p class="trust"><span class="trust-mark" aria-hidden="true">✓</span><span>송금 · 인증번호 · 계좌번호는 절대 묻지 않아요. 올린 화면은 저장하지 않아요. 공공기관이 아니에요.</span></p><div class="welcome-actions"><a class="btn" href="#worry">점검 시작하기 <span aria-hidden="true">›</span></a><a class="lnk" href="#home">건너뛰고 홈으로</a></div></main><aside class="welcome-preview"><p class="eyebrow">이용 방법</p><h2>복잡한 설정 없이<br>세 단계로 확인해요</h2><ol class="preview-steps"><li><span>01</span><div><b>걱정거리 선택</b><small>마음에 걸리는 점을 골라요</small></div></li><li><span>02</span><div><b>내 상태 확인</b><small>이미 만들어진 게 없는지 확인해요</small></div></li><li><span>03</span><div><b>안심 설정 안내</b><small>공식 서비스에서 직접 설정해요</small></div></li></ol><p class="preview-safety">안심길잡이는 금융기관이나 공공기관이 아니며, 대신 신청하지 않아요.</p></aside></div></section>`,

  worry: async () => {
    if (!st.concerns.length) st.concerns = await api.concerns();
    return `${hd("마음에 걸리는 점", "welcome")}<main class="worry-main"><p class="mute">해당하는 항목을 골라 주세요. 여러 개 선택해도 괜찮아요.</p>${st.concerns
      .map((c) => `<button class="chip" aria-pressed="${st.w.includes(c.id)}" data-a="tw:${esc(c.id)}">${esc(c.label)}</button>`)
      .join("")}<label class="lb" for="free">그 밖에 직접 적기 <span>(선택)</span></label><input id="free" type="text" maxlength="1000" value="${esc(st.free)}" placeholder="예: 택배 문자 링크를 눌렀어요">${flash()}</main><div class="action-dock"><button class="btn" data-a="submitWorry:"${st.busy ? " disabled" : ""}>${st.busy ? "확인하는 중…" : "다음"} <span aria-hidden="true">›</span></button></div>`;
  },

  emergency: async () => {
    const e = await api.emergency();
    return `${hd("지금 바로 해 주세요", "worry")}<main><div class="card"><b>${esc(e.message)}</b><ol>${e.steps
      .map((s) => `<li>${esc(s.text)}</li>`)
      .join("")}</ol><div class="row"><a class="btn" href="tel:112">112 전화</a><a class="btn alt" href="tel:1332">1332 전화</a></div></div><p class="mute">예방 설정은 급한 일을 처리한 뒤에 천천히 해도 괜찮아요.</p><a class="btn alt" href="#home">홈으로</a></main>`;
  },

  check: async () => {
    if (!st.rec) return needStart("먼저 내 상태 확인", "worry");
    const list = st.rec.checks || [];
    await Promise.all(list.map(async (c) => {
      if (!st.checks[c.id]) st.checks[c.id] = { info: await api.checkInfo(c.id), answers: {}, result: null };
    }));
    const cards = list.map((c) => {
      const k = st.checks[c.id], qs = k.info.questions;
      const all = qs.every((q) => typeof k.answers[q.id] === "boolean");
      const res = k.result
        ? `<div class="note"><b>${esc(k.result.message)}</b>${k.result.actions.length ? `<ol>${k.result.actions.map((a) => `<li>${esc(a)}</li>`).join("")}</ol>` : ""}</div>`
        : "";
      return `<div class="card check-card"><span class="check-symbol" aria-hidden="true">${k.result ? "✓" : "?"}</span><div class="check-copy"><b>${esc(c.name)}</b><p class="mute">${esc(c.check_how)}</p>${k.info.verify_status !== "확인됨" ? '<span class="tag">공식 확인 필요</span>' : ""}${qs
        .map((q) => `<p>${esc(q.text)}</p><div class="row"><button class="chip" aria-pressed="${k.answers[q.id] === true}" data-a="ans:${esc(c.id)}|${esc(q.id)}|1">예</button><button class="chip" aria-pressed="${k.answers[q.id] === false}" data-a="ans:${esc(c.id)}|${esc(q.id)}|0">아니오</button></div>`)
        .join("")}<button class="btn${all ? "" : " alt"}" data-a="submitCheck:${esc(c.id)}"${all ? "" : " disabled"}>결과 보기</button>${res}</div></div>`;
    }).join("");
    return `${hd("먼저 내 상태 확인", "worry")}<main class="check-main"><p class="mute">조회 서비스에서 확인한 뒤, 질문에 답해 주세요. 판단은 직접 하시고, 저희는 할 일을 정리해 드려요.</p>${flash()}<div class="check-grid">${cards || '<p class="mute">지금 고른 걱정에는 따로 확인할 것이 없어요.</p>'}</div>${list.length ? '<a class="text-link" href="#read">조회 화면 올려서 쉬운 말로 읽기 (선택) <span aria-hidden="true">›</span></a>' : ""}</main><div class="action-dock"><a class="btn" href="#reco">다음: 켜 두면 좋은 것 <span aria-hidden="true">›</span></a></div>`;
  },

  read: () => {
    if (!st.rec) return needStart("조회 화면 읽기", "check");
    const list = st.rec.checks || [];
    if (!st.read.svc && list.length) st.read.svc = list[0].id;
    const r = st.read.result;
    return `${hd("조회 화면 읽기", "check")}<main><p class="mute">이름 · 번호 · 계좌번호는 가려서 올려 주세요. 올린 화면은 분석 후 바로 지워요.</p><div class="row">${list
      .map((c) => `<button class="chip" aria-pressed="${st.read.svc == c.id}" data-a="readSvc:${esc(c.id)}">${esc(c.easy_name)}</button>`)
      .join("")}</div><label class="upload-card" for="f"><span class="upload-icon" aria-hidden="true">＋</span><b>${st.read.busy ? "읽는 중…" : "사진 또는 화면 고르기"}</b><span class="mute">PNG, JPG, WEBP · 5MB 이하</span></label><input id="f" type="file" accept="${FILE_TYPES}" class="vh">${flash()}${st.read.preview ? `<img class="pv" src="${st.read.preview}" alt="올린 화면 미리보기">` : ""}${r
      ? `<div class="card"><b>화면에서 읽은 내용 ${demoTag(r)}</b>${r.items.length ? `<ul>${r.items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>` : ""}<p>${esc(r.summary)}</p><p class="mute">${esc(r.privacy_notice)} 이상 여부는 판정하지 않아요.</p><a class="btn alt" href="#check">질문에 답하러 가기</a></div>`
      : ""}</main><div class="action-dock"><a class="btn" href="#reco">다음 <span aria-hidden="true">›</span></a></div>`;
  },

  reco: () => {
    if (!st.rec) return needStart("이것부터 켜 보세요", "check");
    const { now = [], later = [], not_needed = [] } = st.rec;
    return `${hd("이것부터 켜 보세요", "check")}<main class="recommend-main"><p class="mute">걱정하신 점을 기준으로 골랐어요.</p><div class="service-grid">${now.map((s) => card(s, '<span class="tag">지금 하면 좋은 것</span>')).join("")}</div>${later.length ? `<details><summary>여유 있을 때 (${later.length}개)</summary><div class="service-grid">${later.map((s) => card(s)).join("")}</div></details>` : ""}${not_needed.length ? `<details><summary>지금은 필요 없어요 (${not_needed.length}개)</summary><div class="service-grid">${not_needed.map((s) => card(s)).join("")}</div></details>` : ""}<a class="btn" href="#home">홈으로</a></main>`;
  },

  guide: async (id) => {
    const [s, sum] = await Promise.all([api.service(id), withSession((sid) => api.summary(sid))]);
    const done = sum.protected.some((p) => p.id == id);
    const bank = s.guide_banks.includes(BANK) ? BANK : s.guide_banks[0];
    const g = bank ? await api.guide(id, bank) : null;
    const shot = st.shot[id];
    const steps = g
      ? `<h2>${esc(bank)} 앱에서 신청하는 방법</h2>${g.steps.some((x) => x.image) ? '<p class="mute">화면은 실제 앱을 캡처한 예시예요. 앱이 업데이트되면 달라질 수 있어요.</p>' : ""}<ol>${g.steps
          .map((x) => `<li${shot && shot.step_no == x.no ? ' class="current" aria-current="step"' : ""}>${shot && shot.step_no == x.no ? "<b>지금 여기 · </b>" : ""}${esc(x.instruction)}${x.image ? `<img class="step-img" src="./assets/${esc(x.image)}" alt="${x.no}단계 화면 예시" loading="lazy">` : ""}</li>`)
          .join("")}</ol>${g.tips && g.tips.length ? `<div class="note"><ul>${g.tips.map((t) => `<li>${esc(t)}</li>`).join("")}</ul></div>` : ""}<label class="upload-card" for="shot"><span class="upload-icon" aria-hidden="true">＋</span><b>막혔다면 지금 화면을 올려 보세요</b><span class="mute">몇 번째 단계인지 알려드려요</span></label><input id="shot" type="file" accept="${FILE_TYPES}" class="vh" data-svc="${esc(id)}" data-bank="${esc(bank)}">${shot ? `<div class="card"><b>${shot.step_no ? `지금 ${shot.step_no}단계예요` : "단계를 확인하지 못했어요"} ${demoTag(shot)}</b><p>${esc(shot.instruction)}</p></div>` : ""}`
      : `<h2>신청하는 곳</h2><ul>${s.apply_where.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>`;
    return `${hd(s.name, "reco")}<main>${s.verify_status !== "확인됨" ? '<span class="tag">공식 확인 필요</span>' : ""}<h2>무엇을 해 주나요</h2><p>${esc(s.blocks)}</p><h2>알아둘 점</h2>${s.downsides.map((d) => `<p class="note">${esc(d)}</p>`).join("")}<p class="mute">해제: ${esc(s.how_to_release)}</p>${steps}${flash()}<p class="mute">이 앱은 대신 신청해 주지 않아요. 공식 앱이나 영업점에서 본인 인증으로 직접 신청해요.</p><button class="btn${done ? " alt" : ""}" data-a="toggleDone:${esc(id)}|${done ? 1 : 0}">${done ? "완료 취소" : "신청했어요"}</button><a class="btn alt" href="#ask">궁금한 점 물어보기</a><p class="mute sm3">출처: ${s.sources.map((x) => esc(x.title)).join(" · ")} (확인일 ${esc(s.verified_at)})</p></main>`;
  },

  done: async () => {
    const sum = await withSession((sid) => api.summary(sid));
    const list = (xs) => `<ul>${xs.map((x) => `<li>${esc(x.name)}</li>`).join("")}</ul>`;
    return `${hd("안심 요약", "home")}<main><div class="card"><b>켜 둔 보호 장치</b>${sum.protected.length ? list(sum.protected) : '<p class="mute">아직 없어요.</p>'}<b>마친 점검</b>${sum.checked.length ? list(sum.checked) : '<p class="mute">아직 없어요.</p>'}<p><b>${esc(sum.message)}</b></p><p class="mute">모든 피해를 막는다는 뜻은 아니에요. 대표적인 유형에 대비한 상태예요.</p></div><a class="btn" href="#home">홈으로</a></main>`;
  },

  home: async () => {
    const sum = await withSession((sid) => api.summary(sid));
    const now = (st.rec && st.rec.now) || [];
    const ids = now.map((s) => s.id);
    const n = sum.protected.filter((p) => ids.includes(p.id)).length;
    const p = ids.length ? Math.round((100 * n) / ids.length) : 0;
    return `<header class="appbar"><span class="brand-mark" aria-hidden="true">✓</span><b>안심길잡이</b><a class="appbar-action" href="#done">안심 요약 <span aria-hidden="true">›</span></a></header><main class="home-main"><section class="progress-panel"><p class="eyebrow">오늘의 점검</p><h1>내 안심 점검표</h1><div class="progress-label"><span>지금 하면 좋은 것</span><b>${n}/${ids.length} 완료</b></div><div class="bar" role="progressbar" aria-label="진행률" aria-valuenow="${p}" aria-valuemin="0" aria-valuemax="100"><i style="width:${p}%"></i></div></section><aside class="home-aside"><a class="summary-row" href="#check"><span class="summary-symbol" aria-hidden="true">✓</span><span><b>내 상태 확인</b><small>${sum.checked.length}개 점검했어요</small></span><span class="summary-arrow" aria-hidden="true">›</span></a><div class="home-aside-card"><p class="eyebrow">안심 요약</p><p>${esc(sum.message)}</p><a href="#done">요약 보기 <span aria-hidden="true">›</span></a></div></aside><div class="section-heading"><h2>지금 하면 좋은 것</h2><a href="#all">전체 보기 <span aria-hidden="true">›</span></a></div>${now.length ? now.map((s) => card(s, sum.protected.some((x) => x.id == s.id) ? '<span class="tag ok">완료</span>' : "")).join("") : '<a class="btn" href="#worry">점검 시작하기</a>'}<a class="text-link" href="#worry">걱정거리 다시 고르기</a></main>${nav("home")}`;
  },

  all: async () => {
    const groups = await api.services();
    return `${hd("전체 보호 서비스", "home")}<main class="all-main">${groups
      .map((g) => {
        const items = g.services.filter((s) => s.kind !== "emergency"); // 긴급용은 평소 목록에서 뺀다
        return items.length
          ? `<section class="service-group"><h2>${esc(g.label)}</h2><div class="service-grid">${items.map((s) => card(s, s.kind == "check" ? '<span class="tag">점검</span>' : "")).join("")}</div></section>`
          : "";
      })
      .join("")}<a class="text-link" href="#emergency">이미 피해가 생겼다면: 긴급 대응 <span aria-hidden="true">›</span></a></main>${nav("all")}`;
  },

  ask: () =>
    `${hd("질문하기", "home")}<main class="ask-main"><p class="trust2">송금 · 인증번호 · 계좌번호는 절대 묻지 않아요.</p>${[["bot", "궁금한 점을 물어보세요. 예: “이거 켜면 대출 못 받나요?”"], ...st.chat]
      .map(([r, t]) => `<div class="bub ${r}">${t}</div>`)
      .join("")}${["여신거래 안심차단 켜면 대출 못 받나요?", "안심차단은 어디서 신청하나요?"]
      .map((q) => `<button class="chip" data-a="qk:${esc(q)}">${esc(q)}</button>`)
      .join("")}</main><div class="inp"><input id="q" type="text" maxlength="1000" aria-label="질문 입력" placeholder="직접 적어 보세요"><button class="btn" data-a="send:"${st.busy ? " disabled" : ""}>보내기</button></div>${nav("ask")}`,
};

/* ---------- 렌더링 ---------- */
let renderSeq = 0;
async function render(keep) {
  const seq = ++renderSeq;
  const y = scrollY;
  const hash = location.hash.slice(1) || "welcome";
  const i = hash.indexOf("-");
  const [n, a] = i < 0 ? [hash, undefined] : [hash.slice(0, i), hash.slice(i + 1)];
  let content;
  try {
    content = await (V[n] || V.welcome)(a);
  } catch (e) {
    content = `${hd("잠시 문제가 생겼어요", "home")}<main><div class="card"><b>${esc(e.message)}</b><p class="mute">연결 주소: ${esc(API_BASE)}</p><button class="btn" data-a="retry:">다시 시도</button></div></main>`;
  }
  if (seq !== renderSeq) return; // 그 사이 다른 화면으로 이동했으면 버린다
  const withProgress = ["worry", "check", "read", "reco", "guide"].includes(n);
  app.innerHTML = `${webHeader(n)}${withProgress ? `<div class="web-workspace">${content}${webProgress(n)}</div>` : content}`;
  st.flash = "";
  scrollTo(0, keep ? y : 0);
}
const go = (hash) => (location.hash == "#" + hash ? render(0) : (location.hash = hash));

async function say(t) {
  t = t.trim();
  if (!t || st.busy) return;
  st.chat.push(["usr", esc(t)]);
  st.busy = true;
  render(1);
  try {
    const service = location.hash.startsWith("#guide-") ? location.hash.slice(7) : null;
    const r = await withSession((sid) => api.chat(sid, t, service));
    if (r.mode == "emergency") {
      st.chat.push(["bot", `${esc(r.answer)}<ol>${r.emergency_steps.map((s) => `<li>${esc(s.text)}</li>`).join("")}</ol><a href="#emergency">긴급 대응 화면 보기 ›</a>`]);
    } else {
      st.chat.push(["bot", esc(r.answer) + (r.sources && r.sources.length ? `<br><small>출처: ${r.sources.map((x) => esc(x.title)).join(" · ")}</small>` : "")]);
    }
  } catch (e) {
    st.chat.push(["bot", esc(e.message)]);
  }
  st.busy = false;
  await render(1);
  scrollTo(0, document.body.scrollHeight);
}

const A = {
  tw: (v) => {
    st.w = st.w.includes(v) ? st.w.filter((x) => x != v) : [...st.w, v];
    save();
    render(1);
  },
  submitWorry: async () => {
    if (st.busy) return;
    st.busy = true;
    render(1);
    try {
      const r = await withSession((sid) => api.recommend(sid, st.w, st.free, BANK));
      st.busy = false;
      if (r.mode == "emergency") { st.rec = null; save(); return go("emergency"); }
      st.rec = r; st.checks = {}; st.read = { svc: null, preview: null, result: null, busy: false };
      save();
      go(r.checks && r.checks.length ? "check" : "reco");
    } catch (e) {
      st.busy = false; st.flash = e.message; render(1);
    }
  },
  ans: (v) => {
    const [svc, q, yes] = v.split("|");
    st.checks[svc].answers[q] = yes == "1";
    st.checks[svc].result = null;
    render(1);
  },
  submitCheck: async (svc) => {
    try {
      st.checks[svc].result = await withSession((sid) => api.checkAnswer(sid, svc, st.checks[svc].answers));
    } catch (e) { st.flash = e.message; }
    render(1);
  },
  readSvc: (v) => { st.read.svc = v; st.read.result = null; render(1); },
  toggleDone: async (v) => {
    const [id, wasDone] = v.split("|");
    try {
      await withSession((sid) => api.progress(sid, id, wasDone == "1" ? "started" : "done"));
    } catch (e) { st.flash = e.message; }
    render(1);
  },
  qk: (v) => say(v),
  send: () => say(document.getElementById("q").value),
  retry: () => render(0),
};

app.addEventListener("click", (e) => {
  const b = e.target.closest("[data-a]");
  if (!b || b.disabled) return;
  const s = b.dataset.a, i = s.indexOf(":");
  A[s.slice(0, i)](s.slice(i + 1));
});
app.addEventListener("input", (e) => {
  if (e.target.id == "free") { st.free = e.target.value; save(); }
});
app.addEventListener("change", async (e) => {
  const f = e.target, file = f.files && f.files[0];
  if (!file) return;
  if (f.id == "f") {
    if (st.read.preview) URL.revokeObjectURL(st.read.preview);
    st.read.preview = URL.createObjectURL(file);
    st.read.busy = true; st.read.result = null;
    render(1);
    try {
      st.read.result = await withSession((sid) => api.interpret(sid, st.read.svc, file, file.name));
    } catch (err) { st.flash = err.message; }
    st.read.busy = false;
    render(1);
  }
  if (f.id == "shot") {
    const svc = f.dataset.svc;
    try {
      // 파일 이름을 그대로 보낸다 (데모 모드는 kb_step3.png 같은 이름으로 단계를 고른다)
      st.shot[svc] = await withSession((sid) => api.screenshot(sid, svc, f.dataset.bank, file, file.name));
    } catch (err) { st.flash = err.message; }
    render(1);
  }
});
app.addEventListener("keydown", (e) => {
  if (e.key == "Enter" && e.target.id == "q") A.send();
});
addEventListener("hashchange", () => render(0));
render(0);
