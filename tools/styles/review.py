"""새 양식 예약 전 검수 게이트(BRAND-DIFFERENTIATION-20261207).

1) sheet: 새로 만든 mp4에서 첫·중간·끝 프레임을 뽑아
   - 같은 날 대조 시트(우리 3계정 + 지이사가 준 씨부엉·토정 프레임)
   - 브랜드별 최근 7편 첫 장면 시트(저장소 루트의 기존 원본 mp4)
   를 만들고, 원고 묶음(review.json)을 visual_review.status=PENDING 으로 쓴다.
2) 사람(클이사)이 시트 PNG를 직접 열어 본다. 같은 골격·같은 장면이 반복되면 다시 만든다.
3) pass: 직접 본 편만 PASS로 바꾸고 지이사 check_brand_identity.py 를 돌린다. PASS가 아니면 예약하지 않는다.

사용:
  tools/.venv/bin/python tools/styles/review.py sheet <날짜> <topic_id>... [--gpt <프레임png>...]
  tools/.venv/bin/python tools/styles/review.py pass  <날짜> <topic_id>... --reviewer Claude --note "본 내용"
게시·예약·커밋은 하지 않는다.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from styles import MOTION_PLAN, RENDERERS, STYLE_META  # noqa: E402
from styles.common import font  # noqa: E402

TOOLS = Path(__file__).resolve().parent.parent
REPO = TOOLS.parent
OUT = TOOLS / "out" / "style-review"
CHECKER = Path.home() / "work/brand-identity-20261207/kit/운영/check_brand_identity.py"
BRAND_ID = {"choko": "7435740", "silver": "7435746", "mom": "7435751"}
FF = imageio_ffmpeg.get_ffmpeg_exe()


def topics():
    return {t["id"]: t for t in json.loads((TOOLS / "topics.json").read_text(encoding="utf-8"))}


def duration(mp4):
    r = subprocess.run([FF, "-i", str(mp4)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            h, m, s = line.split("Duration:")[1].split(",")[0].strip().split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 7.0


def frame(mp4, sec, png):
    subprocess.run([FF, "-v", "error", "-y", "-ss", f"{sec:.2f}", "-i", str(mp4), "-frames:v", "1", str(png)], check=True)
    return png


FROM_DIR = None


def find_mp4(tid, new=False):
    """새 편은 제작 폴더(tools/out 또는 --from-dir)에서, 기존 편은 저장소 루트의 게시 원본에서 찾는다."""
    if new:
        cands = ([FROM_DIR / f"{tid}.mp4", FROM_DIR / f"styletest-{tid}.mp4"] if FROM_DIR else []) + [TOOLS / "out" / f"{tid}.mp4"]
    else:
        cands = [REPO / f"{tid}.mp4"]
    for p in cands:
        if p.exists():
            return p
    return None


def sheet(paths_labels, out_png, title):
    cols = len(paths_labels)
    im = Image.new("RGB", (max(1, cols) * 270, 540), (30, 30, 30))
    d = ImageDraw.Draw(im)
    d.text((10, 6), title, font=font("sans_bold", 24), fill=(255, 255, 255))
    for i, (p, lab) in enumerate(paths_labels):
        if p and Path(p).exists():
            im.paste(Image.open(p).convert("RGB").resize((260, 462)), (i * 270 + 5, 40))
        else:
            d.rectangle((i * 270 + 5, 40, i * 270 + 265, 502), outline=(200, 80, 80), width=4)
            d.text((i * 270 + 20, 260), "프레임 없음", font=font("sans_bold", 26), fill=(240, 120, 120))
        d.text((i * 270 + 8, 508), lab[:22], font=font("sans", 20), fill=(230, 230, 230))
    im.save(out_png)
    return out_png


def cmd_sheet(a):
    global FROM_DIR
    FROM_DIR = Path(a.from_dir) if a.from_dir else None
    T = topics()
    day = OUT / a.date
    day.mkdir(parents=True, exist_ok=True)
    items, same_day = [], []
    for tid in a.ids:
        t = T[tid]
        brand = t.get("brand", "choko")
        if brand not in RENDERERS:
            sys.exit(f"{tid}: {brand} 은 클이사 양식 렌더러 대상이 아님")
        mp4 = find_mp4(tid, new=True)
        if not mp4:
            sys.exit(f"{tid}: mp4 없음(먼저 make_cards.py --only {tid})")
        dur = duration(mp4)
        fr = [frame(mp4, s, day / f"{tid}-{n}.png") for n, s in (("first", 0.1), ("mid", dur * 0.5), ("last", dur - 0.3))]
        same_day += [(fr[0], f"{brand} 첫"), (fr[1], f"{brand} 중간")]
        # 최근 7편(기존 원본) 첫 장면
        prev = [x for x in T.values() if x.get("brand", "choko") == brand and find_mp4(x["id"])
                and x["id"] not in a.ids]
        if FROM_DIR:  # 시험: 같은 주제의 기존 원본은 최근 7편에서 빼지 않고 그대로 비교
            prev = [x for x in T.values() if x.get("brand", "choko") == brand and find_mp4(x["id"])]
        recent = []
        for x in prev[-7:]:
            p = day / f"recent-{x['id']}.png"
            if not p.exists():
                frame(find_mp4(x["id"]), 0.1, p)
            recent.append((p, x["id"]))
        sheet(recent + [(fr[0], "NEW " + tid)], day / f"recent7-{tid}.png", f"{brand} 최근 7편 첫 장면 + 새 편")
        items.append({**STYLE_META[brand], "brand_id": BRAND_ID[brand], "content_id": tid, "motion_plan": MOTION_PLAN[brand],
                      "visual_review": {"status": "PENDING", "reviewer": "", "frames": [str(p) for p in fr]}})
    for g in a.gpt or []:
        same_day.append((g, Path(g).stem))
    if not a.gpt:
        same_day += [(None, "씨부엉(지이사 프레임 미수령)"), (None, "토정(지이사 프레임 미수령)")]
    sheet(same_day, day / "same-day.png", f"{a.date} 같은 날 계정 대조(첫·중간 장면)")
    bundle = day / "review.json"
    old = json.loads(bundle.read_text()) if bundle.exists() else {"items": []}
    keep = [x for x in old["items"] if x["content_id"] not in a.ids]
    bundle.write_text(json.dumps({"items": keep + items}, ensure_ascii=False, indent=1))
    print(json.dumps({"same_day": str(day / "same-day.png"),
                      "recent7": [str(day / f"recent7-{i}.png") for i in a.ids], "bundle": str(bundle),
                      "next": "시트를 직접 열어 보고, 통과한 편만 review.py pass"}, ensure_ascii=False, indent=1))


def cmd_pass(a):
    bundle = OUT / a.date / "review.json"
    data = json.loads(bundle.read_text())
    for x in data["items"]:
        if x["content_id"] in a.ids:
            x["visual_review"].update(status="PASS", reviewer=a.reviewer, note=a.note)
    bundle.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    sub = {"items": [x for x in data["items"] if x["content_id"] in a.ids]}
    tmp = OUT / a.date / "review-pass.json"
    tmp.write_text(json.dumps(sub, ensure_ascii=False, indent=1))
    r = subprocess.run([sys.executable, str(CHECKER), str(tmp)], capture_output=True, text=True)
    print(r.stdout or r.stderr)
    sys.exit(r.returncode)


ap = argparse.ArgumentParser()
sp = ap.add_subparsers(dest="cmd", required=True)
s1 = sp.add_parser("sheet")
s1.add_argument("date")
s1.add_argument("ids", nargs="+")
s1.add_argument("--gpt", nargs="*")
s1.add_argument("--from-dir", help="시험용: 새 mp4가 있는 폴더(styletest-<id>.mp4)")
s2 = sp.add_parser("pass")
s2.add_argument("date")
s2.add_argument("ids", nargs="+")
s2.add_argument("--reviewer", required=True)
s2.add_argument("--note", required=True)
a = ap.parse_args()
cmd_sheet(a) if a.cmd == "sheet" else cmd_pass(a)
