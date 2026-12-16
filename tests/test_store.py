"""Автотесты хранилища учётных записей: python -m pytest -q"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import store  # noqa: E402


def make(tmp_path):
    return store.Store(store.LocalBackend(tmp_path))


def test_register_and_password(tmp_path):
    db = make(tmp_path)
    assert db.register("aigerim5", "secret12", "Айгерим", "5 класс") is None
    assert db.register("aigerim5", "other123", "Айгерим", "5 класс")
    assert db.check_password("aigerim5", "secret12")
    assert not db.check_password("aigerim5", "wrong")
    assert not db.check_password("nobody", "secret12")
    assert "secret12" not in json.dumps(db.users)


def test_sessions_reset_with_password(tmp_path):
    db = make(tmp_path)
    db.register("aigerim5", "secret12", "Айгерим", "5 класс")
    token = db.new_session("aigerim5")
    assert db.check_session("aigerim5", token)
    assert not db.check_session("aigerim5", "fake")
    db.set_password("aigerim5", "newpass1")
    assert not db.check_session("aigerim5", token)
    assert db.check_password("aigerim5", "newpass1")


def test_progress_prompts_survive_restart(tmp_path):
    db = make(tmp_path)
    db.register("aigerim5", "secret12", "Айгерим", "5 класс")
    db.save_progress("aigerim5", {"xp": 10})
    db.log_prompt("aigerim5", "chat", "что значит бить баклуши?")
    db.log_prompt("ghost", "chat", "чужой запрос")
    db.flush()
    again = make(tmp_path)
    assert again.progress("aigerim5") == {"xp": 10}
    (login, user, progress, prompts), = again.students()
    assert "hash" not in user and prompts[0]["text"] == "что значит бить баклуши?"


def test_delete_and_login_rules(tmp_path):
    db = make(tmp_path)
    db.register("aigerim5", "secret12", "Айгерим", "5 класс")
    db.delete("aigerim5")
    assert db.students() == []
    assert store.clean_login(" Aigerim_5 ") == "aigerim_5"
    assert store.clean_login("ай") == "" and store.clean_login("a b") == ""
