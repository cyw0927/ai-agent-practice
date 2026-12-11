# Chapter 03 로컬 실습 준비 기록 — 2026-12-11

- 작업 위치: 개인 저장소 C:\dev\advanced-rag-student
- 3강 기본 코드: book/lessons/advanced-rag/chapter03
- 실행 예제: completed-examples/advanced-rag/chapter03
- 실행 예제 원본: GilbertMoon/ai-agent-practice, cb1826fb88d53f054d8861d9113467cb5cbc1fdc. 해당 폴더만 추가했으며 전체 저장소를 병합하지 않음.
- 기존 Starter Kit .venv 재사용, pip check 정상.
- lesson18_lab unittest 15 passed.
- ch03_example unittest 31 passed (로컬에 복사한 파일로 재검증).
- lesson18 load, metadata, split, embed, store, search, retrieve, prompt, ask, evaluate, manifest: 명령 종료 코드 0. 세부 강의 STEP별 모든 기대값 확인을 의미하지 않음.
- 모든 검증은 합성 데이터 사용. 실제 OpenAI, LangSmith, Supabase 쓰기 없음.
- 실제 PDF 파서 및 청킹 B1/B2, 개인 DB B4, Vercel B5, Starter Kit 전체 회귀는 이번에 실행하지 않음.
- 개인 branch, 기존 미커밋 파일, 기존 DB 데이터 보존. Git 커밋 및 배포 안 함.

## 추가 실행 결과
- 합성 예제 CLI: corpus, documents, split-compare, config-compare, chunk-ids, index, version, retrieve, context, ask, scenarios 및 강의의 오류·보류 변형 20개 명령 종료 0 및 JSON 출력 확인. 세부 값 전체 수동 대조는 아님.
- B1 로컬 D18 PDF: pypdf 한글 비율 0.039/0.037/0.061, pypdfium2 0.845/0.888/0.910, 각 3쪽. 추출 품질의 사람 눈 원문 대조는 미실행.
- B2 pypdfium2: 800/100 및 1000/200 모두 3청크, 길이 394~710, 중복 ID 0.
- STEP 21 Starter Kit 회귀: 373 passed, LIVE 및 자동 추적 OFF, DB_HOST localhost.
- B3 FastAPI TestClient: health 200, 법령 regulation 및 예방 prevention MOCK 200, 빈 sources, 모델·임베딩 호출 0. 실제 서버 네트워크 호출은 아님.
- B4 개인 DB 읽기 전용: 계정·스키마 일치, extensions USAGE=True CREATE=False, 개인 poc_chunks 6건.
- B5 기존 Preview UI·health와 법령/예방 MOCK 확인: https://cyw09271-git-ch02-lcel-integration-kant-01.vercel.app/ . 이번에 배포 SHA·Ready 여부는 확인하지 않았음.
- B6 manifest 명령 실행 성공, 분류값의 강의 표 대조는 미실행.
- LIVE 실험, DB 쓰기, 외부 모델 호출, LangSmith 전송 없음.
