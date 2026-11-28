const S = [
  {
    id: "acct",
    g: "명의도용",
    n: "비대면 계좌개설 안심차단",
    w: "내가 모르는 사이 비대면으로 새 계좌가 만들어지는 걸 막아요.",
    note: "해제 방법은 기관마다 다를 수 있어요.",
    t: ["id", "leak", "dunno"],
    k: ["안심차단", "계좌개설", "계좌 개설"],
  },
  {
    id: "loan",
    g: "명의도용",
    n: "여신거래 안심차단",
    w: "내 이름으로 대출·카드 발급 같은 새 거래가 생기는 걸 막아요. 한 곳에 신청하면 금융권에 함께 적용되는 것으로 안내돼요.",
    note: "해제할 때 영업점 방문이 필요한 경우가 있어요.",
    t: ["id", "leak", "dunno"],
    k: ["대출", "여신"],
  },
  {
    id: "delay",
    g: "송금사기",
    n: "지연이체",
    w: "큰 돈을 보내면 일정 시간 뒤 도착하게 해서, 속았다는 걸 알았을 때 되돌릴 시간을 줘요.",
    note: "받는 사람 계좌에 최소 3시간 뒤 입금돼요. 금융사별로 다를 수 있어요.",
    t: ["scam", "dunno"],
    k: ["지연"],
  },
  {
    id: "acc2",
    g: "송금사기",
    n: "입금계좌 지정",
    w: "미리 정한 계좌 외에는 소액만 보낼 수 있게 해요.",
    note: "새 계좌로 큰 돈을 보내려면 먼저 등록해야 해요.",
    t: ["scam"],
    k: ["입금계좌", "지정"],
  },
  {
    id: "dev",
    g: "해킹",
    n: "단말기 지정",
    w: "미리 정해 둔 휴대폰으로만 이체할 수 있게 해요.",
    note: "기기를 바꾸면 다시 등록해야 해요.",
    t: ["scam", "leak"],
    k: ["단말기"],
  },
  {
    id: "call",
    g: "전화·문자",
    n: "의심 전화 알림 켜기",
    w: "통화 중 AI가 보이스피싱이 의심되면 알려줘요.",
    note: "갤럭시 일부 기종(One UI 8.0 이상)에서 전화 앱 설정으로 켤 수 있어요. 내 기종은 확인이 필요해요.",
    t: ["call"],
    k: ["전화"],
    p: [
      "전화 앱을 열어요.",
      "설정에서 ‘보이스피싱 의심 전화 알림’ 같은 항목을 찾아요.",
      "켜고 나면 아래 버튼으로 표시해 두세요.",
    ],
  },
  {
    id: "sms",
    g: "전화·문자",
    n: "스미싱 문자 확인",
    w: "의심 문자를 붙여 넣으면 스미싱 위험을 알려주는 은행 앱 기능이에요.",
    note: "제공하는 은행이 한정돼 있어요. 이용 가능한 은행은 확인이 필요해요.",
    t: ["sms"],
    k: ["문자", "스미싱"],
    p: [
      "거래하는 은행 앱에 스미싱 확인 메뉴가 있는지 찾아요.",
      "수상한 문자를 붙여 넣어 확인해요.",
      "써 보고 나면 아래 버튼으로 표시해 두세요.",
    ],
  },
  {
    id: "freeze",
    g: "유출 대응",
    n: "전체 계좌 지급정지",
    w: "정보가 유출된 것 같을 때 내 계좌들의 출금을 한 번에 멈출 수 있어요.",
    note: "공식 서비스에서 신청해요. 해제 절차는 확인이 필요해요.",
    t: ["leak"],
    k: ["지급정지"],
    p: [
      "어카운트인포나 파인 같은 공식 서비스 이름으로 직접 검색해 들어가요.",
      "안내에 따라 본인 인증 후 신청해요.",
      "신청하고 나면 아래 버튼으로 표시해 두세요.",
    ],
  },
];
const P = [
  "거래하는 은행 앱을 열어요. 영업점에서도 할 수 있어요.",
  "‘안심차단’ 같은 메뉴를 찾아요. 은행마다 이름과 위치가 달라요.",
  "안내에 따라 본인 인증 후 신청해요.",
  "신청이 끝나면 아래 버튼으로 표시해 두세요.",
];
const W = [
  ["id", "내 이름으로 대출·계좌가 만들어질까 봐"],
  ["scam", "속아서 돈을 보내게 될까 봐"],
  ["call", "수상한 전화가 올까 봐"],
  ["sms", "수상한 문자·링크가 올까 봐"],
  ["leak", "개인정보가 유출된 것 같아서"],
  ["dunno", "잘 모르겠어요"],
];
const CK = [
  ["c1", "내 명의 휴대폰 개통 현황"],
  ["c2", "내 명의 계좌 보유 현황"],
];
const app = document.getElementById("app"),
  ex = {};
let st = { w: [], done: {}, chat: [], up: null, free: "" };
try {
  const o = JSON.parse(localStorage.getItem("ag1") || "{}");
  if (o.w) st.w = o.w;
  if (o.done) st.done = o.done;
} catch (e) {}
const save = () => {
  try {
    localStorage.setItem("ag1", JSON.stringify({ w: st.w, done: st.done }));
  } catch (e) {}
};
const esc = (s) =>
  s.replace(
    /[&<>"]/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c],
  );
const rec = () => {
  const w = st.w.length ? st.w : ["dunno"];
  return S.map((s) => ({ s, n: s.t.filter((x) => w.includes(x)).length }))
    .filter((o) => o.n)
    .sort((a, b) => b.n - a.n)
    .map((o) => o.s);
};
const hd = (t, b) =>
  `<header class="hd"><a href="#${b}" aria-label="뒤로">‹</a><b>${t}</b></header>`;
const nav = (a) =>
  `<nav class="nav">${[
    ["home", "⌂", "홈"],
    ["all", "▦", "전체"],
    ["ask", "?", "질문"],
  ]
    .map(
      ([k, i, l]) =>
        `<a href="#${k}"${a == k ? ' aria-current="page"' : ""}><span class="nav-icon" aria-hidden="true">${i}</span><span>${l}</span></a>`,
    )
    .join("")}</nav>`;
const webHeader = (active) =>
  `<header class="web-header"><div class="web-header-inner"><a class="web-brand" href="#home"><span class="brand-mark" aria-hidden="true">✓</span><b>안심길잡이</b></a><nav class="web-links">${[
    ["home", "홈"],
    ["all", "보호 서비스"],
    ["ask", "질문하기"],
  ]
    .map(
      ([k, label]) =>
        `<a href="#${k}"${active == k ? ' aria-current="page"' : ""}>${label}</a>`,
    )
    .join("")}</nav><span class="web-caption">금융 안전 안내</span></div></header>`;
const card = (s) => {
  const icon = {
    acct: "₩",
    loan: "↗",
    delay: "⇢",
    acc2: "＋",
    dev: "▣",
    call: "☎",
    sms: "✉",
    freeze: "!",
  }[s.id];
  return `<a class="card service-card" href="#guide-${s.id}"><span class="service-icon icon-${s.id}" aria-hidden="true">${icon}</span><span class="service-copy"><span class="service-labels"><span class="tag">${s.g}</span>${st.done[s.id] ? '<span class="tag ok">완료</span>' : ""}</span><b>${s.n}</b><span class="service-desc">${s.w}</span><span class="go">신청 안내 보기 <span aria-hidden="true">›</span></span></span></a>`;
};
const webProgress = (route) => {
  const steps = [
    ["worry", "걱정거리 선택"],
    ["check", "내 상태 확인"],
    ["reco", "보호 설정 안내"],
  ];
  const current =
    route == "worry" ? 0 : route == "check" || route == "read" ? 1 : 2;
  return `<aside class="web-progress"><p class="eyebrow">점검 진행</p><ol>${steps
    .map(
      ([id, label], i) =>
        `<li class="${i < current ? "complete" : i == current ? "current" : ""}"${i == current ? ' aria-current="step"' : ""}><span>${i < current ? "✓" : `0${i + 1}`}</span><a href="#${id}">${label}</a></li>`,
    )
    .join("")}</ol><p class="web-progress-note">${st.w.length ? `${st.w.length}개 걱정거리를 선택했어요.` : "필요한 항목만 골라 차근차근 진행해요."}</p></aside>`;
};
const ans = (q) => {
  const s = S.find((x) => x.k.some((k) => q.includes(k)));
  return s
    ? `${s.n}: ${s.w} 알아둘 점: ${s.note}`
    : "그 부분은 아직 확인된 정보가 없어요. 공식 기관에서 직접 확인해 주세요.";
};
const V = {
  welcome: () =>
    `<section class="welcome-screen"><header class="appbar"><span class="brand-mark" aria-hidden="true">✓</span><b>안심길잡이</b><span class="appbar-caption">금융 안전 안내</span></header><div class="welcome-layout"><main class="welcome-main"><p class="eyebrow">오늘부터 차근차근</p><h1>불안하다면,<br>먼저 내 상태부터<br>확인해 봐요</h1><p class="welcome-copy">필요한 것만 골라 같이 켜 드릴게요.<br>한 번에 하나씩 확인해요.</p><p class="trust"><span class="trust-mark" aria-hidden="true">✓</span><span>송금 · 인증번호 · 계좌번호는 절대 묻지 않아요. 공공기관이 아니에요.</span></p><div class="welcome-actions"><a class="btn" href="#worry">점검 시작하기 <span aria-hidden="true">›</span></a><a class="lnk" href="#home">건너뛰고 홈으로</a></div></main><aside class="welcome-preview"><p class="eyebrow">이용 방법</p><h2>복잡한 설정 없이<br>세 단계로 확인해요</h2><ol class="preview-steps"><li><span>01</span><div><b>걱정거리 선택</b><small>마음에 걸리는 점을 골라요</small></div></li><li><span>02</span><div><b>내 상태 확인</b><small>필요한 것부터 하나씩 확인해요</small></div></li><li><span>03</span><div><b>안심 설정 안내</b><small>공식 서비스에서 직접 설정해요</small></div></li></ol><p class="preview-safety">안심길잡이는 금융기관이나 공공기관이 아니며, 대신 신청하지 않아요.</p></aside></div></section>`,
  worry: () =>
    `${hd("마음에 걸리는 점", "welcome")}<main class="worry-main"><p class="mute">해당하는 항목을 골라 주세요. 여러 개 선택해도 괜찮아요.</p>${W.map(([k, l]) => `<button class="chip" aria-pressed="${st.w.includes(k)}" data-a="tw:${k}">${l}</button>`).join("")}<label class="lb" for="free">그 밖에 직접 적기 <span>(선택)</span></label><input id="free" type="text" value="${esc(st.free)}" placeholder="예: 택배 문자 링크를 눌렀어요"></main><div class="action-dock"><a class="btn" href="#check">다음 <span aria-hidden="true">›</span></a></div>`,
  check: () =>
    `${hd("먼저 내 상태 확인", "worry")}<main class="check-main"><p class="mute">두 가지만 확인하면 충분해요.</p><div class="check-grid">${CK.map(([k, l]) => `<div class="card check-card"><span class="check-symbol" aria-hidden="true">✓</span><div class="check-copy"><b>${l}</b><p class="mute">${st.done[k] ? "확인했어요" : "아직 확인 전이에요"}</p><div class="row"><button class="btn alt" data-a="open:${k}">확인 방법</button><button class="btn${st.done[k] ? " alt" : ""}" aria-pressed="${!!st.done[k]}" data-a="td:${k}">${st.done[k] ? "확인 취소" : "확인했어요"}</button></div>${ex[k] ? '<p class="note">조회 서비스 안내는 데이터 확인 후 연결돼요. 지금은 시안 단계예요.</p>' : ""}</div></div>`).join("")}</div><a class="text-link" href="#read">조회 화면 올려서 쉬운 말로 읽기 <span aria-hidden="true">›</span></a></main><div class="action-dock"><a class="btn" href="#reco">다음: 켜 두면 좋은 것 <span aria-hidden="true">›</span></a></div>`,
  read: () =>
    `${hd("조회 화면 읽기", "check")}<main><p class="mute">이름 · 번호 · 계좌번호는 가려서 올려 주세요. 올린 화면은 저장하지 않아요.</p><label class="upload-card" for="f"><span class="upload-icon" aria-hidden="true">＋</span><b>사진 또는 화면 고르기</b><span class="mute">개인정보를 가린 이미지를 선택해 주세요</span></label><input id="f" type="file" accept="image/*" class="vh">${st.up ? `<img class="pv" src="${st.up}" alt="올린 화면 미리보기"><div class="card"><b>AI 해석 (예시 화면)</b><p>목록의 항목을 하나씩 쉬운 말로 설명해 드려요. 낯선 항목이 있으면 해당 기관에 문의하는 방법을 알려드려요.</p><p class="mute">이상 여부는 판정하지 않아요. 지금은 AI 연결 전이라 예시 문구만 보여요.</p></div>` : ""}</main><div class="action-dock"><a class="btn" href="#reco">다음 <span aria-hidden="true">›</span></a></div>`,
  reco: () => {
    const r = rec(),
      t = r.slice(0, 3),
      rest = S.filter((s) => !t.includes(s));
    return `${hd("이것부터 켜 보세요", "check")}<main class="recommend-main"><p class="mute">걱정하신 점을 기준으로 골랐어요.</p><div class="service-grid">${t.map(card).join("")}</div><details><summary>여유 있을 때 (${rest.length}개)</summary><div class="service-grid">${rest.map(card).join("")}</div></details><a class="btn" href="#home">홈으로</a></main>`;
  },
  guide: (id) => {
    const s = S.find((x) => x.id == id) || S[0],
      d = st.done[s.id];
    return `${hd(s.n, "reco")}<main><span class="tag">${s.g}</span><h2>무엇을 해 주나요</h2><p>${s.w}</p><h2>알아둘 점</h2><p class="note">${s.note}</p><h2>신청 방법 (예시)</h2><ol>${(s.p || P).map((x) => `<li>${x}</li>`).join("")}</ol><p class="mute">이 앱은 대신 신청해 주지 않아요. 공식 앱이나 영업점에서 본인 인증으로 직접 신청해요.</p><button class="btn${d ? " alt" : ""}" data-a="td:${s.id}">${d ? "완료 취소" : "신청했어요"}</button><a class="btn alt" href="#ask">궁금한 점 물어보기</a></main>`;
  },
  done: () => {
    const L = [...CK, ...S.map((s) => [s.id, s.n])].filter(
      (x) => st.done[x[0]],
    );
    return `${hd("안심 요약", "home")}<main><div class="card"><b>지금까지 하신 것</b>${L.length ? `<ul>${L.map((x) => `<li>${x[1]}</li>`).join("")}</ul><p><b>여기까지 하셨어요. 오늘은 충분해요.</b></p>` : '<p class="mute">아직 표시한 항목이 없어요. 천천히 하나씩 해요.</p>'}<p class="mute">모든 피해를 막는다는 뜻은 아니에요. 대표적인 유형에 대비한 상태예요.</p></div><a class="btn" href="#home">홈으로</a></main>`;
  },
  home: () => {
    const t = rec().slice(0, 3),
      ids = [...CK.map((c) => c[0]), ...t.map((s) => s.id)],
      n = ids.filter((i) => st.done[i]).length,
      p = Math.round((100 * n) / ids.length);
    return `<header class="appbar"><span class="brand-mark" aria-hidden="true">✓</span><b>안심길잡이</b><a class="appbar-action" href="#done">안심 요약 <span aria-hidden="true">›</span></a></header><main class="home-main"><section class="progress-panel"><p class="eyebrow">오늘의 점검</p><h1>내 안심 점검표</h1><div class="progress-label"><span>진행 상황</span><b>${n}/${ids.length} 완료</b></div><div class="bar" role="progressbar" aria-label="진행률" aria-valuenow="${p}" aria-valuemin="0" aria-valuemax="100"><i style="width:${p}%"></i></div></section><aside class="home-aside"><a class="summary-row" href="#check"><span class="summary-symbol" aria-hidden="true">✓</span><span><b>내 상태 확인</b><small>${CK.filter((c) => st.done[c[0]]).length}/${CK.length} 확인했어요</small></span><span class="summary-arrow" aria-hidden="true">›</span></a><div class="home-aside-card"><p class="eyebrow">안심 요약</p><p>지금까지 확인한 내용과 남은 항목을 한눈에 볼 수 있어요.</p><a href="#done">요약 보기 <span aria-hidden="true">›</span></a></div></aside><div class="section-heading"><h2>지금 하면 좋은 것</h2><a href="#all">전체 보기 <span aria-hidden="true">›</span></a></div>${t.map(card).join("")}<a class="text-link" href="#worry">걱정거리 다시 고르기</a><p class="mute sm3">시안용 예시 데이터예요. 실제 내용은 공식 기관에서 확인해 주세요.</p></main>${nav("home")}`;
  },
  all: () => {
    const G = [...new Set(S.map((s) => s.g))];
    return `${hd("전체 보호 서비스", "home")}<main class="all-main">${G.map(
      (g) =>
        `<section class="service-group"><h2>${g}</h2><div class="service-grid">${S.filter((s) => s.g == g)
          .map(card)
          .join("")}</div></section>`,
    ).join("")}</main>${nav("all")}`;
  },
  ask: () =>
    `${hd("질문하기", "home")}<main class="ask-main"><p class="trust2">송금 · 인증번호 · 계좌번호는 절대 묻지 않아요.</p>${[["bot", "궁금한 점을 물어보세요. 예: “지연이체 켜면 내 돈이 막히나요?”"], ...st.chat].map(([r, t]) => `<div class="bub ${r}">${t}</div>`).join("")}${["지연이체가 뭐예요?", "안심차단 해제는 어떻게 하나요?"].map((q) => `<button class="chip" data-a="qk:${q}">${q}</button>`).join("")}</main><div class="inp"><input id="q" type="text" aria-label="질문 입력" placeholder="직접 적어 보세요"><button class="btn" data-a="send:">보내기</button></div>${nav("ask")}`,
};
function render(keep) {
  const y = scrollY,
    [n, a] = (location.hash.slice(1) || "welcome").split("-");
  const content = (V[n] || V.welcome)(a);
  const withProgress = ["worry", "check", "read", "reco", "guide"].includes(n);
  app.innerHTML = `${webHeader(n)}${
    withProgress
      ? `<div class="web-workspace">${content}${webProgress(n)}</div>`
      : content
  }`;
  scrollTo(0, keep ? y : 0);
}
function say(t) {
  t = t.trim();
  if (!t) return;
  st.chat.push(["usr", esc(t)], ["bot", ans(t)]);
  render(1);
  scrollTo(0, document.body.scrollHeight);
}
const A = {
  tw: (v) => {
    st.w = st.w.includes(v) ? st.w.filter((x) => x != v) : [...st.w, v];
    save();
    render(1);
  },
  td: (v) => {
    st.done[v] = !st.done[v];
    save();
    render(1);
  },
  open: (v) => {
    ex[v] = !ex[v];
    render(1);
  },
  qk: (v) => say(v),
  send: () => say(document.getElementById("q").value),
};
app.addEventListener("click", (e) => {
  const b = e.target.closest("[data-a]");
  if (!b) return;
  const s = b.dataset.a,
    i = s.indexOf(":");
  A[s.slice(0, i)](s.slice(i + 1));
});
app.addEventListener("input", (e) => {
  if (e.target.id == "free") st.free = e.target.value;
});
app.addEventListener("change", (e) => {
  const f = e.target;
  if (f.id == "f" && f.files[0]) {
    if (st.up) URL.revokeObjectURL(st.up);
    st.up = URL.createObjectURL(f.files[0]);
    render(1);
  }
});
app.addEventListener("keydown", (e) => {
  if (e.key == "Enter" && e.target.id == "q") A.send();
});
addEventListener("hashchange", () => render(0));
render(0);
