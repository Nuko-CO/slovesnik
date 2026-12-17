"""Антиплагиат для ответов ученика: не списан ли текст с примера или у другого ученика.

Работает без ИИ и внешних сервисов. Текст сравнивается по словам без учёта регистра, «ё» и знаков препинания.
Мера — доля фрагментов ответа из нескольких слов подряд (3 слова, у коротких ответов — 2), которые
встречаются в источнике. Фрагменты из текста самого задания (начало предложения, вопрос) не считаются.
"""
import re

from kb import PHRASES, WORDS

COPY = 0.8
SIMILAR = 0.5
MIN_WORDS = 4

BASE = ([(f"примером к слову «{w['word']}»", w["example"]) for w in WORDS]
        + [(f"примером к фразеологизму «{p['phrase']}»", p["example"]) for p in PHRASES])


def words(text):
    return re.findall(r"[а-яa-z0-9]+(?:-[а-яa-z0-9]+)*", (text or "").lower().replace("ё", "е"))


def shingles(ws, n):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def overlap(text, source, allowed=""):
    """Доля фрагментов ответа, найденных в источнике (0…1)."""
    ws = words(text)
    if len(ws) < MIN_WORDS:
        return 0.0
    n = 3 if len(ws) >= 6 else 2
    own = shingles(ws, n) - shingles(words(allowed), n)
    if not own:
        return 0.0
    return len(own & shingles(words(source), n)) / len(own)


def check(text, sources=(), allowed=""):
    """Лучшее совпадение среди базы и дополнительных источников [(подпись, текст, автор)].

    Возвращает {"score", "source", "match", "who"}; who — логин ученика-источника или "".
    """
    best = {"score": 0.0, "source": "", "match": "", "who": ""}
    for item in [(label, src, "") for label, src in BASE] + list(sources):
        label, src, who = item
        score = overlap(text, src, allowed)
        if score > best["score"]:
            best = {"score": round(score, 2), "source": label, "match": src, "who": who}
    return best


def verdict(score):
    if score >= COPY:
        return "copy"
    if score >= SIMILAR:
        return "similar"
    return "ok"
