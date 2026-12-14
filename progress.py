"""«Мой словарный маршрут»: прогресс ученика, повторение, уровни и достижения.

Прогресс хранится в сессии браузера и сохраняется/загружается файлом JSON,
поэтому на сервере не остаётся никаких данных ученика.
"""
import json
import re
import time

LEVELS = [(0, "Новичок · Бастаушы"), (60, "Исследователь · Ізденуші"),
          (160, "Знаток · Білгір"), (320, "Мастер слова · Сөз шебері")]

ACHIEVEMENTS = [
    ("first_word", "🌱 Первое слово", lambda p: len(p["words"]) >= 1),
    ("ten_words", "📚 Первые 10 слов", lambda p: len(p["words"]) >= 10),
    ("mastered5", "⭐ 5 освоенных слов", lambda p: len(mastered(p)) >= 5),
    ("phrase", "🧩 Первый фразеологизм", lambda p: len(p["phrases"]) >= 1),
    ("phrase_pro", "🎓 Знаток фразеологизмов", lambda p: sum(f["ok"] > 0 for f in p["phrases"].values()) >= 5),
    ("speech3", "🗣️ 3 речевых задания", lambda p: sum(e["section"] == "speech" for e in p["exercises"]) >= 3),
    ("sentences", "✍️ Мастер предложений", lambda p: sum(e["section"] in ("speech", "dictionary", "phrases")
                                                       and e["score"] >= 4 for e in p["exercises"]) >= 5),
    ("perfect", "🏅 Текст без ошибок", lambda p: any(e["section"] == "speech" and e["score"] == e["max"]
                                                    for e in p["exercises"])),
]


def new():
    return {"version": 1, "words": {}, "phrases": {}, "exercises": [], "mistake_types": {}, "xp": 0, "saved": [],
            "name": "", "grade": ""}


def _word(p, word):
    return p["words"].setdefault(word, {"seen": 0, "ok": 0, "bad": 0, "last": 0})


def see_word(p, word):
    w = _word(p, word)
    w["seen"] += 1
    w["last"] = int(time.time())


def answer_word(p, word, ok):
    w = _word(p, word)
    w["ok" if ok else "bad"] += 1
    w["last"] = int(time.time())
    p["xp"] += 10 if ok else 2


def answer_phrase(p, phrase, ok):
    f = p["phrases"].setdefault(phrase, {"ok": 0, "bad": 0})
    f["ok" if ok else "bad"] += 1
    p["xp"] += 10 if ok else 2


def exercise(p, section, score, max_score, title="", mistake_types=()):
    p["exercises"].append({"section": section, "score": score, "max": max_score, "title": title[:80],
                           "time": int(time.time())})
    for t in mistake_types:
        p["mistake_types"][t] = p["mistake_types"].get(t, 0) + 1
    p["xp"] += 4 * score


def save_word(p, word):
    """«Добавить в мой словарь»: личный список слов ученика."""
    if word not in p["saved"]:
        p["saved"].append(word)
        p["xp"] += 2


def mastered(p):
    return [w for w, s in p["words"].items() if s["ok"] >= 2 and s["ok"] > s["bad"]]


def to_repeat(p, limit=8):
    """Сначала слова с ошибками, затем просмотренные, но не проверенные."""
    items = [(w, s) for w, s in p["words"].items() if w not in mastered(p)]
    items.sort(key=lambda x: (-(x[1]["bad"] - x[1]["ok"]), x[1]["ok"], x[1]["last"]))
    return [w for w, _ in items[:limit]]


def confused(p):
    return [w for w, s in p["words"].items() if s["bad"] > 0]


def level(p):
    current, nxt = LEVELS[0], None
    for i, (need, name) in enumerate(LEVELS):
        if p["xp"] >= need:
            current = (need, name)
            nxt = LEVELS[i + 1] if i + 1 < len(LEVELS) else None
    return current[1], nxt


def achievements(p):
    return [title for _, title, rule in ACHIEVEMENTS if rule(p)]


def dump(p):
    return json.dumps(p, ensure_ascii=False, indent=1)


def load(raw):
    """Загрузка файла прогресса с проверкой структуры."""
    return _check(json.loads(raw))


def _check(data):
    base = new()
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Это не файл прогресса СӨЗ КӨПІРІ.")
    for key, default in base.items():
        # поля, появившиеся в новых версиях, в старых файлах просто отсутствуют
        data.setdefault(key, default)
        if not isinstance(data[key], type(default)):
            raise ValueError("Файл прогресса повреждён.")
    return data


GRADES = ["5 класс", "6 класс"]
_NAME = re.compile(r"[A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі -]{2,30}")


def clean_name(raw):
    """Имя ученика: только буквы, пробел и дефис, 2–30 символов; иначе пустая строка."""
    name = " ".join(raw.split())
    return name[:1].upper() + name[1:] if _NAME.fullmatch(name) else ""


def profile(name, grade):
    p = new()
    p["name"], p["grade"] = name, grade
    return p


def dump_profiles(profiles, current):
    """Все ученики этого браузера: {имя: прогресс} и кто сейчас занимается."""
    return json.dumps({"version": 1, "current": current, "profiles": profiles}, ensure_ascii=False)


def load_profiles(raw):
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("profiles"), dict):
        raise ValueError("Повреждён список учеников.")
    profiles = {}
    for name, p in data["profiles"].items():
        try:
            profiles[name] = _check(p)
        except ValueError:
            continue
        profiles[name]["name"] = name
    current = data.get("current") if data.get("current") in profiles else ""
    return profiles, current


def last_active(p):
    times = [s["last"] for s in p["words"].values()] + [e.get("time", 0) for e in p["exercises"]]
    return max(times, default=0)
