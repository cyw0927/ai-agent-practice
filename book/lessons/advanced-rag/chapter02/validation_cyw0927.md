# Chapter 02 실습 검증 기록 — cyw0927

- 검증일: 2026-12-09 (Asia/Seoul)
- 코드: 5b7a243 (chapter01-rag-verification)
- 환경: Starter Kit .venv, Python 3.12.10, langchain-core 1.9.0, pydantic 2.14.4, langchain-openai 1.8.6
- pip check: No broken requirements found.

| STEP | 결과 | 판정 |
|---|---|---|
| 01 | 설치된 환경 및 pip check 확인 | PASS |
| 02 | system/human 메시지 표시 | PASS |
| 03 | 두 질문 치환, 변수 누락 KeyError | PASS |
| 04 | 합성 모델 결과 8개 | PASS |
| 05 | dict → ChatPromptValue → AIMessage → TextAccessor; isinstance(str)=True | PASS |
| 06 | 합성 모델 결과 10개 (batch에서 확인) | PASS |
| 07 | 직접 Python과 LCEL 합성 결과 일치 | PASS |
| 08 | answer, sources, abstained JSON 표시 | PASS |
| 09 | A 수용/정답 일치, B 거부, C 수용/정답 불일치 | PASS |
| 10 | 두 합성 모델이 동일 결과 반환 | PASS |
| 11 | batch 입력 순서 유지 | PASS |
| 12 | async 정상, stream 두 조각 | PASS |
| 13 | unittest 8 passed | PASS |
| 14 | Starter Kit pytest 368 passed, LIVE=0, DB_HOST=127.0.0.1; Preview UI/health/MOCK 두 경로 확인 | 부분 PASS |

## 클라우드 읽기 전용 검증

- 공용 Supabase: 개인 계정 ax2_cyw0927_user, 개인 스키마 ax2_cyw0927.
- extensions USAGE 허용, vector 거리 연산 결과 1.0, 개인 poc_chunks 6행 확인. DB 쓰기 없음.
- Preview: https://cyw09271-git-chapter01-rag-verification-kant-01.vercel.app/
- /api/health status=ok. 브라우저 MOCK 질문 법령/regulation, 예방/prevention 응답 확인, 모델·임베딩 호출 0.
- 이번 확인에서 Deployments의 Ready 상태와 배포 커밋은 별도 확인하지 않음.

## 개인 RAG → Chapter 02 Runnable 연결 (2026-12-09 추가)

새 파일 `lesson17_rag_bridge.py`, `test_lesson17_rag_bridge.py` (기존 `lesson17_lab.py`는 수정하지 않음).
검색 행(id, source, page, content)을 Document로 바꿔 `document_id`(id의 sha256 부분), `chunk_id`(id 전체), `page_start`=`page_end`=page로 전달한다. 이 키트의 청크는 페이지를 넘지 않으므로(id = sha256:page:offset) start와 end가 같다. 형식이 잘못된 행은 추측하지 않고 거부한다.

| 항목 | 모드 | 결과 | 판정 |
|---|---|---|---|
| 메타데이터 보존, 근거 없음 시 보류, 잘못된 행 거부, batch | 합성 행 + 합성 모델 | unittest 13개 통과(신규 5 + 기존 8) | PASS |
| 개인 스키마 실제 6행 → document_id/chunk_id/page 보존 | DB SELECT만, 임베딩·모델 호출 0 | 6행 모두 보존, 2개 문서(인쇄용 3행, 웹용 3행) | PASS |
| 실제 벡터 검색 결과 연결 | live (임베딩 1회, 유료) | 질문 "안전대 필요 수량" → 웹용 PDF 3행 반환(p.2 0.529, p.1 0.476, p.3 0.443), 메타데이터 모두 보존, 종료 코드 0. 임베딩이 있는 행만 검색 대상 | PASS (모델은 합성) |

한계: DB 행 검증은 벡터 순위를 확인하지 않는다. 모델은 계속 합성이며 실제 답변 품질을 뜻하지 않는다. 개인 스키마에서 임베딩이 있는 행은 6행 중 3행(웹용)이다.

## 남은 항목

- B0~B6 원본 보충 가이드: 로컬에서 찾지 못함. 문서 확인 전 상세 절차 NOT_RUN.
- live 검색은 임베딩 1회만 호출(채팅 모델 0). 사용자 요청으로 1회 실행함. 비용은 계측하지 않음(NOT_RUN).
- 유사도가 0.53 이하로 낮고, 상위 결과가 질문의 정답 페이지인지는 내용 대조 전이라 검색 품질은 판정하지 않음.
- 2강 LIVE, LangSmith 합성 자동 추적: NOT_RUN. 합성 Fixture 통과가 실제 모델 성능을 의미하지 않음.
- Preview의 실제 RAG 호출 및 LIVE 배포: NOT_RUN. 공유 Vercel 개인 DB 비밀번호 사용은 수업 지침 확인 필요.
- 개별 단계 소요 시간과 청구액: NOT_RUN. 실습 명령의 mode 표기는 설계상 외부 모델 호출 0임.
