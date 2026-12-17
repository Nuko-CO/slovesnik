"""Учётные записи учеников, их прогресс и запросы — общее хранилище для всех сессий сервера.

Данные держатся в памяти процесса и раз в FLUSH_EVERY секунд сбрасываются в два файла:
users.json (логины, хэши паролей) и progress.json (прогресс и запросы). Файлы лежат либо в приватном
репозитории GitHub (секреты DATA_GITHUB_TOKEN и DATA_GITHUB_REPO), либо локально в папке data/.
Один файл на всех и редкая запись — потому что GitHub ограничивает число коммитов в час.
"""
import atexit
import base64
import copy
import hashlib
import hmac
import json
import pathlib
import re
import secrets
import threading
import time

import requests

FLUSH_EVERY = 30
MAX_PROMPTS = 300
MAX_WORKS = 200
MAX_SESSIONS = 5
_LOGIN = re.compile(r"[a-z0-9_]{3,20}")


class StoreError(Exception):
    pass


class LocalBackend:
    persistent = False
    label = "папка data/ на сервере"

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)

    def read(self, name):
        path = self.folder / name
        return path.read_text(encoding="utf-8") if path.exists() else None

    def write(self, name, text):
        self.folder.mkdir(parents=True, exist_ok=True)
        tmp = self.folder / (name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(self.folder / name)


class GitHubBackend:
    persistent = True

    def __init__(self, repo, token, branch="main"):
        self.url = f"https://api.github.com/repos/{repo}/contents/"
        self.branch = branch
        self.label = f"приватный репозиторий {repo}"
        self.http = requests.Session()
        self.http.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
        self.sha = {}

    def _meta(self, name):
        r = self.http.get(self.url + name, params={"ref": self.branch}, timeout=20)
        if r.status_code == 404:
            return None
        if r.status_code != 200:
            raise StoreError(f"GitHub: HTTP {r.status_code} при чтении {name}")
        return r.json()

    def read(self, name):
        meta = self._meta(name)
        if meta is None:
            return None
        self.sha[name] = meta["sha"]
        if meta.get("encoding") == "base64" and meta.get("content"):
            return base64.b64decode(meta["content"]).decode("utf-8")
        # файлы больше 1 МБ API отдаёт без содержимого — берём сам blob
        r = self.http.get(meta["git_url"], headers={"Accept": "application/vnd.github.raw"}, timeout=60)
        r.raise_for_status()
        return r.content.decode("utf-8")

    def write(self, name, text):
        body = {"message": f"update {name}", "branch": self.branch,
                "content": base64.b64encode(text.encode("utf-8")).decode()}
        for _ in range(2):
            if name in self.sha:
                body["sha"] = self.sha[name]
            r = self.http.put(self.url + name, json=body, timeout=60)
            if r.status_code in (200, 201):
                self.sha[name] = r.json()["content"]["sha"]
                return
            if r.status_code in (409, 422):
                # файл изменили снаружи — берём новый sha, запись из памяти главнее
                meta = self._meta(name)
                self.sha.pop(name, None)
                if meta:
                    self.sha[name] = meta["sha"]
                continue
            break
        raise StoreError(f"GitHub: HTTP {r.status_code} при записи {name}")


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000).hex()


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def clean_login(raw):
    login = (raw or "").strip().lower()
    return login if _LOGIN.fullmatch(login) else ""


class Store:
    def __init__(self, backend):
        self.backend = backend
        self.lock = threading.RLock()
        self.dirty = set()
        self.error = ""
        self.users = json.loads(backend.read("users.json") or "{}")
        self.data = json.loads(backend.read("progress.json") or "{}")
        threading.Thread(target=self._loop, daemon=True).start()
        atexit.register(self.flush)

    # ---------- запись ----------

    def _loop(self):
        while True:
            time.sleep(FLUSH_EVERY)
            self.flush()

    def flush(self):
        with self.lock:
            todo = {name: json.dumps(self.users if name == "users.json" else self.data, ensure_ascii=False)
                    for name in self.dirty}
            self.dirty.clear()
        for name, text in todo.items():
            try:
                self.backend.write(name, text)
                self.error = ""
            except (StoreError, requests.RequestException) as e:
                self.error = str(e)
                with self.lock:
                    self.dirty.add(name)

    def _touch(self, *names):
        self.dirty.update(names)

    # ---------- учётные записи ----------

    def register(self, login, password, name, grade):
        with self.lock:
            if login in self.users:
                return "Такой логин уже занят — придумай другой."
            salt = secrets.token_hex(16)
            self.users[login] = {"name": name, "grade": grade, "salt": salt, "hash": _hash(password, salt),
                                 "created": int(time.time()), "sessions": []}
            self.data[login] = {"progress": None, "prompts": []}
            self._touch("users.json", "progress.json")
        return None

    def check_password(self, login, password):
        user = self.users.get(login)
        return bool(user) and hmac.compare_digest(user["hash"], _hash(password, user["salt"]))

    def set_password(self, login, password):
        with self.lock:
            user = self.users[login]
            user["salt"] = secrets.token_hex(16)
            user["hash"] = _hash(password, user["salt"])
            user["sessions"] = []
            self._touch("users.json")

    def new_session(self, login):
        """Токен «запомнить меня»: в браузере лежит сам токен, на сервере — только его хэш."""
        token = secrets.token_urlsafe(24)
        with self.lock:
            sessions = self.users[login]["sessions"]
            sessions.append(_token_hash(token))
            del sessions[:-MAX_SESSIONS]
            self._touch("users.json")
        return token

    def check_session(self, login, token):
        user = self.users.get(login)
        return bool(user and token) and _token_hash(token) in user["sessions"]

    def drop_session(self, login, token):
        with self.lock:
            user = self.users.get(login)
            if user and token and _token_hash(token) in user["sessions"]:
                user["sessions"].remove(_token_hash(token))
                self._touch("users.json")

    def delete(self, login):
        with self.lock:
            self.users.pop(login, None)
            self.data.pop(login, None)
            self._touch("users.json", "progress.json")

    def user(self, login):
        return self.users.get(login)

    # ---------- прогресс и запросы ----------

    def progress(self, login):
        with self.lock:
            return copy.deepcopy(self.data.get(login, {}).get("progress"))

    def save_progress(self, login, progress):
        with self.lock:
            if login not in self.users:
                return
            entry = self.data.setdefault(login, {"progress": None, "prompts": []})
            if entry["progress"] != progress:
                entry["progress"] = copy.deepcopy(progress)
                self._touch("progress.json")

    def log_prompt(self, login, section, text, blocked=""):
        with self.lock:
            if login not in self.users:
                return
            prompts = self.data.setdefault(login, {"progress": None, "prompts": []})["prompts"]
            prompts.append({"time": int(time.time()), "section": section, "text": text[:600], "blocked": blocked})
            del prompts[:-MAX_PROMPTS]
            self._touch("progress.json")

    def log_work(self, login, section, task, text, check):
        """Ответ ученика на задание и результат антиплагиата; повтор того же ответа не дублируется."""
        with self.lock:
            if login not in self.users:
                return
            works = self.data.setdefault(login, {"progress": None, "prompts": []}).setdefault("works", [])
            if works and works[-1]["task"] == task and works[-1]["text"] == text[:600]:
                return
            works.append({"time": int(time.time()), "section": section, "task": task, "text": text[:600],
                          "score": check["score"], "source": check["source"], "who": check["who"]})
            del works[:-MAX_WORKS]
            self._touch("progress.json")

    def works_of_others(self, login):
        """Ответы всех учеников, кроме login: [(логин, текст)] — источники для антиплагиата."""
        with self.lock:
            return [(other, w["text"]) for other, entry in self.data.items() if other != login
                    for w in entry.get("works", [])]

    def works(self):
        """Все ответы для админ-панели: [(логин, учётная запись без секретов, ответ)]."""
        with self.lock:
            return [(login, {"name": user["name"], "grade": user["grade"]}, dict(w))
                    for login, user in self.users.items() for w in self.data.get(login, {}).get("works", [])]

    def students(self):
        """Снимок для админ-панели: [(логин, учётная запись без секретов, прогресс, запросы)]."""
        with self.lock:
            rows = []
            for login, user in self.users.items():
                entry = self.data.get(login, {})
                public = {k: v for k, v in user.items() if k not in ("salt", "hash", "sessions")}
                rows.append((login, public, copy.deepcopy(entry.get("progress")), list(entry.get("prompts", []))))
            return rows
