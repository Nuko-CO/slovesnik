"""Заранее рисует проверенный набор картинок в assets/img (повторный запуск дорисовывает недостающие)."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import images  # noqa: E402

EXTRA = {
    "hero": ("Panorama of Astana city skyline with Baiterek tower and blue domes, snow-capped Tian Shan mountains, "
             "green trees, golden eagle in the sky, sunny morning", 1024, 440),
    "welcome": ("Kazakh schoolboy and schoolgirl with backpacks walking across a bridge made of open books toward "
                "Astana city and mountains, sunrise", 960, 540),
}

jobs = [(k, *v) for k, v in EXTRA.items()] + [(k, v["scene"], 640, 480) for k, v in images.PROMPTS.items()]
for i, (key, scene, w, h) in enumerate(jobs):
    out = images.IMG_DIR / f"{key}.jpg"
    if out.exists():
        continue
    try:
        data = images.draw(scene, seed=7, width=w, height=h, retries=6)
    except images.ImageError as e:
        print(key, "FAIL", e, flush=True)
    else:
        out.write_bytes(data)
        print(f"{i + 1}/{len(jobs)} {key} {len(data) // 1024} KB", flush=True)
    time.sleep(46)
