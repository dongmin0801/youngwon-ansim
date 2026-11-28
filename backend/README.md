# 안심길잡이 백엔드 (FastAPI)

걱정 유형을 고르면 **내 명의 현황 점검**을 먼저 안내하고, 필요한 예방 설정을 추천해 신청 단계와 AI 질문 응답까지 제공하는 API 서버입니다. (기획안 v2 기준)

## 빠른 시작

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API 문서: http://localhost:8000/docs (여기서 바로 눌러 보며 테스트할 수 있어요)
- 테스트: `pytest`

**API 키 없이도 전부 동작합니다.** 이때는 대체 모드로 돌아가요.
- 질문 응답: FAQ 키워드 매칭
- 자유 서술: 키워드 분류
- 스크린샷: 1단계와 전체 단계 목록 반환

## 키 없이 시연하기 (데모 모드)

```bash
DEMO_MODE=1 uvicorn app.main:app --reload
```

LLM 키 없이도 아래 두 기능이 시연용 결과를 돌려줍니다. 응답에 `"demo": true`가 붙어요.

| 기능 | 데모 모드 동작 |
|---|---|
| 조회 화면 해석 `/api/check/interpret` | `data/demo.json`에 적어 둔 항목을 돌려줌 (실제 해석과 같은 형식 검사를 거침) |
| 스크린샷 단계 확인 `/api/screenshot` | 파일 이름의 `step3` 같은 표시로 단계를 고름. 예: `kb_step3.png` → 3단계 안내 |

나머지(추천, 질문형 점검, FAQ 질문 응답, 긴급 판별)는 원래 키 없이 동작합니다.

> 발표 때는 "시연을 위해 미리 준비한 결과"라고 밝혀 주세요. 실제 AI 결과처럼 보여 주면 신뢰를 잃을 수 있어요. 프론트에서 `demo: true`일 때 작은 "시연용" 표시를 붙이는 걸 추천합니다.

시연 준비: KB 신청 화면 캡처 7장을 `kb_step1.png` ~ `kb_step7.png`로 저장해 두면 됩니다. 캡처 속 개인정보는 가리고, 저장소에는 올리지 마세요.

## LLM 켜기

`.env.example`을 참고해 환경변수를 설정하세요.

```bash
export LLM_PROVIDER=anthropic          # 또는 openai
export ANTHROPIC_API_KEY=...           # openai면 OPENAI_API_KEY
export LLM_MODEL=claude-sonnet-5-5     # 선택. 쓰는 모델 이름으로 바꾸세요
```

> 실제 LLM 호출은 개발 환경에서 테스트하지 못했습니다(가짜 응답으로만 테스트함). 처음 켤 때 `/api/chat`으로 한 번 확인하세요. 호출이 실패하면 오류 대신 대체 모드로 조용히 넘어가요.

## API 요약

| 메서드 | 경로 | 설명 |
|---|---|---|
| POST | `/api/session` | 익명 세션 발급 → `session_id` |
| GET | `/api/concerns` | 걱정 선택지 |
| POST | `/api/recommend` | `{session_id, concern_ids, free_text?, bank?}` → `mode`(normal/emergency), `checks`(현황 점검), `now`, `later`, `not_needed` |
| GET | `/api/check/{id}` | 점검 방법과 예/아니오 질문 |
| POST | `/api/check/answer` | `{session_id, service_id, answers: {질문id: true/false}}` → `found`, `actions`, `suggested`(추천 예방 설정) |
| POST | `/api/check/interpret` | multipart: `session_id, service_id, file` → 조회 화면 속 기관·개수 요약 + 질문 (선택 기능) |
| GET | `/api/services` | 걱정 유형별 전체 서비스 |
| GET | `/api/services/{id}` | 상세 (쉬운 설명, 불편한 점, 출처, 확인일, 가이드 있는 은행) |
| GET | `/api/services/{id}/guide/banks` | 신청 가이드가 있는 은행 목록 |
| GET | `/api/services/{id}/guide?bank=` | 은행별 신청 단계 |
| POST | `/api/chat` | `{session_id, message, service_id?}` → `answer`, `sources`, `found`, `mode` |
| POST | `/api/screenshot` | multipart: `session_id, service_id, bank, file`(PNG/JPG/WEBP, 5MB 이하) |
| PATCH | `/api/progress` | `{session_id, service_id, status}` status: recommended/started/done/skipped |
| GET | `/api/summary?session_id=` | 안심 요약 카드 (`protected` 켠 예방 설정, `checked` 마친 점검) |
| GET | `/api/emergency` | 긴급 대응 순서 |

`mode`가 `emergency`이면 프론트는 추천 화면 대신 `emergency_steps`를 보여 주세요.

## v2 화면 흐름과 API

| 화면 | API |
|---|---|
| ① 온보딩 (걱정 선택 + 자유 서술) | `POST /api/recommend` → `mode`가 emergency면 긴급 화면 |
| ② 현황 점검 | 응답의 `checks` 목록 → `GET /api/check/{id}`로 조회 방법과 질문 |
| ③ 결과 해석 (선택) | 조회 화면 올리기 → `POST /api/check/interpret` |
| ③ 예/아니오 답하기 | `POST /api/check/answer` → 모르는 항목이 있으면 `actions` |
| ④ 예방 추천 | 같은 `recommend` 응답의 `now` / `later` / `not_needed` |
| ⑤ 신청 동행 | `GET /api/services/{id}`, `/guide`, `/api/screenshot`, `/api/chat` |
| ⑥ 완료·요약 | `PATCH /api/progress` (done) → `GET /api/summary` |

**조회 화면 해석의 원칙 (코드로 지킴)**
- 업로드 없이도 점검 가능 (질문형이 기본, 화면 해석은 선택)
- 해석 결과엔 기관 이름·종류·개수만. 4자리 이상 숫자는 지움
- 사기/안전/정상 같은 판정 문장은 중립 문구로 교체. 판단은 사용자가 질문에 답하며 함
- 화면은 메모리에서만 처리하고 저장하지 않음 (`privacy_notice`로 안내)

## 데모 순서 (curl)

```bash
SID=$(curl -s -X POST localhost:8000/api/session | python -c "import sys,json;print(json.load(sys.stdin)['session_id'])")
curl -s -X POST localhost:8000/api/recommend -H 'Content-Type: application/json' \
  -d "{\"session_id\":\"$SID\",\"concern_ids\":[\"identity\"]}"
curl -s -X POST localhost:8000/api/chat -H 'Content-Type: application/json' \
  -d "{\"session_id\":\"$SID\",\"message\":\"이거 켜면 대출 못 받나요?\",\"service_id\":\"loan_block\"}"
curl -s -X PATCH localhost:8000/api/progress -H 'Content-Type: application/json' \
  -d "{\"session_id\":\"$SID\",\"service_id\":\"loan_block\",\"status\":\"done\"}"
curl -s "localhost:8000/api/summary?session_id=$SID"
```

## 데이터 수정하기 (`data/`)

| 파일 | 내용 |
|---|---|
| `services.json` | 서비스 12개. `kind`: prevent(예방)/check(점검)/both/emergency(긴급용, 평소 추천 안 함). `verify_status`: 확인됨/확인 필요. 점검 서비스는 `check_how`, `check_questions`(id, text, if_yes) |
| `concerns` 필드 | 걱정별 관련도(0~3). `effect`·`difficulty`는 추천 점수에 쓰임 |
| `faq` 안의 `keywords` | 대체 모드에서 질문을 찾는 단어. 2개 이상 맞거나 전부 맞으면 그 답을 보여줌 |
| `guides/*.json` | 은행별 신청 단계. `key_texts`는 그 화면에만 보이는 글자 |
| `emergency.json` | 긴급 판별 단어(띄어쓰기 없이)와 대응 순서 |
| `basic_set.json` | "잘 모르겠어요" 선택 시 기본 추천 |
| `whitelist.json` | 답변에 남길 수 있는 공식 도메인 |
| `demo.json` | 데모 모드의 조회 화면 해석 결과 (가상 데이터) |

서버를 켤 때 데이터 형식을 검사하므로, 필드가 빠지면 바로 오류가 납니다.

## 발표 전 꼭 할 일

- [ ] `services.json` 내용을 공식 출처로 다시 확인 (`verify_status: 확인 필요` 항목 먼저)
- [ ] `guides/KB국민은행__loan_block.json`의 메뉴 경로와 `key_texts`를 실제 KB스타뱅킹 화면으로 확인 (캡처 속 개인정보는 가리기)
- [ ] LLM 키를 넣고 질문·스크린샷 기능을 한 번씩 실제로 확인

## 구조

```
app/
  main.py            앱 생성, 라우터 등록
  config.py          환경변수
  data_loader.py     JSON 로드 + 검증
  db.py              SQLite (세션, 진행 상태, 반복 질문 수)
  uploads.py         사진 업로드 검증 (크기, 실제 형식)
  core/
    recommender.py   규칙 기반 추천 (LLM 안 씀)
    classifier.py    긴급 판별 + 자유 서술 분류
    qa.py            근거 기반 질의응답
    vision.py        신청 화면 스크린샷 단계 판별
    checker.py       질문형 현황 점검
    interpret.py     조회 화면 해석 (번호 제거, 판정 금지)
    safety.py        모든 생성 문장의 안전 필터
    ai_gateway.py    LLM 호출 단일 창구
  routers/           API 경로
data/                검수된 데이터
tests/               pytest
```

## 안전 원칙 (코드로 지키는 것)

- 채팅 원문과 스크린샷은 저장하지 않음 (DB엔 세션·진행 상태·질문 해시만)
- LLM은 추천을 하지 않음. 분류, 설명, 단계 번호 선택만 함
- 자료에 없는 질문엔 "확인되지 않은 내용이에요"
- 인증번호·송금 요구 문장 차단, 주민·카드·계좌번호 가림, 공식 도메인 외 링크 제거, "100% 안전" 표현 대체
- 긴급 판별은 규칙이 먼저. LLM이 놓쳐도 "돈 보냈어요"는 반드시 긴급으로 처리
