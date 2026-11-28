# 안심길잡이 백엔드 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 걱정 유형 → 보호 서비스 추천 → 신청 안내 → AI 질의응답·스크린샷 확인 → 완료 체크까지 동작하는 FastAPI 백엔드.

**Architecture:** 검수된 JSON 데이터를 메모리에 로드하고, 추천은 규칙 기반 점수로 결정한다. LLM은 `ai_gateway` 한곳에서만 호출하며 분류·설명·단계 번호 선택만 맡고, 모든 사용자 응답은 `safety.sanitize`를 거친다. 세션과 진행 상태만 SQLite에 저장한다.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic v2, httpx, sqlite3, pytest.

**Spec:** `docs/superpowers/specs/2026-11-29-anshim-backend-design.md`

## Global Constraints
- `LLM_PROVIDER` 기본값 `none`; 키 없이 모든 API가 동작해야 함.
- 채팅 원문·스크린샷은 DB와 디스크에 저장하지 않음.
- 추천 점수: `match*3 + effect*2 - difficulty - (2 if cost>0)`, `now` 기준 `>= 12`, 최대 3개.
- 반복 질문: 같은 정규화 질문이 3회를 초과하면(4번째부터) 마무리 응답.
- 스크린샷 최대 5MB, `image/png|jpeg|webp`만.
- 모든 사용자 노출 문자열은 `sanitize()` 통과.
- 응답·코드 주석의 사용자 문구는 한국어.

## Review Focus
1. 일반 걱정을 골랐는데 자유 서술에 "돈 보냈어요"가 있음 → `mode == "emergency"` (Task 4 테스트).
2. 없는 concern/service id → 422/404, 500 아님 (Task 7 테스트).
3. LLM이 깨진 JSON 반환·타임아웃 → 대체 결과, 500 아님 (Task 5 테스트).
4. 스크린샷 크기 초과·이미지 아님 → 400 (Task 8 테스트).
5. concern_ids 빈 배열 또는 `unsure`만 → 기본 보호 세트 반환 (Task 2 테스트).

---

### Task 1: 데이터 파일과 로더

**Files:**
- Create: `data/services.json`, `data/emergency.json`, `data/whitelist.json`, `data/basic_set.json`, `data/guides/demo_bank__loan_block.json`
- Create: `app/__init__.py`, `app/data_loader.py`
- Test: `tests/test_data_loader.py`

**Interfaces:**
- Produces: `load_data(data_dir: Path) -> AppData`; `AppData` dataclass fields `concerns: list[dict]`, `services: dict[str, dict]`, `emergency: dict`, `whitelist: list[str]`, `basic_set: list[str]`, `guides: dict[tuple[str, str], dict]` (key `(bank, service_id)`).

- [ ] Step 1: Test `test_load_real_data` — every service has keys `id,name,easy_name,blocks,concerns,effect,difficulty,cost,apply_where,how_to_release,downsides,faq,sources,verified_at`; every `concerns` key is a known concern id; every `basic_set` id exists; guide `("예시은행","loan_block")` has ≥3 steps each with `no,instruction,screen_hint,key_texts`. Test `test_invalid_service_raises` with tmp dir missing a key → `ValueError`.
- [ ] Step 2: Run `pytest tests/test_data_loader.py -v` → FAIL (module missing).
- [ ] Step 3: Write data (10 services: loan_block, account_block, openbanking_block, delay_transfer, designated_account, device_designation, foreign_ip_block, msafer, account_stop_all, malware_scan) using only facts confirmed in conversation; unverified numbers omitted; `verified_at: "2026-11-29"`. Implement loader with validation.
- [ ] Step 4: Run → PASS.
- [ ] Step 5: Commit `feat: protection service data and loader`.

### Task 2: 추천 엔진

**Files:** Create `app/core/__init__.py`, `app/core/recommender.py`; Test `tests/test_recommender.py`

**Interfaces:**
- Consumes: `AppData.services`, `AppData.basic_set`, `AppData.concerns`.
- Produces: `recommend(data: AppData, concern_ids: list[str]) -> Recommendation`; `Recommendation` dataclass `now: list[dict]`, `later: list[dict]`, `not_needed: list[dict]`; items `{"id", "name", "easy_name", "reason"}` plus `"downside"` (first of downsides or None) for now/later and `"why"` for not_needed.

- [ ] Step 1: Tests: `["identity"]` → now ids contain `loan_block` and `account_block`, len ≤3; same input twice → identical; `foreign_ip_block` in not_needed for `["identity"]`; `[]` and `["unsure"]` → now ids == basic_set[:3]; paid service (cost>0) ranks below equal free one.
- [ ] Step 2: Run → FAIL.
- [ ] Step 3: Implement per Global Constraints formula; sort by (-score, id) for determinism; reason text `"'{concern label}' 걱정에 직접 도움이 돼요"` using highest-matching concern.
- [ ] Step 4: Run → PASS. Step 5: Commit.

### Task 3: 안전 필터

**Files:** Create `app/core/safety.py`; Test `tests/test_safety.py`

**Interfaces:** Produces `sanitize(text: str, whitelist: list[str]) -> str`; constant `SAFE_REPLACEMENT: str`.

- [ ] Step 1: Tests: `"900101-1234567"` masked; `"1234-5678-9012-3456"` masked; `"110-123-456789"` masked; text containing `"인증번호를 알려"` → returns `SAFE_REPLACEMENT`; `https://evil.com/x` removed, `https://www.fsc.go.kr/a` kept; `"100% 안전"` → contains `"대표 유형에 대비"`.
- [ ] Step 2–5: FAIL → implement regex + phrase rules → PASS → commit.

### Task 4: 긴급 판별과 자유 서술 분류

**Files:** Create `app/core/classifier.py`; Test `tests/test_classifier.py`

**Interfaces:**
- Consumes: `AppData.emergency["triggers"]`, `LLMClient.complete_json` (Task 5; accept `None` client).
- Produces: `is_emergency_by_rule(text: str, triggers: list[str]) -> bool`; `classify(text: str, data: AppData, llm: LLMClient | None) -> Classification` dataclass `concern_ids: list[str]`, `is_emergency: bool`.

- [ ] Step 1: Tests: `"방금 돈 보냈어요"` → emergency True; `"택배 문자 링크 눌렀어요"` → True; `"개인정보 유출 뉴스가 무서워요"` with llm None → concern_ids contains `leaked`, emergency False; fake llm returning `{"concern_ids":["sms","bogus"],"is_emergency":false}` → `["sms"]`; fake llm saying not emergency but rule triggers → True.
- [ ] Step 2–5: FAIL → implement (rule first; keyword map fallback: 대출/명의/통장→identity, 송금/보내→transfer, 해킹/빠져→hacking, 전화→call, 문자/링크→sms, 유출→leaked; LLM result filtered to known ids; emergency = rule OR llm) → PASS → commit.

### Task 5: AI 게이트웨이

**Files:** Create `app/core/ai_gateway.py`, `app/config.py`; Test `tests/test_ai_gateway.py`

**Interfaces:**
- Produces: `Settings` (env: `LLM_PROVIDER`, `LLM_MODEL`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `DB_PATH`, `DATA_DIR`); `LLMClient(provider: str, model: str, api_key: str|None, transport: httpx.BaseTransport|None=None)`; `LLMClient.enabled -> bool`; `complete(system: str, user: str, image: tuple[bytes, str]|None=None) -> str|None`; `complete_json(...) -> dict|None`; `get_llm(settings) -> LLMClient`.

- [ ] Step 1: Tests with `httpx.MockTransport`: anthropic response `{"content":[{"type":"text","text":"안녕"}]}` → `"안녕"`; openai `{"choices":[{"message":{"content":"hi"}}]}` → `"hi"`; provider none → `enabled False`, returns None without HTTP; 500 status → None; `complete_json` on text ```` ```json {"a":1}``` ```` → `{"a":1}`, on `"not json"` → None.
- [ ] Step 2–5: FAIL → implement (Anthropic `POST https://api.anthropic.com/v1/messages`, headers `x-api-key`, `anthropic-version: 2023-06-01`; OpenAI `POST https://api.openai.com/v1/chat/completions`; timeout 20s; any exception → None) → PASS → commit.

### Task 6: 세션·진행 상태 저장소

**Files:** Create `app/db.py`; Test `tests/test_db.py`

**Interfaces:** Produces `Store(path: str)` with `create_session() -> str`, `session_exists(sid) -> bool`, `save_choice(sid, concern_ids: list[str], bank: str|None)`, `set_progress(sid, service_id, status)`, `get_progress(sid) -> dict[str,str]`, `bump_question(sid, question: str) -> int` (returns count after increment; key = sha1 of question with whitespace/punctuation removed, lowercased).

- [ ] Step 1: Tests on `":memory:"`-equivalent tmp file: create → exists; set_progress twice keeps last; bump same question with different spacing → 1,2.
- [ ] Step 2–5: FAIL → implement (statuses `recommended|started|done|skipped`, invalid → ValueError) → PASS → commit.

### Task 7: API 라우트 (추천·서비스·진행·요약·긴급)

**Files:** Create `app/main.py`, `app/schemas.py`, `app/deps.py`, `app/routers/{session,recommend,services,progress,emergency}.py`; Test `tests/test_api.py`

**Interfaces:** Produces `create_app(settings: Settings | None = None, llm: LLMClient | None = None) -> FastAPI`. Endpoints per spec: `POST /api/session`, `GET /api/concerns`, `POST /api/recommend {session_id, concern_ids, free_text?, bank?}` → `{mode, now, later, not_needed, emergency_steps?}`, `GET /api/services` (grouped by concern), `GET /api/services/{id}`, `GET /api/services/{id}/guide?bank=`, `PATCH /api/progress {session_id, service_id, status}`, `GET /api/summary?session_id=` → `{protected: [{id,name,blocks}], remaining: int, message}`, `GET /api/emergency`, `GET /health`.

- [ ] Step 1: Tests: full flow session→recommend(identity)→progress done→summary contains loan_block and message lacks "100%"; recommend with free_text `"돈 보냈어요"` → mode emergency; unknown concern id → 422; unknown service → 404; unknown session → 404; guide unknown bank → 404.
- [ ] Step 2–5: FAIL → implement → PASS → commit.

### Task 8: AI 질의응답과 스크린샷 라우트

**Files:** Create `app/core/qa.py`, `app/core/vision.py`, `app/routers/{chat,screenshot}.py`; Test `tests/test_ai_routes.py`

**Interfaces:**
- Produces: `answer(question: str, service: dict | None, llm: LLMClient) -> QAResult(text: str, sources: list[dict], found: bool)`; `NOT_FOUND_TEXT`, `WRAP_UP_TEXT`; `match_step(image: bytes, mime: str, guide: dict, llm: LLMClient) -> StepMatch(step_no: int|None, confidence: float, instruction: str)`.
- `POST /api/chat {session_id, message, service_id?}` → `{answer, sources, found, mode}`; emergency text → mode emergency with steps. `POST /api/screenshot` multipart `session_id, service_id, bank, file`.

- [ ] Step 1: Tests: llm none + question matching faq keyword "대출" for loan_block → found True, text from faq; unknown question → `NOT_FOUND_TEXT`; fake llm returning "NOT_FOUND" → `NOT_FOUND_TEXT`; same question 4th time → `WRAP_UP_TEXT`; fake vision llm `{"step":2,"confidence":0.9}` → instruction equals guide step 2 text; step 99 or confidence <0.6 → low-confidence fallback; 6MB file → 400; text/plain → 400; llm none → 200 with fallback listing first step.
- [ ] Step 2–5: FAIL → implement → PASS → commit.

### Task 9: README와 최종 검증

**Files:** Create `README.md`, `requirements.txt`, `.env.example`

- [ ] Step 1: Run `pytest -q` → all pass; run `uvicorn app.main:app` and `curl /health` → `{"status":"ok"}`.
- [ ] Step 2: Commit `docs: readme`.
