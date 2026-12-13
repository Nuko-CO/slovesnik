"""«Мой словарный маршрут»: прогресс ученика, повторение, уровни и достижения.

Прогресс хранится в сессии браузера и сохраняется/загружается файлом JSON,
поэтому на сервере не остаётся никаких данных ученика.
"""
import json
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
    return {"version": 1, "words": {}, "phrases": {}, "exercises": [], "mistake_types": {}, "xp": 0, "saved": []}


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
    data = json.loads(raw)
    base = new()
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Это не файл прогресса СӨЗ КӨПІРІ.")
    for key, default in base.items():
        # поля, появившиеся в новых версиях, в старых файлах просто отсутствуют
        data.setdefault(key, default)
        if not isinstance(data[key], type(default)):
            raise ValueError("Файл прогресса повреждён.")
    return data
