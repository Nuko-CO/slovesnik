"""Готовит английские промпты для иллюстраций базы (assets/prompts.json) через Gemini."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import kb  # noqa: E402
from llm import generate  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "prompts.json"

items = [{"id": f"w_{i}", "ru": w["word"], "hint": w["example"]} for i, w in enumerate(kb.WORDS)]
items += [{"id": f"p_{i}", "ru": p["phrase"], "hint": f"{p['meaning']}. {p['example']}"} for i, p in enumerate(kb.PHRASES)]
items += [{"id": f"s_{i}", "ru": s["title"], "hint": s["context"]} for i, s in enumerate(kb.SITUATIONS)]

ask = ("For each item write a short English scene description (max 25 words) for a children's book illustration "
       "that shows the MEANING of the Russian word or idiom (show the figurative meaning, never the literal one). "
       "Characters are Kazakh schoolchildren aged 10-12 or their family. No text, letters or signs in the picture. "
       'Return JSON: {"<id>": "<scene>"}.\n' + json.dumps(items, ensure_ascii=False))
scenes = generate(ask, as_json=True, temperature=0.3)
OUT.write_text(json.dumps({it["id"]: {"ru": it["ru"], "scene": scenes[it["id"]]} for it in items},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print(len(scenes))
