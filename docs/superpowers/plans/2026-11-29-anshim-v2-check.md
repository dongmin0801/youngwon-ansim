# 안심길잡이 v2 현황 점검 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** 현황 점검(질문형 + 선택적 조회 화면 해석)과 서비스 종류 구분을 기존 백엔드에 추가한다.
**Architecture:** 기존 구조 유지. 데이터에 kind/verify_status/check_questions 추가, 추천기는 종류별로 분리, 새 core 모듈 `checker.py`, `interpret.py`와 라우터 `check.py`.
**Tech Stack:** 기존과 동일.
**Spec:** `docs/superpowers/specs/2026-11-29-anshim-v2-check-design.md`

## Global Constraints
- 사기 여부를 단정하는 문장을 만들지 않는다.
- 조회 화면 해석 결과에 4자리 이상 숫자를 남기지 않는다. 모든 해석 문장은 sanitize 통과.
- 업로드 검증(5MB, PNG/JPG/WEBP 매직 바이트)은 스크린샷과 같은 함수를 쓴다.

## Review Focus
1. answers에 없는 질문 id나 bool이 아닌 값 → 422.
2. 점검 서비스가 아닌 id로 점검 → 404.
3. LLM 해석이 번호·이름을 그대로 돌려줌 → 응답에서 제거.
4. LLM 해석에 "사기입니다/안전합니다" 단정 → 제거 또는 대체.
5. 긴급 종류 서비스(account_stop_all)가 평소 추천에 섞임 → 나오지 않아야 함.

### Task 1: 데이터 확장
Files: `data/services.json`, `app/data_loader.py`, Test `tests/test_data_v2.py`
Produces: 서비스 필드 `kind`, `verify_status`; check/both는 `check_how: str`, `check_questions: [{id, text, if_yes}]`.
- [ ] 테스트: 모든 서비스 kind ∈ 4종, verify_status ∈ 2종; check/both는 질문 ≥1, 질문 id 서비스 내 유일; `account_lookup`, `msafer`, `eprivacy` 존재; account_stop_all kind == emergency; 잘못된 kind → ValueError.
- [ ] FAIL 확인 → 데이터·검증 구현 → PASS → 커밋.

### Task 2: 추천기 종류 분리
Files: `app/core/recommender.py`, `app/routers/recommend.py`; Test `tests/test_recommender_v2.py`
Produces: `Recommendation.checks: list[dict]` 항목 `{id, name, easy_name, check_how}`; `recommend()` 예방 점수는 prevent/both만.
- [ ] 테스트: identity → checks에 msafer, account_lookup; leaked → eprivacy 포함; 어떤 걱정에도 account_stop_all이 now/later/not_needed/checks에 없음; API 응답에 checks 키.
- [ ] FAIL → 구현 → PASS → 커밋.

### Task 3: 질문형 점검
Files: Create `app/core/checker.py`, `app/routers/check.py`; Modify `app/main.py`; Test `tests/test_check.py`
Produces: `evaluate(service: dict, answers: dict[str,bool], data: AppData) -> CheckResult(found: bool, actions: list[str], message: str, suggested: list[str])`; `POST /api/check/answer`.
- [ ] 테스트: 전부 False → found False, 메시지에 "이상한 항목은 없어요"; 하나 True → found True, actions에 그 질문의 if_yes, suggested에 loan_block/account_block 포함; 모르는 qid → 422; 값이 문자열 → 422; prevent 서비스 id → 404; 완료 시 progress "done".
- [ ] FAIL → 구현 → PASS → 커밋.

### Task 4: 조회 화면 해석
Files: Create `app/core/interpret.py`, `app/uploads.py`; Modify `app/routers/ai.py`, `app/routers/check.py`; Test `tests/test_interpret.py`
Produces: `interpret(image, mime, service, llm, whitelist) -> Interpretation(items: list[str], summary: str)`; `validate_upload(content: bytes, content_type: str) -> None` (HTTPException 400); `POST /api/check/interpret` multipart `session_id, service_id, file`.
- [ ] 테스트: fake LLM items에 "010-1234-5678 SKT" → 숫자 제거; summary "사기입니다" → 판정 문장 대체; LLM 없음 → items [] + questions 반환, ai_used False; 응답에 privacy_notice; 스레드풀 사용; WAV(RIFF....WAVE) → 400.
- [ ] FAIL → 구현 → PASS → 커밋.

### Task 5: README 갱신, 전체 검증
- [ ] pytest 전체 통과, 라이브 서버로 점검 흐름 curl 확인 → 커밋.
