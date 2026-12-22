"""Add one synthetic student and lesson to an empty demo database."""
from datetime import date

from database import SessionLocal
from models import Child, Feedback, LessonRecord


def add_demo(db):
    if any(db.query(model.id).first() is not None
           for model in (Child, LessonRecord, Feedback)):
        return None
    student = Child(name="예시학생", age=8, personality="처음에는 조심스럽게 참여함",
                    preferred_feedback="구체적인 칭찬과 다음 연습 한 가지")
    db.add(student)
    db.flush()
    lesson = LessonRecord(child_id=student.id, lesson_date=date.today(),
                          activity="기본 뛰기", performance="연속 5회 성공",
                          attitude="실수 후 다시 도전", difficulty="착지 리듬 유지",
                          teacher_note="시연용 합성 기록")
    db.add(lesson)
    db.flush()
    return lesson.id


if __name__ == "__main__":
    with SessionLocal.begin() as db:
        lesson_id = add_demo(db)
    if lesson_id is None:
        print("기존 데이터가 있어 변경하지 않았습니다.")
    else:
        print(f"시연용 기록 생성 완료. lesson_record_id={lesson_id}")
