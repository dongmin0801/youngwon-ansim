# frontend

모바일 모양 웹(폭 390px 기준, 900px 이상은 2단 레이아웃). 모든 데이터는 백엔드 API에서 받아요.

## 실행 (노트북 시연 기준)

```bash
# 터미널 1: 백엔드 (키 없이 시연)
cd backend && DEMO_MODE=1 uvicorn app.main:app --reload

# 터미널 2: 프론트
cd frontend && python3 -m http.server 5173
```

브라우저에서 http://localhost:5173 을 엽니다. 백엔드 주소가 다르면 `?api=http://주소:8000`을 붙이세요.

## 파일

| 파일 | 역할 |
|---|---|
| `index.html` | 진입 화면 (`안심길잡이 프론트 프로토타입.html`과 같은 내용) |
| `api.js` | 백엔드 API 호출 모음과 `esc()` (화면에 넣는 모든 서버 글자는 `esc()`를 거쳐요) |
| `ansimgiljab.js` | 화면과 동작 |
| `ansimgiljab.css` | 스타일 |
| `tests/api.test.js` | API 모듈 테스트: `node --test frontend/tests/*.test.js` |

## 화면별로 지키는 것

- 걱정 선택이나 직접 적은 내용이 긴급 상황이면(`mode: emergency`) 추천 대신 긴급 대응 화면(112, 1332)으로 보냅니다.
- 현황 점검은 예/아니오로 답하고, 판단은 사용자가 합니다. 앱은 할 일만 정리해요.
- 데모 모드 결과에는 "시연용" 표시가 붙어요.
- 사진은 PNG, JPG, WEBP만 고를 수 있어요(아이폰 HEIC는 서버가 받지 않음).
- KB 신청 화면 확인 시연: 노트북에 `kb_step1.png` ~ `kb_step7.png`로 캡처를 저장해 두고 업로드합니다.
- 긴급용 서비스(계좌 일괄 지급정지)는 평소 목록에 보이지 않고, 긴급 대응 화면에서만 안내해요.
