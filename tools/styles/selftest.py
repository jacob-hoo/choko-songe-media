"""브랜드별 양식 렌더러 점검: 최근 N개 주제로 완성·첫 장면·중간 장면을 그려
안전영역 위반, 글꼴 누락, 넘침을 세고, 브랜드별 대조 시트를 만든다. 게시·예약 없음.

사용: tools/.venv/bin/python tools/styles/selftest.py [N] [출력폴더]
"""
import json
import sys
import traceback
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from styles import RENDERERS  # noqa: E402
from styles.common import credit_box  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 7
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "out" / "style-selftest"
OUT.mkdir(parents=True, exist_ok=True)
topics = json.loads((ROOT / "topics.json").read_text(encoding="utf-8"))
report = {"ok": 0, "fail": []}
for brand, mod in RENDERERS.items():
    xs = [t for t in topics if t.get("brand", "choko") == brand][-N:]
    thumbs = []
    for t in xs:
        try:
            frames = [("full", mod.render(t), mod.render.last_canvas)]
            frames.append(("hook", mod.render_hook(t), mod.render_hook.last_canvas))
            if t["type"] == "list" and len(t["items"]) > 1:
                frames.append(("mid", mod.render(t, upto=1), mod.render.last_canvas))
            from make_cards import credit
            frames.append(("follow", mod.render_follow(t, None, credit), mod.render_follow.last_canvas))
            cb = credit_box()
            for b in frames[-1][2].text_boxes:
                if not (b[2] <= cb[0] or b[0] >= cb[2] or b[3] <= cb[1] or b[1] >= cb[3]):
                    report["fail"].append({"id": t["id"], "frame": "follow", "credit_overlap": b})
            for name, img, cv in frames:
                v = cv.violations()
                if v:
                    report["fail"].append({"id": t["id"], "frame": name, "safe_area": v})
            frames[0][1].save(OUT / f"{t['id']}.png")
            frames[1][1].save(OUT / f"{t['id']}-hook.png")
            frames[-1][1].save(OUT / f"{t['id']}-follow.png")
            thumbs.append(frames[0][1])
            report["ok"] += 1
        except Exception as e:  # noqa: BLE001
            report["fail"].append({"id": t["id"], "error": repr(e), "trace": traceback.format_exc(limit=2)})
    if thumbs:
        sheet = Image.new("RGB", (270 * len(thumbs), 480), (0, 0, 0))
        for i, im in enumerate(thumbs):
            sheet.paste(im.resize((270, 480)), (270 * i, 0))
        sheet.save(OUT / f"sheet-{brand}.png")
print(json.dumps(report, ensure_ascii=False, indent=1))
sys.exit(1 if report["fail"] else 0)
