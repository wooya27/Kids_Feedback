# 데모 증거 수집 체크리스트 (P2-1)

> 목표: 포트폴리오 3페이지에 넣을 **실제 동작 증거 2~3개**를 합성 데이터로 캡처한다.
> 모든 캡처에서 개인정보·실명·API 키를 화면에서 제거한다.

## 전제
```bash
docker compose up -d --build
docker compose exec api python -m rag.build_index   # 인덱스 빌드(102청크)
docker compose exec api python seed_eval.py --reset-test-db  # 기존 데이터 삭제! 전용 평가 DB에서만 실행
```

## 증거 1 — 같은 활동, 다른 성향의 개인화 비교  ✅(2026-11-15 실행 완료)
- [x] `docker compose exec api python -m evals.compare_rag_variants` 실행.
- [x] `evals/rag_variant_outputs.json`에서 합성A(위축)/B(산만)/C(완벽)의 **입력 프로필 → Top-3 근거 → JSON 출력** 생성.
- [x] 성향별 학부모 피드백이 실제로 다름 확인: A=자신감/용기, B=주의·충동, C=완벽주의(결과보다 시도). Top-3 근거 score 0.78~0.84.
- [ ] (남음) 포트폴리오용 화면 캡처 이미지로 저장 + 실명/키 제거.

## 증거 2 — n8n 동적 ID 처리 (서로 다른 2건)  ✅(2026-11-15 통과)
- [x] n8n에 수정본 재import(id=Z97Ac0zfuaLa9PLd 덮어쓰기) + 재활성화 + n8n 재시작으로 webhook 재등록.
      - 🐞 원인: 기존 활성 워크플로가 CLI-import된 옛날 버전(ID=1 고정)이라 동적매핑 미반영. 수정본 덮어쓰기로 해결.
      - 🐞 함정: `import:workflow --input=/tmp/..`는 MSYS 경로변환됨 → `MSYS_NO_PATHCONV=1` 필요. import는 자동 비활성화 → `update:workflow --active=true` + `restart`.
- [x] `curl -X POST localhost:5679/webhook/kids -d '{"lesson_record_id": 2}'` / `... 5` 2건 호출.
- [x] 각 응답 `lesson_record_id` 요청값과 **일치** 확인: 2↔2(child1, fb id=40), 5↔5(child2, fb id=41).
- [x] 잘못된 타입(`"abc"`) → HTTP 500으로 거절(피드백 미생성). (깔끔한 400 응답은 개선여지)
- [ ] (남음) 위 2건+거절을 포트폴리오용 화면 캡처로 저장.

## 증거 3 — 검증 실패 시 DB 미저장 (안전장치)  ✅(2026-11-15 통과)
- [x] 정상 생성 1건 → `feedbacks` 행 41→42 (**+1**) 확인.
- [x] `pytest tests/test_feedback_graph.py -v` → 6개 통과: bad_json/missing_field/blank_field 미저장, retry후 성공 저장, 없는ID 404.
      - ⚠️ api 컨테이너에 pytest 미설치 → `pip install pytest` 후 실행(Mock LLM이라 키 불필요).
- [x] 실패 테스트 후 라이브 DB 행 수 42 **그대로**(미저장 확인).
- [ ] (남음) "정상=저장 / 실패=미저장" 대비를 포트폴리오용 캡처로 저장.

## 증거 4 — Human Review 원본→수정→최종  ✅(2026-11-15 통과)
- [x] 생성된 피드백(id=42)에 `PATCH /feedbacks/42/review {review_status:"edited", edited_parent_feedback:"..."}` → 200.
- [x] `GET /feedbacks/42/final`로 **원본 초안 ≠ 최종본(강사 수정본)** 확인(review_status=edited).
- [x] `pending` 상태에서 `/final`이 **409**(전달 차단) 확인.
      - ⚠️ 함정: 한글 JSON을 curl `-d`에 직접 넣으면 Git Bash 인코딩 깨져 400. UTF-8 파일로 `--data-binary @file` 전송.
- [ ] (남음) 위 3단계를 포트폴리오용 캡처로 저장.

## 공통 주의
- [ ] 화면에서 API 키·DB 비밀번호·실명 제거.
- [ ] 모든 데이터가 합성임을 캡션에 명시.
- [ ] 측정 못한 수치는 '향후 검증 예정'으로 표기.
