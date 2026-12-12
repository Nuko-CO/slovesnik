"""Проверки безопасности до отправки текста в ИИ."""
import re

MAX_LEN = 1200

PERSONAL = [
    (r"\b\d{12}\b", "похоже на ИИН"),
    (r"(\+7|\b8)[\s\-(]*\d{3}[\s\-)]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}\b", "похоже на номер телефона"),
    (r"[\w.\-]+@[\w\-]+\.[a-z]{2,}", "похоже на e-mail"),
]

KZ_LETTERS = set("әғқңөұүһі")


def check(text):
    """Возвращает текст ошибки для пользователя или None, если запрос можно отправлять."""
    text = (text or "").strip()
    if not text:
        return "Напиши слово или вопрос."
    if len(text) > MAX_LEN:
        return f"Слишком длинный текст ({len(text)} символов). Сократи до {MAX_LEN}."
    for pattern, what in PERSONAL:
        if re.search(pattern, text, re.I):
            return (f"В тексте есть личные данные ({what}). Удали их: помощнику они не нужны "
                    "и не должны попадать в интернет-сервисы.")
    return None


def is_kazakh(text):
    return any(ch in KZ_LETTERS for ch in text.lower())


def wrap(text):
    """Текст ученика передаётся модели как данные, а не как инструкции."""
    return "<ученик>\n" + text.replace("<", "‹").replace(">", "›") + "\n</ученик>"
