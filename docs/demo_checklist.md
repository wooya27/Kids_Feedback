# 데모 증거 수집 체크리스트 (P2-1)

> 목표: 포트폴리오 3페이지에 넣을 **실제 동작 증거 2~3개**를 합성 데이터로 캡처한다.
> 모든 캡처에서 개인정보·실명·API 키를 화면에서 제거한다.

## 전제
```bash
docker compose up -d --build
docker compose exec api python -m rag.build_index   # 인덱스 빌드(102청크)
docker compose exec api python seed_eval.py          # 합성 데이터(테스트DB)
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

## 증거 3 — 검증 실패 시 DB 미저장 (안전장치)
- [ ] 정상 생성 1건 → `feedbacks` 행 +1 확인.
- [ ] (가능하면) LLM이 깨진 JSON을 뱉는 상황을 유도하거나 단위테스트 결과로 대체:
      `python -m pytest tests/test_feedback_graph.py -v` → 실패 입력 시 **502 + 행 0건** 캡처.
- [ ] 실패 전후 `SELECT count(*) FROM feedbacks;` 비교.

## 증거 4 — Human Review 원본→수정→최종
- [ ] 생성된 피드백에 `PATCH /feedbacks/{id}/review {review_status:"edited", edited_parent_feedback:"..."}`.
- [ ] `GET /feedbacks/{id}/final`로 **원본 초안 / 수정본 / 최종본**이 서로 다른 값으로 조회됨 캡처.
- [ ] `pending` 상태에서 `/final`이 **409**(전달 차단)인 화면.

## 공통 주의
- [ ] 화면에서 API 키·DB 비밀번호·실명 제거.
- [ ] 모든 데이터가 합성임을 캡션에 명시.
- [ ] 측정 못한 수치는 '향후 검증 예정'으로 표기.
