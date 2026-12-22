# Kids_Feedback — 아동 줄넘기 수업 피드백 자동화

> 강사가 수업 기록을 선택하면, **학생 프로필 + 최근 수업 기록 + RAG 지도 근거 + LLM**을 바탕으로 맞춤 피드백 초안을 생성합니다.
> **형식 검증을 통과한 초안만 저장**하고, 강사가 승인하거나 수정한 결과만 학부모용 최종본으로 조회할 수 있도록 구성한 교육 운영 AX 프로젝트입니다.

**개인 프로젝트** · 업무 문제 정의 → API/DB 설계 → RAG/LLM → LangGraph → Human Review → n8n → 강사용 UI → 평가 및 실행 검증

**기술:** Python · FastAPI · Pydantic · SQLAlchemy · PostgreSQL · Gemini · LangGraph · n8n · Streamlit · Docker Compose · pytest

**검증 기준:** 2026-12-11 main 소스 및 2026-11-12~15 실행 기록. 실제 아동 데이터가 아닌 합성 데이터를 사용했으며, 아래 수치는 최신 커밋 재실행 결과나 실제 운영 성과가 아닙니다.

## 핵심 성과

| 검증 항목 | 결과 | 근거 |
|---|---|---|
| RAG 지식베이스 확장 | 15개 지도 문서 / 102청크 | [문서 인덱스](docs/rag_documents_index.md), [빌드 보고서](docs/rag_index_build_report.md) |
| RAG 검색 평가 | 긍정 42문항 Hit@1·Hit@3 100%; 부정 6문항 중 5건 안전 처리(83.3%) | [검색 평가 및 실패 사례](docs/rag_evaluation.md) |
| 실제 API 생성 평가 | 유효 요청 30/30 성공, 필수 JSON 필드 30/30 유효 | [API 평가](docs/evaluation.md), [원시 지표](metrics.json) |
| 오류 처리 | 존재하지 않는 ID 5/5 요청에 404 | [API 평가](docs/evaluation.md) |
| 생성 응답시간 | 평균 14.55초 / p95 18.62초 (유효 요청 30회) | [API 평가](docs/evaluation.md) |
| 자동 테스트 | 기존 테스트 22개와 시연 데이터 보호 테스트 2개 구성; 11/15 그래프 테스트 6개 통과 기록 | [테스트 코드](tests/), [데모 검증](docs/demo_checklist.md) |
| n8n 동적 ID | 서로 다른 수업 ID 2건 처리 및 요청·응답 ID 일치 확인 | [데모 증거 2](docs/demo_checklist.md#증거-2--n8n-동적-id-처리-서로-다른-2건-2026-11-15-통과) |
| 저장·검수 안전장치 | 생성 검증 실패 미저장 테스트, 강사 수정본 조회 및 pending 최종본 409 확인 | [데모 검증](docs/demo_checklist.md) |

RAG 문서와 평가 질문을 동일인이 작성했으므로 검색 성능은 과대평가될 수 있습니다. 자동 평가의 Human Review 승인율은 규칙 기반 시뮬레이션이며 실제 강사의 승인율이 아닙니다. 작성 시간 절감률과 실제 교육 효과는 측정하지 않았습니다.

---

## 1. 문제 정의

소규모 체육·줄넘기 학원에서 강사는 학생별 성향, 수업 태도, 수행 수준과 성장 목표를 고려하여 수업 후 피드백을 반복 작성합니다.

- 학생마다 다른 피드백을 작성하는 반복 업무와 품질 편차
- 상황에 맞는 지도 근거를 매번 찾거나 기억해야 하는 부담
- 강사용 내부 메모와 학부모용 메시지의 표현 차이
- LLM 출력 오류나 부적절한 내용이 검수 없이 전달될 위험

이 프로젝트는 강사의 판단을 대체하지 않고, 자료 조회와 초안 작성을 자동화하여 검수에 집중할 수 있는 업무 흐름을 구현합니다.

## 2. AS-IS → TO-BE

| 구분 | AS-IS | 구현한 TO-BE |
|---|---|---|
| 데이터 | 학생 특성과 수업 기록 개별 확인 | PostgreSQL 프로필·수업 기록 조회 |
| 초안 작성 | 강사 수동 작성 | RAG 근거와 LLM으로 3종 피드백 생성 |
| 지도 근거 | 강사 기억에 의존 | Top-3 검색 및 출처·유사도 표시 |
| 오류 대응 | 수동 확인 | JSON/Pydantic 검증·제한 재시도·실패 시 미저장 |
| 최종 결정 | 수동 수정·전달 | 강사 승인·수정·거절 및 최종본 조회 제한 |
| 업무 자동화 | 수동 생성 요청 | n8n Webhook에서 수업 ID 전달 |
| 사용자 화면 | API 직접 호출 | Streamlit 강사용 UI |

## 3. 아키텍처 및 데이터 흐름

```mermaid
flowchart TD
    U[강사용 Streamlit UI] --> A[FastAPI /feedbacks/generate]
    W[n8n Webhook] --> V[수업 ID 검증 및 동적 매핑]
    V --> A
    A --> R[retrieve: 학생 및 최근 수업 조회 + RAG]
    D[(PostgreSQL)] --> R
    K[JSON 벡터 인덱스] --> R
    R --> G[generate: Prompt + Gemini + JSON/Pydantic]
    G --> Q[review: 자동 형식 검증]
    Q -->|실패 및 시도 여력| R
    Q -->|최종 실패| X[HTTP 502 / 저장 차단]
    Q -->|통과| S[초안 저장 / pending]
    S --> D
    D --> H[강사 검수 / PATCH]
    H -->|approved / edited| F[GET final: 최종본 조회]
    H -->|pending / rejected| B[GET final: HTTP 409]
```

- **입력:** `lesson_record_id`로 대상 수업 및 학생을 식별합니다. 동일 학생의 최근 수업 기록 최대 5건을 조회하고, 학생 성향과 선택 수업 활동으로 검색 질의를 구성합니다.
- **RAG:** 지도 문서 임베딩을 JSON 인덱스에 보관하고 코사인 유사도로 Top-3를 검색합니다.
- **LLM:** `gemini-2.5-flash` JSON 모드로 다음 목표, 강사용 피드백, 학부모용 피드백을 생성합니다.
- **LangGraph:** retrieve → generate → review 및 조건 분기를 실제 생성 API에 연결합니다. 최대 총 2회 생성 시도(초회 포함)로 제한합니다.
- **저장:** 검증 통과 시 PostgreSQL에 AI 초안을 저장하고, 실패 시 502를 반환하여 신규 행을 만들지 않습니다.
- **Human Review:** 자동 형식 검증과 별개로, 강사가 원본을 확인하고 수정·승인·거절합니다. 실제 메시지 자동 발송은 구현하지 않았습니다.

## 4. ERD 및 데이터 설계

```mermaid
erDiagram
    CHILDREN ||--o{ LESSON_RECORDS : has
    CHILDREN ||--o{ FEEDBACKS : receives
    LESSON_RECORDS ||--o{ FEEDBACKS : generates
    CHILDREN {
        int id PK
        string name
        int age
        string level
        text personality
        text preferred_feedback
        text caution_note
    }
    LESSON_RECORDS {
        int id PK
        int child_id FK
        date lesson_date
        text activity
        text performance
        text attitude
        text difficulty
        text teacher_note
    }
    FEEDBACKS {
        int id PK
        int child_id FK
        int lesson_record_id FK
        text next_goal
        text teacher_feedback
        text parent_feedback
        text edited_next_goal
        text edited_teacher_feedback
        text edited_parent_feedback
        string review_status
        text review_comment
        datetime reviewed_at
    }
```

학생 정보와 수업 이력을 분리하여 동일 학생의 여러 수업 기록을 재사용할 수 있게 했습니다. AI 원본과 강사 수정본을 별도 필드에 보관해 초안과 최종본을 비교할 수 있습니다.

## 5. 핵심 API

| 메서드 | 경로 | 역할 |
|---|---|---|
| GET | `/`, `/health` | 서버 상태 확인 |
| POST / GET | `/children/` | 학생 등록 / 목록 조회 |
| GET / PATCH | `/children/{child_id}` | 학생 상세 조회 / 수정 |
| POST / GET | `/lesson/` | 수업 기록 등록 / 전체 조회 |
| GET | `/lesson/{child_id}/lesson-records` | 학생별 수업 기록 조회 |
| POST | `/feedbacks/generate` | LangGraph 실행 및 검증 통과 초안 저장 |
| GET | `/feedbacks/{child_id}` | 학생별 피드백 목록 조회 |
| PATCH | `/feedbacks/{id}/review` | 강사 검수 결과와 수정본 저장 |
| GET | `/feedbacks/{id}/final` | 승인·수정 상태의 최종본 조회 |

### 검수 상태 전이

| 현재 상태 | 허용되는 다음 상태 | 최종본 조회 |
|---|---|---|
| pending | approved / edited / rejected | 차단(409) |
| edited | approved / edited / rejected | 수정본 |
| approved | 변경 불가 | AI 원본 |
| rejected | 변경 불가 | 차단(409) |

현재 코드에서 edited 후 approved로 변경하면 /final은 AI 원본을 반환합니다. 수정본을 승인 상태에서도 유지하는 정책은 추가 개선 대상입니다. 학생별 조회 조건은 적용했으나 사용자 인증·권한에 의한 접근 격리는 구현하지 않았습니다.

## 6. 실행 방법

### 6.1 로컬 Docker 구성

```text
git clone https://github.com/wooya27/Kids_Feedback.git
cd Kids_Feedback
```

`.env.example`을 복사하여 `.env`를 만들고 `GEMINI_API_KEY`, `POSTGRES_PASSWORD`를 입력합니다. Compose가 컨테이너 내부 DB 접속 주소를 구성합니다. 기본 비밀번호 대신 별도 안전한 값을 지정합니다.

```text
docker compose up -d --build
```

| 서비스 | 로컬 접속 |
|---|---|
| FastAPI Swagger | http://localhost:8001/docs |
| Health | http://localhost:8001/health |
| n8n | http://localhost:5679 |
| PostgreSQL | localhost:5432 |
| Streamlit (호스트 별도 실행) | http://localhost:8501 |

### 첫 시연 · 기존 데이터 보존

[상태 확인](http://localhost:8001/health)에서 `ok`를 확인한 뒤 빈 로컬 DB에만 예시 학생 1명과 수업 기록 1건을 추가합니다. 기존 학생·수업·피드백이 있으면 변경 없이 종료합니다.

```bash
docker compose exec api python seed_demo.py
```

출력된 `lesson_record_id`를 6.4의 예시 숫자 대신 사용하세요. 기존 DB라면 Swagger에서 학생과 수업 목록을 조회해 실제 ID를 고릅니다. **평가용 초기화는 시연에 필요하지 않습니다.**

### 6.2 RAG 인덱스

저장된 인덱스로 바로 시작할 수 있습니다. 로컬 지도 문서를 바꿨다면 저장소 루트의 Python 3.13 가상환경에서 다음 순서로 실행합니다. 임베딩 생성에는 Gemini 키가 필요합니다.

```bash
python -m pip install -r requirements.txt
python -m rag.build_index --report-only
python -m rag.build_index
docker compose up -d --build api
```

빌드가 성공했는지 먼저 확인합니다. API는 시작할 때 인덱스를 읽습니다. 소스 폴더가 연결된 볼륨이 아니므로 호스트의 문서와 새 `rag/vectors.json`을 이미지에 포함하려면 다시 빌드해야 합니다.

### 6.3 강사용 Streamlit UI

호스트 가상환경을 활성화하고 의존성 설치 및 .env 키 설정을 마친 뒤 실행합니다.

```text
pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

학생 선택 → 프로필 확인 → 수업 기록 선택 → Top-3 검색 미리보기 → AI 피드백 생성 → 강사 검수 → 최종 학부모용 문구 확인.

UI의 근거 미리보기는 별도 검색 호출이며, 실제 생성 요청의 검색 결과를 DB에 저장해 재현하는 감사 추적 기능은 아직 없습니다.

### 6.4 n8n Webhook 연동

`n8n_workflow_webhook.json`을 n8n에 import하고 활성화합니다. 같은 Docker 네트워크에서 API 주소는 `http://api:8000/feedbacks/generate`입니다. 실제 존재하는 수업 ID를 다음과 같이 요청합니다.

```text
POST http://localhost:5679/webhook/kids
Content-Type: application/json

{
    "lesson_record_id": 2
}
```

고정 ID의 수동 실행용 `n8n_workflow.json`과 동적 ID Webhook을 구분합니다. 현재 검증 및 시연의 기준은 동적 Webhook입니다.

### 6.5 테스트·평가

```text
pip install pytest
python -m pytest tests -q
```

테스트는 SQLite 메모리 DB와 LLM/임베딩 Mock을 사용하여 실제 키나 PostgreSQL 서버 없이 검증할 수 있도록 구성했습니다.

RAG/API 평가에는 실제 Gemini 키가 필요합니다. API 평가 시딩은 기존 데이터를 삭제하므로 반드시 전용 테스트 DB에서만 실행합니다.

```text
docker compose exec api python -m evals.evaluate_retrieval
docker compose exec api python -m evals.compare_rag_variants
```

> **데이터 삭제 주의** · 아래 명령은 연결된 DB의 학생·수업·피드백과 연관 데이터를 초기화합니다. 폐기 가능한 전용 평가 DB인지 먼저 확인하세요. 초기화 옵션 없이 실행하면 중단됩니다.

```bash
docker compose exec api python seed_eval.py --reset-test-db
docker compose exec api python evaluate.py
```

종료: `docker compose down` (데이터 볼륨은 유지).

## 7. RAG 설계

### 문서 구성과 인덱싱

- **15개 문서 / 102청크**: 성향별 지도법, 상황별 대응, 수준별 성장목표, 학부모 소통.
- 각 문서에 분류·출처·버전 메타데이터를 두고 `## 질문` 단위로 청킹합니다.
- `gemini-embedding-001` 3072차원 임베딩을 JSON 파일에 보관합니다.
- 인덱스 빌드 시 빈 청크·중복·메타데이터를 점검하고 전체 임베딩 완료 후 원자적 파일 교체를 수행합니다.

### 검색 및 생성 연결

```text
학생 성향 + 선택 수업 활동
→ 검색 질의 생성
→ Query Embedding
→ 코사인 유사도 계산
→ Top-3 (출처 / 제목 / 점수 / 본문)
→ 학생 프로필 + 최근 기록 + 지도 근거
→ Gemini JSON 피드백
```

기본 검색 시 한 문서에서 최대 2청크를 우선 선택하여 근거 다양성을 확보합니다. 후보가 부족하면 보류한 청크로 채웁니다. 최고 유사도가 0.70 미만이면 `low_relevance` 신호와 함께 근거를 지어내지 않도록 프롬프트에 지시합니다. 이는 생성 자체를 차단하는 규칙이나 의미적 사실 검증이 아닙니다.

**JSON 인덱스 선택 이유:** 현재 102청크 규모에서 벡터 전용 DB를 추가하지 않고 단순한 검색 경로를 유지했습니다. PostgreSQL은 학생·기록·피드백 저장에 사용하며 pgvector 검색은 현재 구현하지 않았습니다. 규모 증가 시 검색 지연과 유지 비용을 측정한 후 전환 여부를 판단합니다.

[문서 인덱스](docs/rag_documents_index.md) · [검색 구현](rag/rag_service.py) · [프롬프트 구현](prompt_service.py)

## 8. 테스트 및 평가

### 8.1 자동 테스트 구성

| 테스트 | 함수 수 | 검증 대상 |
|---|---:|---|
| `test_feedback_graph.py` | 6 | 정상 저장, 잘못된 JSON·필드 누락·빈값 미저장, 재시도 후 성공, 404 |
| `test_feedback_api.py` | 9 | 원본 보존, 수정본 및 최종본 조회, 상태 전이, 학생별 조회 |
| `test_rag.py` | 5 | 청킹, 고유 ID, Top-3, 다양성, 낮은 관련도 |
| `test_webhook.py` | 2 | 동적 ID 표현식과 검증 노드 연결 |
| `test_seed_demo.py` | 2 | 재실행 시 중복 방지·기존 학생 보존 |
| 합계 | 24 | 저장·검수·검색·자동화·시연 데이터 보호 |

11/15 그래프 테스트 6개 통과 기록이 있습니다. 2026-12-22 Python 3.12에서 SQLite와 모의 호출을 사용해 24개 테스트가 통과했습니다. 외부 API 및 PostgreSQL 연동 검증은 별도입니다.

### 8.2 RAG 검색 평가 (2026-11-12)

| 지표 | 측정 결과 |
|---|---:|
| 지도 문서 / 청크 | 15 / 102 |
| 전체 평가 질문 | 48 |
| 긍정 질문 | 42 |
| Hit@1 | 42/42 (100%) |
| Hit@3 | 42/42 (100%) |
| 부정 안전처리율 | 5/6 (83.3%) |

정답은 검색 결과의 출처 파일과 사람이 지정한 정답 파일의 일치 여부로 판단했습니다. Hit@k는 피드백 자체의 품질 지표가 아닙니다.

**실패 분석:** 근거 문서가 없는 줄넘기 줄 길이 질문의 유사도가 0.7119로 임계값 0.70을 넘어서 부정 질문 1건을 걸러내지 못했습니다. 임계값 조정은 긍정 문항의 손실을 함께 비교한 후 판단할 예정입니다. 문서와 질문의 동일 작성자 편향을 고려하여 제3자 질문으로 추가 검증이 필요합니다.

[평가 방법론 및 실패 사례](docs/rag_evaluation.md) · [질문별 결과](evals/retrieval_results.json)

### 8.3 API 평가 (2026-11-12)

합성 학생 8명과 수업 기록 21건을 사용하여 유효 요청 30회(기록 21건과 9건 반복), 없는 ID 요청 5회를 실행했습니다.

| 지표 | 결과 |
|---|---:|
| 유효 요청 E2E 성공 | 30/30 (100%) |
| 필수 JSON 필드 유효 | 30/30 (100%) |
| 없는 ID 오류 처리 | 5/5 (404) |
| 평균 응답시간 | 14.55초 |
| p95 응답시간 | 18.62초 |
| 평균 검색 유사도 | 0.8246 |

API E2E 성공은 HTTP 200과 필수 필드 충족을 의미하며 실제 교육적 적합성이나 학부모 만족도를 뜻하지 않습니다. 유사도 임계값 통과율 역시 검색 정답률과 다릅니다. 실제 강사 승인율은 측정하지 않았습니다.

[실측 결과 및 해석](docs/evaluation.md) · [원시 데이터](metrics.json)

### 8.4 개인화 비교

같은 활동(양발 모아 뛰기)에서 성향만 다른 합성 학생 3명을 대상으로 RAG 미사용 / Top-1 / Top-3의 출력을 생성했습니다. 위축형은 자신감·용기, 산만형은 주의·집중, 완벽주의형은 결과보다 시도 중심의 피드백 차이를 확인한 기록이 있습니다.

품질 비교 문서의 1~5점 채점표는 아직 비어 있으므로 RAG 적용에 따른 정량적 품질 향상은 주장하지 않습니다.

[비교 출력](evals/rag_variant_outputs.json) · [품질 평가 기준](docs/rag_quality_comparison.md)

## 9. 구현 과정의 문제 해결

| 발견한 문제 | 해결 방법 | 확인 근거 |
|---|---|---|
| 고정 수업 ID로 잘못된 학생 데이터 처리 가능 | Webhook body 검증 → 동적 ID 매핑, 구 워크플로 재import·활성화 | ID 2·5 각각 응답 일치 |
| 잘못된 LLM JSON이 저장될 위험 | Pydantic 필수 필드·빈값 검증, 총 2회 시도, 실패 시 502 | 그래프 테스트 6개 통과 기록 |
| 지도 근거 부족 시 부정확한 조언 생성 위험 | Top-3 및 low_relevance 프롬프트 분기 | 부정 5/6 안전 처리, 실패 사례 기록 |
| AI 원본을 수정하면 비교 불가 | edited_* 필드와 원본 분리, 상태별 최종본 제한 | 수정본 반환·pending 409 확인 |
| 수업 이력과 UI의 반복 조회 | 학생별 API 조회와 Streamlit UI 연결 | UI 소스 구현 확인 |

### 9.1 데모 검증 결과 (2026-11-15)

| 증거 | 확인한 결과 |
|---|---|
| 개인화 | 합성 학생 3명의 입력·검색 근거·JSON 출력 비교 생성 |
| 동적 ID | 두 요청의 ID 2·5가 응답 ID와 각각 일치; 잘못된 문자열 ID 거절(500) |
| 저장 차단 | 정상 생성 시 실제 DB 행 41→42; 별도 SQLite/Mock 실패 테스트 통과 및 라이브 DB 행 42 유지 |
| Human Review | PATCH로 수정 저장, /final에서 수정본 반환, pending 상태 409 |

실행 기록은 [데모 체크리스트](docs/demo_checklist.md)에 보존되어 있습니다. 포트폴리오용 화면 캡처는 별도 수집 대상으로 남아 있습니다. 실패 케이스 테스트는 별도 SQLite DB를 사용하므로 라이브 PostgreSQL 실패 요청의 직접 통합 검증과 구분합니다.

## 10. 보안·개인정보 및 현재 한계

- 지도 문서는 전문가 검증 전 자체 작성 가이드이며 공식 지도 규정이 아닙니다.
- 프롬프트에서 내부 특징 노출, 타 학생 비교, 진단 표현을 제한하지만 의미적 내용 검사나 전문가 평가를 대체하지 않습니다.
- 실제 아동 데이터 대신 합성 데이터만 사용해야 합니다. 현재 프롬프트에 학생 이름과 내부 메모가 들어가고 조회 로그에 이름이 기록되므로, 운영 전 개인정보 최소화·마스킹 및 외부 LLM 전송 정책이 필요합니다.
- `.env`로 키를 분리합니다. 인증·역할 권한·사용자별 접근 제어는 미구현입니다. 공개 서비스에 실제 개인정보를 입력하면 안 됩니다.
- JSON 검증, 재시도 및 저장 차단은 구현했으나 RAG 조회 단계의 외부 API 오류 처리·자동 복구는 추가 검토가 필요합니다.
- `render.yaml`은 배포 설정입니다. 현재 검증된 공개 배포 URL은 확인되지 않았습니다. 로컬 Docker 기반으로 시연합니다.
- 실제 메시지 발송 연동, 전체 감사 추적, 처리시간 절감률·실제 강사 승인율 측정은 구현 또는 검증되지 않았습니다.
- n8n 잘못된 입력의 400 응답 개선, 동일 요청 중복 생성 방지, 강사 수정 후 승인 시 최종본 정책, 지연 최적화, 제3자 평가셋 보강이 다음 단계입니다.

## 11. 프로젝트 구조 및 검증 자료

```text
Kids_Feedback/
├── api/main.py                  # FastAPI 시작 및 DB 준비
├── routers/                     # 학생·수업·피드백 API
├── models.py                    # PostgreSQL 테이블 모델
├── schemas.py                   # Pydantic 입력·출력 검증
├── database.py                  # DB 연결·세션
├── graph/feedback_graph.py      # LangGraph 상태·노드·분기
├── prompt_service.py            # 학생 정보 + RAG 근거 조합
├── llm_service.py               # Gemini JSON 생성
├── rag/
│   ├── build_index.py           # 청킹·임베딩·인덱스 빌드
│   ├── rag_service.py           # 실제 Top-3 검색
│   └── vectors.json             # 벡터 인덱스
├── rag_docs/                    # 자체 작성 지도 문서
├── streamlit_app.py             # 강사용 UI
├── n8n_workflow_webhook.json     # 동적 ID 자동화
├── tests/                       # 자동 테스트
├── evals/                       # 검색 및 개인화 평가
├── seed_demo.py                 # 빈 DB 전용 합성 예시 생성
├── evaluate.py                  # API 평가
├── metrics.json                 # 평가 결과
├── docs/                        # 실행 증거 및 평가 문서
├── docker-compose.yml           # API·DB·n8n 로컬 구성
└── render.yaml                  # 배포 설정(미검증)
```

### 주요 검증 자료

| 자료 | 내용 |
|---|---|
| [RAG 문서 인덱스](docs/rag_documents_index.md) | 지도 가이드 분류 및 출처 |
| [RAG 검색 평가](docs/rag_evaluation.md) | 검색 지표와 부정 실패 사례 |
| [API 평가](docs/evaluation.md) | 35회 실행 지표 및 해석 |
| [개인화 비교](docs/rag_quality_comparison.md) | RAG 변형별 비교 방법 |
| [데모 검증](docs/demo_checklist.md) | 11/15 실제 실행 기록 |
| [자동 테스트](tests/) | 검증 실패·Human Review·검색·Webhook |

**핵심:** 단순 LLM 문장 생성이 아니라 업무 데이터 조회, 근거 검색, 출력 검증, 실패 시 저장 차단, 강사 최종 판단, 외부 자동화와 UI까지 연결한 피드백 생성·검수 워크플로입니다.
