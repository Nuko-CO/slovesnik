"""Иллюстрации: готовый проверенный набор (assets/img) и необязательная генерация через Pollinations."""
import io
import json
import os
import pathlib
import time
import urllib.parse

import requests
from PIL import Image

from llm import LLMError

ROOT = pathlib.Path(__file__).resolve().parent
IMG_DIR = ROOT / "assets" / "img"
PROMPTS = json.loads((ROOT / "assets" / "prompts.json").read_text(encoding="utf-8"))
BY_RU = {v["ru"]: k for k, v in PROMPTS.items()}

API_URL = "https://image.pollinations.ai/prompt/{prompt}"
STYLE = ("Flat vector cartoon illustration for children, soft mint green, cream, light yellow and pastel blue "
         "colors, simple rounded shapes.")
# бесплатный тариф ставит подпись внизу справа — рисуем выше и срезаем эту полосу
MARK = 48
NEGATIVE = "text, letters, watermark, logo, scary, violence"


class ImageError(LLMError):
    pass


def ready(ru):
    """Путь к заранее подготовленной картинке для слова/фразеологизма/ситуации или None."""
    key = BY_RU.get(ru)
    path = IMG_DIR / f"{key}.jpg" if key else None
    return path if path and path.exists() else None


def _api_key():
    key = os.environ.get("POLLINATIONS_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets.get("POLLINATIONS_API_KEY")
    except Exception:
        return None


def draw(scene, seed=1, width=640, height=480, retries=0):
    """Рисует картинку по английскому описанию сцены. Возвращает байты JPEG."""
    url = API_URL.format(prompt=urllib.parse.quote(f"{STYLE} {scene}"))
    params = {"width": width, "height": height + MARK, "seed": seed, "nologo": "true", "negative_prompt": NEGATIVE}
    headers = {}
    key = _api_key()
    if key:
        headers["Authorization"] = f"Bearer {key}"
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, params=params, headers=headers, timeout=120)
        except requests.RequestException:
            raise ImageError("Нет связи с сервисом картинок. Попробуй позже.")
        if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
            return _crop(r.content, height)
        if r.status_code in (402, 429, 500, 502, 503) and attempt < retries:
            time.sleep(47)
            continue
        if r.status_code in (402, 429):
            raise ImageError("Художник сейчас занят: картинки можно рисовать не чаще раза в минуту. "
                             "Подожди немного и нажми ещё раз.")
        raise ImageError(f"Сервис картинок временно недоступен (HTTP {r.status_code}).")


def _crop(data, height):
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img = img.crop((0, 0, img.width, min(height, img.height - MARK)))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    return out.getvalue()
