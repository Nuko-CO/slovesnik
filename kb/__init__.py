"""Проверенная база знаний СӨЗ КӨПІРІ и поиск по ней."""
import re

from kb.categories import PHRASE_CATEGORIES, WORD_CATEGORIES
from kb.mistakes import MISTAKES
from kb.phrases import PHRASES
from kb.speech import LEVELS, SITUATIONS
from kb.words import WORDS

WORD_INDEX = {w["word"]: w for w in WORDS}
PHRASE_INDEX = {p["phrase"]: p for p in PHRASES}
MISTAKE_INDEX = {m["id"]: m for m in MISTAKES}
WORD_CAT = {w: c for c, ws in WORD_CATEGORIES.items() for w in ws}
PHRASE_CAT = {p: c for c, ps in PHRASE_CATEGORIES.items() for p in ps}


def norm(text):
    return re.sub(r"\s+", " ", text.lower().replace("ё", "е")).strip(" .,!?;:«»\"'")


def find_word(text):
    """Слово из базы: точное совпадение или основа (отважного → отважный)."""
    q = norm(text)
    for w in WORDS:
        if norm(w["word"]) == q:
            return w
    if len(q) >= 5:
        for w in WORDS:
            stem = norm(w["word"])[:-2]
            # остаток после основы должен быть похож на окончание, а не на суффикс (искренний ≠ искренность)
            if len(stem) >= 4 and q.startswith(stem) and len(q) - len(stem) <= 4 and "ост" not in q[len(stem):]:
                return w
    return None


def find_phrase(text):
    q = norm(text)
    for p in PHRASES:
        key = norm(p["phrase"])
        # первые два слова фразеологизма достаточно надёжно его выдают
        if key in q or " ".join(key.split()[:2]) in q:
            return p
    return None


def find_mistakes(text):
    q = text.lower()
    return [m for m in MISTAKES if m["pattern"] and re.search(m["pattern"], q)]


def related(text, limit=6):
    """Записи базы, упомянутые в запросе: идут в промпт как проверенный материал."""
    q = norm(text)
    tokens = set(re.findall(r"[а-яе]+", q))
    out = []
    for w in WORDS:
        base = norm(w["word"])
        stem = base[:-2] if len(base) > 5 else base
        if base in tokens or any(t.startswith(stem) for t in tokens):
            out.append(f"Слово «{w['word']}» ({w['pos']}): {w['simple']} Қазақша: {w['kz']}. Пример: {w['example']}")
    p = find_phrase(text)
    if p:
        out.append(f"Фразеологизм «{p['phrase']}»: {p['meaning']}. Қазақша: {p['kz']}. Пример: {p['example']}")
    for m in find_mistakes(text):
        out.append(f"Типичная ошибка: «{m['wrong']}» → «{m['right']}». Причина: {m['why']}")
    return out[:limit]
