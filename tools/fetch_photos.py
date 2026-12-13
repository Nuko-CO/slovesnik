"""Подбор фотографий со свободной лицензией (Openverse) для базы: запросы → кандидаты → выбор → assets/photo."""
import io
import json
import pathlib
import sys
import time

import requests
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from llm import generate  # noqa: E402

PROMPTS = json.loads((ROOT / "assets" / "prompts.json").read_text(encoding="utf-8"))
QUERIES = ROOT / "assets" / "photo_queries.json"
CANDIDATES = ROOT / "assets" / "photo_candidates.json"
CREDITS = ROOT / "assets" / "photo_credits.json"
OUT = ROOT / "assets" / "photo"
API = "https://api.openverse.org/v1/images/"
LICENSES = "cc0,pdm,by,by-sa,by-nc,by-nc-sa"
EXTRA = {"hero": "Almaty mountains city", "welcome": "Kazakhstan schoolchildren"}
UA = {"User-Agent": "soz-kopiri-student-project/1.0"}


def make_queries():
    items = {k: f"{v['ru']} — {v['scene']}" for k, v in PROMPTS.items()}
    ask = ("For each item give a short English stock-photo search query (2-4 words) that will find a REAL PHOTO "
           "clearly showing the meaning of the Russian word or idiom (figurative meaning for idioms). Prefer people, "
           "children, animals, nature or objects that are easy to photograph. Return JSON {\"<id>\": \"query\"}.\n"
           + json.dumps(items, ensure_ascii=False))
    q = generate(ask, as_json=True, temperature=0.2)
    q.update(EXTRA)
    QUERIES.write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8")


def search(query, n=5):
    found = []
    # если точный запрос ничего не дал, пробуем короче: последние два слова обычно самые «фотогеничные»
    for q in dict.fromkeys([query, " ".join(query.split()[-2:])]):
        r = requests.get(API, params={"q": q, "license": LICENSES, "mature": "false", "page_size": 20},
                         headers=UA, timeout=60)
        r.raise_for_status()
        found += [{k: x.get(k) for k in ("id", "url", "creator", "license", "license_version", "foreign_landing_url")}
                  for x in r.json()["results"] if (x.get("width") or 800) >= 600]
        if len(found) >= n * 2:
            break
    return found[:n * 3]


def fetch(url, w=800, h=600):
    r = requests.get(url, headers=UA, timeout=60)
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    scale = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def candidates(review_dir):
    """Скачивает до 5 кандидатов на каждый пункт и собирает контактные листы для ручного выбора."""
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    cands = json.loads(CANDIDATES.read_text(encoding="utf-8")) if CANDIDATES.exists() else {}
    review_dir = pathlib.Path(review_dir)
    review_dir.mkdir(parents=True, exist_ok=True)
    for key, q in queries.items():
        if key in cands:
            continue
        got = []
        for x in search(q):
            if len(got) == 5:
                break
            try:
                fetch(x["url"], 240, 180).save(review_dir / f"{key}_{len(got)}.jpg")
                got.append(x)
            except Exception:
                continue
        cands[key] = got
        CANDIDATES.write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")
        print(key, q, len(got), flush=True)
        time.sleep(3)


def sheet(review_dir, keys, out):
    review_dir = pathlib.Path(review_dir)
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    from PIL import ImageDraw
    canvas = Image.new("RGB", (5 * 244 + 260, len(keys) * 184), "white")
    d = ImageDraw.Draw(canvas)
    for row, key in enumerate(keys):
        label = PROMPTS.get(key, {}).get("ru", key)
        d.text((4, row * 184 + 70), f"{key}\n{label}\n{queries[key][:30]}", fill="black")
        for i in range(5):
            p = review_dir / f"{key}_{i}.jpg"
            if p.exists():
                canvas.paste(Image.open(p), (260 + i * 244, row * 184))
                d.text((264 + i * 244, row * 184 + 2), str(i), fill="yellow")
    canvas.save(out, quality=80)


def apply(choice):
    """choice: {"<id>": индекс кандидата}. Сохраняет фото и сведения об авторах."""
    cands = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    credits = json.loads(CREDITS.read_text(encoding="utf-8")) if CREDITS.exists() else {}
    OUT.mkdir(parents=True, exist_ok=True)
    for key, i in choice.items():
        # [другой_ключ, индекс] — взять кандидата, найденного для другого пункта
        x = cands[i[0]][i[1]] if isinstance(i, list) else cands[key][i]
        w, h = (1280, 560) if key == "hero" else (800, 600)
        fetch(x["url"], w, h).save(OUT / f"{key}.jpg", quality=84)
        credits[key] = {"creator": x["creator"], "license": f"CC {x['license'].upper()} {x['license_version'] or ''}".strip(),
                        "source": x["foreign_landing_url"]}
        print(key, "ok", flush=True)
    CREDITS.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "queries":
        make_queries()
    elif cmd == "candidates":
        candidates(sys.argv[2])
    elif cmd == "apply":
        apply(json.loads(sys.argv[2]))
