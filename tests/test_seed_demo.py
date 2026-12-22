from models import Child, LessonRecord
from seed_demo import add_demo


def test_demo_can_be_repeated(db_session):
    lesson_id = add_demo(db_session)
    assert lesson_id is not None
    assert add_demo(db_session) is None
    assert db_session.query(Child).count() == 1
    assert db_session.query(LessonRecord).one().id == lesson_id


def test_existing_student_is_untouched(db_session):
    db_session.add(Child(name="기존학생"))
    db_session.flush()
    assert add_demo(db_session) is None
    assert db_session.query(Child).one().name == "기존학생"
    assert db_session.query(LessonRecord).count() == 0
