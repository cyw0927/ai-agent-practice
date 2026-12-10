# My Safety RAG Portfolio

> **제출 필수**: 이 포트폴리오는 빠지면 안 되는 제출 항목이다(수강생 전달 사항, 강사 공지 원문은 미확인). 각 Chapter 작업 후 이 파일에 실제 실행한 결과만 PASS/FAIL/HOLD/NOT_RUN으로 기록한다.

## 한눈에 보기 (요약)

**무엇을 만드나**: 산업안전 PDF를 근거로 질문에 답하고 출처(문서·페이지)를 보여주는 교육용 AI 서비스(RAG). 근거가 부족하면 답변을 보류한다. Chapter 01은 완성품이 아니라, 이후 개선을 비교하기 위한 **재현 가능한 기준선**을 만드는 단계다.

```
질문 → 관련 문서 조각 검색 → 그 조각을 근거로 AI 답변 → 출처 표시 (근거 부족이면 보류)
```

**도구별 역할**

| 도구 | 역할 | 이 프로젝트에서 |
|---|---|---|
| 내 컴퓨터 | 코드 수정·시험 | `practice/advanced-rag/instructor-starter-kit` |
| GitHub | 코드 보관·변경 이력 | 개인 포크 `cyw0927/ai-agent-practice` (브랜치 → PR → `main`) |
| Vercel | 웹 화면·API 배포 | 프로젝트 `cyw0927_1` |
| Supabase | 데이터 저장(DB) | 개인 스키마 `ax2_cyw0927` (계정·스키마는 발급받은 것, 직접 만든 것은 `crud_test` 테이블) |

**지금까지 실제로 확인한 것**
- 로컬 MOCK API 계약, PDF 2개 해시·파서 비교(pypdf 한글 깨짐 / pypdfium2 정상), 적재 Dry-run PASS(3청크, 외부 호출 0), `pytest` 354 passed, `vite build` 성공.
- 화면에 "검색 후보 근거" 섹션을 직접 추가(기존 질문 흐름·안전 문구·JSON 출력 유지).
- 토큰 보호 CRUD API: Create는 로컬·Vercel Production 모두 DB 저장 확인, Read/Update/Delete는 로컬 API에서 새로 만든 행 1건으로만 확인(Vercel 화면 R/U/D는 NOT_RUN).
- 개인 포크 PR #1~#6 머지, Vercel 배포와 환경변수 등록(비밀값은 본인이 직접 입력).

**아직 못 한 것 (HOLD / NOT_RUN)**: 실제 AI 답변(LIVE)·LangSmith 추적·개발셋 기준선(강사 제공 키·설정 필요), 벡터 거리 SQL(개인 계정에 `extensions` 스키마 사용 권한 없음), Vercel 화면 R/U/D. 아래 본문의 PASS는 실제로 실행·확인한 항목만 적었다.

---

## Chapter 01 — Basic RAG baseline

> 실제로 실행·확인한 항목만 PASS로 적었고, 실행하지 않은 항목은 NOT_RUN / HOLD로 남겼습니다.
> 비밀값·토큰·원본 PDF·보호된 Trace URL은 포함하지 않습니다.

- **서비스 목적과 대상 사용자**: 현장 작업자와 안전관리자가 승인된 산업안전 문서에서 근거를 찾고 출처를 확인하도록 돕는 교육용 서비스. 근거가 부족하거나 충돌하면 답변을 보류하며 현장 판단·법적 적합성의 최종 결정을 대체하지 않는다.
- **전체 아키텍처와 오늘 구현한 빌딩블록**: React(Vite) UI → FastAPI `/api/query` → route → retrieve → specialist(LangGraph) → (LIVE일 때) Supabase pgvector Top-4 + ChatOpenAI. 오늘 직접 다룬 부분은 React UI의 근거 표시, MOCK 계약 검증, PDF 품질 Dry-run. 부가 실습으로 개인 Supabase 스키마에 CRUD API(Health·Create, Bearer 토큰 보호)를 연결했다.
- **직접 수정한 기능 및 파일**:
  - `src.jsx`: 제목 개인화(`나의 산업안전 AI`), 배경색, "검색 후보 근거" 섹션 추가(sources 없으면 안내 문구). 기존 `ask` 흐름, `live=false` 기본값, 안전 문구, 상태 줄, JSON 출력은 유지.
  - `api/crud.py`, `api/index.py`(Router 등록), `requirements.txt`(`psycopg[binary]`), `.env.example`, `pytest.ini`(루트의 수동 DB 확인 스크립트가 pytest에 수집되지 않도록 `tests/`만 지정).
- **데이터셋 버전 / 모델 / 임베딩 / Top-K**: 문서는 한국산업안전보건공단 안전대 ABC OPS 웹용·인쇄용 PDF(각 3페이지). 웹용 SHA256 `d0b34baa…bd83b`, 인쇄용 SHA256 `73d5b3b7…2820`. 임베딩/채팅 모델·Top-K(4)는 설정 기준값이며 **LIVE 미실행(HOLD)** — `OPENAI_API_KEY`, `CHAT_MODEL`, `SUPABASE_*`, `POC_TOKEN` 미설정.
- **실제 측정한 지표와 한계**:
  - PDF 추출 문자 수(페이지 1/2/3): pypdf 381/512/707, pypdfium2 394/505/710 (웹용·인쇄용 동일). pypdf는 한글 매핑 FAIL, pypdfium2는 PASS.
  - Dry-run(`--parser auto`): 상태 PASS, parser=pypdfium2(pypdf FAIL → fallback), 3 chunks, chunk 크기 1000 / 간격 800(overlap 200), `embedding_calls=0`, `db_writes=0`, 종료 코드 0.
  - **청크 텍스트 적재(개인 스키마, 임베딩 없음, 2026-12-08)**: Dry-run과 같은 규칙(pypdfium2, 1000/800)으로 만든 청크 6개(웹용 3 + 인쇄용 3, 페이지 1~3)를 개인 스키마 `ax2_cyw0927.poc_chunks`(id·source·page·content·sha256·parser)에 저장했고, 조회로 파일별 3건·페이지 1~3을 확인했다. OpenAI·LangSmith 등 외부 호출은 없었고, 삭제·초기화도 하지 않았다(`ON CONFLICT DO NOTHING`). 공식 `public.poc_chunks`(vector(1536))와는 다른 테이블이며 `embedding` 컬럼이 없어 **벡터 검색은 불가**하다 — 임베딩 생성은 OpenAI 키(HOLD), 벡터 컬럼은 `extensions` 스키마 사용 권한(HOLD)이 필요하다.
  - **9-A 보충 — 개인 DB용 RAG 코드 개선(2026-12-09)**: 공용 service_role 키·`public` 스키마 대신 본인 DB 계정과 `DB_SCHEMA`로 적재·검색하도록 `scripts/personal_db.py`를 추가하고(`RAG_DB_BACKEND=personal`), `scripts/ingest.py`(`default_db`)와 `api/index.py`(`retrieve`)에서 선택하게 했다. 기본값(비어 있음)은 기존 REST 경로 그대로다. 개인 백엔드는 legacy Top-K(`poc_match_chunks`)만 지원하고 hybrid·다른 RPC·다른 테이블은 막는다(fail closed). 계정·스키마 불일치 시 연결을 거부한다.
    - 권한: `extensions` 스키마 USAGE와 `vector` 타입 사용이 개인 계정에서 가능해졌음을 읽기 전용 조회로 확인했다(이전에는 불가였음).
    - 테이블: `python -m scripts.personal_db --init`으로 `ax2_cyw0927.poc_chunks`에 `embedding vector(1536)` 컬럼을 추가했다(추가만 수행, 기존 청크 6행 유지, 현재 임베딩 0건).
    - 합성 벡터 검증(실제 DB): 합성 행 2개(`SYN-1`, `SYN-2`)로 적재→Top-K 조회를 확인했다(순위 SYN-1 → SYN-2, 유사도 1.0 / 0.0, 임베딩 없는 실제 청크는 결과에서 제외). 합성 행 2개만 삭제해 정리했고 기존 6행은 그대로다. 외부 API 호출 없음.
    - 테스트: 신규 14개(연결 격리, 파라미터화된 개인 스키마 SQL, 벡터 검증, 추가 전용 init, 개인 백엔드 선택 및 hybrid fail closed 등) 포함 `pytest` 368 passed.
    - 남은 HOLD: 실제 임베딩 적재·LIVE 응답은 `OPENAI_API_KEY`·`CHAT_MODEL`(강사 제공)이 필요하다. 개인 스키마용 RPC 함수는 만들지 않았고 조회 SQL은 어댑터가 직접 실행한다.
  - 한계: 문자 수와 Dry-run PASS는 표·레이아웃 보존이나 답변 정확도를 보장하지 않는다. 실제 검색 품질(Hit@4)·답변 정확도·보류 적절성·지연·비용은 **NOT_RUN**.
- **테스트/빌드 결과**:
  - `python -m pytest -q`: 350 passed (루트의 `db_*_test.py` 3개는 입력을 요구해 수집에서 제외하도록 `pytest.ini` 추가).
  - MOCK 계약: `/api/health` ok, 법령→regulation·보류·sources=[], 예방→prevention·보류·sources=[], 빈 질문 422, live 무토큰 403.
  - Fixture 단위 테스트(`test_fixture_rag`): 7 tests OK (LIVE 결과와 별도 기록).
  - `vite build`: 성공(22 modules). 브라우저에서 MOCK 질문 시 "표시할 검색 후보가 없습니다." 문구와 기존 JSON 출력 확인.
  - CRUD(로컬): 토큰 없음/오류 403, 올바른 토큰 200(Health), 빈·초과 길이 입력 422, Create 201.
  - CRUD(로컬 화면, `http://127.0.0.1:5174`): 올바른 토큰으로 INSERT → `INSERT PASS - HTTP 201`, `operation=CREATE`, `id=7`, 개인 스키마 `ax2_cyw0927.crud_test`에 등록(2026-12-07T08:23Z). 틀린 토큰은 `INSERT FAIL - HTTP 403`. 연결 구간: 화면 → Vite 프록시 → FastAPI(Bearer 검사) → Supabase Pooler → 개인 스키마.
- **Vercel 배포 증거 (2026-12-07)**: 프로젝트 `cyw0927_1`(team `kant-01`), Git 연결 `cyw0927/ai-agent-practice`(개인 Fork), Root Directory `practice/advanced-rag/instructor-starter-kit`, Vite. 대상 브랜치 `day1-ui`, 커밋 `2fb6400`, 빌드 READY. 접근은 Vercel 인증 보호 상태이며 로그인한 브라우저에서 확인했다.
  - `/api/health` → `{"status":"ok","mode":"instructor-poc"}`
  - 화면 제목 `나의 산업안전 AI`, MOCK 질문 `예방` → HTTP 200, `mode=MOCK`, `route=prevention`, 보류 답변, `sources=[]`, `embedding_calls=0`, `llm_calls=0`, "검색 후보 근거" 섹션에 빈 목록 문구 표시.
  - Vercel 환경변수(Production 전용): 비밀이 아닌 7개(`CRUD_ENABLED`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_SCHEMA`, `DB_SSLMODE`)와 비밀 2개(`DB_PASSWORD`, `CRUD_API_TOKEN`, Sensitive)를 등록했다. 비밀 2개는 본인이 대시보드에서 직접 입력했고, 값은 이 문서나 저장소에 남기지 않았다.
  - 비밀값 등록 전 `/api/crud/health`(토큰 없음) → `CRUD token is not configured`(503). 등록 후 Redeploy(`main` `c0f7dd2`, Production Ready) → `Unauthorized CRUD request`(403)로 바뀌어 서버가 토큰을 읽는 것을 확인했다.
  - **Vercel 화면 INSERT**: Production URL에서 올바른 토큰으로 INSERT → `INSERT PASS - HTTP 201`, `operation=CREATE`, `id=8`, `created_at=2026-12-08T00:35:35Z`. 연결 구간: Vercel(서버리스 FastAPI, Bearer 검사) → Supabase Pooler → 개인 스키마 `ax2_cyw0927.crud_test`.
  - **DB 저장 확인**: 개인 계정(`ax2_cyw0927_user`)으로 읽기 전용 조회해 `id=8` 행이 같은 시각으로 저장된 것을 확인했다(이전 행 `id=7`은 로컬 화면 INSERT).
  - **Read/Update/Delete (로컬 API, 2026-12-08)**: `api/crud.py`에 GET(목록·단건)·PUT·DELETE를 추가하고 로컬 서버(개인 스키마 연결)에서 새로 만든 행 1건(`id=9`)으로만 검증했다. 토큰 없는 목록/삭제 403 → 올바른 토큰으로 Create 201 → Read 200 → Update 200(내용 변경 확인) → 목록 200 → Delete 200 → 삭제 후 Read 404, 없는 id Update 404, `id=0` 422. 증거 행 `id=7`, `id=8`은 건드리지 않았다(목록에서 함께 조회됨). 같은 라우트의 메모리 저장소 테스트 4개 포함 pytest 354 passed.
  - R/U/D의 Vercel Production 화면 확인은 NOT_RUN(배포 반영 후 직접 확인 필요).
  - 정정: 앞서 이 항목에 "PASS"를 먼저 적었으나 당시 DB에 Vercel 발 행이 없어 근거가 부족했다. 첫 시도는 토큰 불일치로 `HTTP 403 Unauthorized CRUD request`였고, 토큰 칸을 비우고 다시 입력한 뒤 위 결과가 나왔다.
  - 한계: 이 첫 배포는 새 프로젝트의 첫 배포라 target이 `production`으로 생성됐다(환경변수·LIVE 없음). 이후 `day1-ui` 푸시부터는 Preview로 처리된다. Vercel→Supabase 통합 검색은 증명하지 않는다.
- **Preview URL (공개 가능할 때)**: 별칭 `https://cyw09271-git-day1-ui-kant-01.vercel.app` (인증 보호됨, 비공개).
- **다음 Chapter에서 개선할 점**: 강사 제공 키로 실제 LIVE 적재·응답 확인과 LangSmith Trace 기록, 개발셋 기준선 측정, sources에 문서 ID·버전·원문 링크 추가, CH02에서 Model/Prompt/LCEL 경계 정리.

## 종료 증거 현황

| 항목 | 상태 |
|---|---|
| pytest / MOCK 계약 / PDF 해시·Dry-run / Fixture | PASS |
| 개인 React UI(근거 표시) / build | PASS |
| Supabase `poc_chunks` SQL(STEP 08) | NOT_RUN |
| 청크 텍스트 적재(개인 스키마, 임베딩 없음) | PASS (6청크, 파일별 3건·페이지 1~3 확인) |
| 9-A 보충: 개인 DB 백엔드·합성 벡터 검증·격리 테스트 | PASS (368 passed, 합성 벡터 순위 1.0/0.0, 기존 6행 유지) |
| 실제 적재(임베딩)·LIVE 응답·LangSmith Trace·개발셋 기준선 | HOLD (OpenAI 키·CHAT_MODEL·승인 필요) |
| 개인 브랜치 Push·PR | PASS (PR cyw0927/ai-agent-practice#1) |
| Vercel 배포(health·MOCK) | PASS (프로젝트 `cyw0927_1`, 커밋 `2fb6400`) |
| CRUD INSERT (로컬 화면) | PASS (HTTP 201, id=7) |
| CRUD INSERT (Vercel Production) | PASS (HTTP 201, id=8, 개인 스키마 DB에서 행 저장 확인) |
| CRUD Read/Update/Delete (로컬 API, 개인 스키마) | PASS (id=9 생성→조회→수정→삭제, 404·422 확인) |
| CRUD Read/Update/Delete (Vercel Production 화면) | NOT_RUN |


## 2026-12-09 실제 RAG 및 회귀 확인

- 개인 스키마의 기존 웹용 문서 조각 3개에만 `text-embedding-3-small` 임베딩을 추가했다. 개인 스키마 전체 6행 중 3행에 1536차원 벡터가 있으며, 기존 원문·출처를 보존했다.
- LIVE 질문 1건: HTTP 200, `prevention`, 검색 후보 3개(웹용 PDF 3·1·2쪽), 임베딩 1회·채팅 1회. 답변의 점검 항목을 웹용 PDF 3쪽과 대조했으며, 이는 한 질문의 확인 결과다.
- 채팅 모델 `gpt-6-luna`는 이전 실습에서 쓰던 모델로 시험했으며 강사 지정 모델 여부는 미확인이다. LangSmith는 합성 연결 확인만 완료했고 실제 문서 추적은 OFF, 개발셋 전체 기준선은 NOT_RUN이다.
- 로컬 MOCK 화면: 질문 HTTP 200, 근거 없음 안내 및 JSON 확인. React 빌드 성공, 가상 DB 환경 회귀 검사 368건 통과.
- 회귀 검사 중 테스트 2개가 개인 DB에 합성 행을 생성한 문제가 발생하여 해당 2행만 정리하고 기존 6행·임베딩 0개 상태를 복구했다. 모의 HTTP 테스트 두 곳에 개인 DB 선택 방지를 추가했으며 이후 실제 문서 임베딩 3개를 생성했다.
- 실제 LIVE 모델 및 임베딩 호출은 별도 비용이 발생할 수 있다. Vercel Preview의 최신 커밋 반영은 미확인이다.

## Chapter 02 — Model / Prompt / LCEL (2026-12-09)

상세 기록: `book/lessons/advanced-rag/chapter02/validation_cyw0927.md`

| 항목 | 상태 |
|---|---|
| 기존 `lesson17_lab.py` Fixture 실습(메시지·프롬프트·LCEL·구조화 출력·batch/async/stream) | PASS (합성 데이터, 실제 모델 호출 아님, unittest 8개) |
| 개인 RAG → Runnable 연결(`lesson17_rag_bridge.py`): `document_id`·`chunk_id`·`page_start`·`page_end` 보존 | PASS (합성 행 테스트 5개 + 개인 스키마 실제 6행 SELECT) |
| 실제 벡터 검색 연결(임베딩 1회, 채팅 0) | PASS (웹용 PDF 3행 반환, 메타데이터 보존. 모델은 합성, 검색 품질은 미판정) |
| 보충 가이드 B0~B6 | NOT_RUN (원문을 저장소·upstream 브랜치·Slack 공개 채널·Drive에서 찾지 못함. 강의 자료의 링크나 파일 필요) |
| 2강 LIVE 모델 호출, LangSmith 자동 추적 | NOT_RUN |
| Vercel 실제 RAG 연결 | NOT_RUN (공유 Vercel에 개인 DB 정보를 등록하지 말라는 수업 지침, 승인된 연결 방법 확인 필요) |

PR cyw0927/ai-agent-practice#10 머지(`ea9f4a5`).
