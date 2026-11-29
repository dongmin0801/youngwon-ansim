# 영원톤 · 안심길잡이

금융사기가 걱정될 때, 흩어진 보호 제도 중 **내 명의 현황을 먼저 점검**하고 **필요한 예방 설정만 골라 신청까지 안내**하는 서비스입니다.

| 폴더 | 내용 | 담당 |
|---|---|---|
| `backend/` | FastAPI API 서버 (완성, 테스트 148개) | 백엔드 |
| `frontend/` | 모바일 모양 웹 (노트북 브라우저에서 시연) | 프론트 |

## 프론트 담당자용 빠른 시작

```bash
cd backend
pip install -r requirements.txt
DEMO_MODE=1 uvicorn app.main:app --reload     # LLM 키 없이 시연용으로 실행
```

- API 문서(눌러 보며 테스트): http://localhost:8000/docs
- 화면별로 어떤 API를 쓰는지는 `backend/README.md`의 "v2 화면 흐름과 API" 표를 보세요.
- CORS가 열려 있어서 프론트 개발 서버(예: localhost:5173)에서 바로 호출할 수 있어요.

## 화면 → API 요약

| 화면 | API |
|---|---|
| ① 온보딩 | `POST /api/session` → `POST /api/recommend` (`mode`가 `emergency`면 긴급 화면) |
| ② 현황 점검 | 추천 응답의 `checks` → `GET /api/check/{id}` → `POST /api/check/answer` |
| ③ 조회 화면 해석 (선택) | `POST /api/check/interpret` |
| ④ 예방 추천 | 추천 응답의 `now` / `later` / `not_needed` |
| ⑤ 신청 동행 | `GET /api/services/loan_block`, `GET /api/services/loan_block/guide?bank=KB국민은행`, `POST /api/screenshot`, `POST /api/chat` |
| ⑥ 완료·요약 | `PATCH /api/progress` (`done`) → `GET /api/summary` |

## 시연 규칙
- 데모 모드 응답에는 `demo: true`가 붙어요. 화면에 작은 "시연용" 표시를 붙여 주세요.
- 첫 화면에 "이 앱은 송금·인증번호·계좌번호를 요구하지 않아요" 문구를 고정으로 보여 주세요.
- KB 신청 화면 캡처는 `kb_step1.png` ~ `kb_step7.png`로 노트북에 저장해 두고, 시연 중 업로드할 때 고릅니다. 캡처 파일은 저장소에 올리지 마세요.

## 배포 (Render, 무료)

백엔드 하나가 API와 화면(`frontend/`)을 함께 내보내서, 주소 하나로 다른 사람 컴퓨터에서도 열려요. 설정은 `render.yaml`에 있어요.

1. https://render.com 에 GitHub 계정으로 가입
2. 대시보드 **New → Blueprint** → 이 레포 선택 → **Apply**
3. 몇 분 뒤 나오는 `https://youngwon-ansim.onrender.com` 같은 주소를 공유

- 데모 모드(`DEMO_MODE=1`)로 동작해서 LLM 키가 필요 없어요.
- 무료 서버는 15분쯤 안 쓰면 잠들어서, 다음 첫 접속은 30초~1분 걸려요. 시연 직전에 한 번 열어 두세요.
- 저장 데이터(세션·진행 상태)는 서버가 다시 시작되면 지워져요.
- `main`에 push하면 자동으로 다시 배포돼요.
- 로컬에서도 백엔드만 켜고 http://localhost:8000 을 열면 같은 방식으로 볼 수 있어요.

## 문서
- 기획·설계 기록: `backend/docs/superpowers/`
