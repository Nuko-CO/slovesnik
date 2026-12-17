"""Автотесты антиплагиата: python -m pytest -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import originality as o  # noqa: E402
import store  # noqa: E402


def test_copied_example_is_caught():
    res = o.check("отважный мальчик спас маленького котенка")
    assert res["score"] == 1.0 and "отважный" in res["source"]
    assert o.verdict(res["score"]) == "copy"


def test_phrase_example_is_caught():
    res = o.check("Вместо того, чтобы делать домашнее задание, он бил баклуши!")
    assert o.verdict(res["score"]) == "copy" and "баклуши" in res["source"]


def test_partial_copy_is_similar():
    assert o.verdict(o.check("Отважный мальчик спас котёнка")["score"]) == "similar"


def test_own_sentence_passes():
    for text in ("Мой отважный друг не боится собак", "Мой брат очень отважный и сильный",
                 "Бабушка с заботой поливала цветы на окне"):
        assert o.verdict(o.check(text)["score"]) == "ok", text


def test_short_answer_is_not_judged():
    assert o.check("Отважный мальчик спас")["score"] == 0.0


def test_task_text_is_not_plagiarism():
    task = "Продолжи предложение: «Я подошёл к котёнку и…»"
    assert o.check("Я подошёл к котёнку и взял его домой", allowed=task)["score"] == 0.0


def test_other_student_source():
    friend = "Мы с классом поднялись на высокую гору и смотрели на облака"
    res = o.check("Мы с классом поднялись на высокую гору и смотрели на облака.",
                  [("ответом другого ученика", friend, "aigerim5")])
    assert res["who"] == "aigerim5" and res["score"] == 1.0


def test_store_works(tmp_path):
    db = store.Store(store.LocalBackend(tmp_path))
    db.register("aigerim5", "secret12", "Айгерим", "5 класс")
    db.register("dana6", "secret12", "Дана", "6 класс")
    check = o.check("Отважный мальчик спас маленького котёнка")
    db.log_work("aigerim5", "dictionary", "слово", "Отважный мальчик спас маленького котёнка", check)
    db.log_work("aigerim5", "dictionary", "слово", "Отважный мальчик спас маленького котёнка", check)
    assert len(db.works()) == 1
    assert db.works_of_others("dana6") == [("aigerim5", "Отважный мальчик спас маленького котёнка")]
    assert db.works_of_others("aigerim5") == []
    db.flush()
    again = store.Store(store.LocalBackend(tmp_path))
    assert again.works()[0][2]["score"] == 1.0
