"""초코송이 지혜카드 제작기: topics.json -> out/<id>.png (1080x1920) + out/<id>.mp4 (7초).

캐릭터: characters/<speaker>/pose.png 가 있으면 그 그림을 쓰고, 없으면 임시 도형 캐릭터를 그린다.
사용: .venv\\Scripts\\python.exe make_cards.py [--only 001-...] [--no-video]
"""
import argparse
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageChops

ROOT = Path(__file__).parent
OUT = ROOT / "out"
W, H = 1080, 1920
# 한글 폰트: 리눅스(클로드 PC)는 Noto Sans CJK(OFL, 상업 사용 무료, apt fonts-noto-cjk), 윈도우는 맑은고딕
_FONT_CANDIDATES = [
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
    ("C:/Windows/Fonts/malgun.ttf", "C:/Windows/Fonts/malgunbd.ttf"),
]
FONT, FONT_BOLD = next(((r, b) for r, b in _FONT_CANDIDATES if Path(r).exists()), _FONT_CANDIDATES[-1])
HANDLE = "@choko_songe_family"
VIDEO_SECONDS = 7

# 색: 따뜻한 크림 배경 + 초코 브라운
BG = (255, 247, 234)
INK = (58, 40, 30)
SUB = (130, 105, 90)
ACCENT = {"choko": (122, 74, 44), "song-e": (226, 160, 92)}

# 브랜드별 테마. topics.json 항목에 "brand"가 없으면 초코송이.
# 화자(speaker)가 초코·송이면 강아지, 그 밖에는 브랜드 상징 원(글자 한 자)을 그린다.
BRANDS = {
    "choko": {"bg": BG, "ink": INK, "sub": SUB, "badge": "초코송이 하루 한 장", "handle": HANDLE, "scale": 1.0,
              "speakers": {"choko": ACCENT["choko"], "song-e": ACCENT["song-e"]}},
    "silver": {"bg": (246, 250, 244), "ink": (24, 44, 32), "sub": (80, 100, 88), "badge": "봄날 수첩 · 부모님 생활 정보", "handle": "@ljw57183800", "scale": 1.15,
               "speakers": {"silver": (46, 110, 78)}, "emblem": "봄"},
    "mom": {"bg": (252, 246, 250), "ink": (52, 30, 60), "sub": (120, 96, 128), "badge": "엄마는 늦깎이 대학생", "handle": "@boxheysoo", "scale": 1.0,
            "speakers": {"mom": (150, 84, 160)}, "emblem": "맘"},
    # 교차 운영(2026-11-09~): 클이사가 지이사 계정에 올리는 카드
    "ssi": {"bg": (244, 247, 251), "ink": (24, 36, 56), "sub": (88, 102, 124), "badge": "씨부엉 · 문서 확인 메모", "handle": "@ssi_boo_ung", "scale": 1.0,
            "speakers": {"ssi": (40, 84, 140)}, "emblem": "부"},
    "tojung": {"bg": (250, 246, 238), "ink": (50, 34, 22), "sub": (120, 100, 80), "badge": "토정비결 · 전통 상식", "handle": "@boxhey888", "scale": 1.0,
               "speakers": {"tojung": (150, 60, 40)}, "emblem": "토"},
}
CARD = (255, 255, 255)

# 쇼츠/릴스/틱톡 UI가 덮는 영역을 피한다: 위 200, 아래 380, 오른쪽 140
SAFE_TOP, SAFE_BOTTOM, SAFE_RIGHT, SIDE = 200, 380, 140, 70


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def wrap(draw, text, fnt, width):
    lines = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        line = ""
        for ch in para:
            if draw.textlength(line + ch, font=fnt) > width and line:
                cut = line.rfind(" ")
                if cut > 0:
                    lines.append(line[:cut])
                    line = line[cut + 1:] + ch
                else:
                    lines.append(line)
                    line = ch
            else:
                line += ch
        lines.append(line)
    return lines


def text_block(draw, xy, text, fnt, width, fill, gap=1.35, align="left"):
    x, y = xy
    for line in wrap(draw, text, fnt, width):
        if align == "center":
            lx = x + (width - draw.textlength(line, font=fnt)) / 2
        else:
            lx = x
        draw.text((lx, y), line, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return y


def placeholder_dog(img, cx, cy, r, color):
    """실제 캐릭터시트가 나오기 전까지 쓰는 임시 강아지 얼굴."""
    d = ImageDraw.Draw(img)
    ear = tuple(max(0, c - 35) for c in color)
    d.ellipse((cx - r * 1.05, cy - r * 0.55, cx - r * 0.45, cy + r * 0.75), fill=ear)
    d.ellipse((cx + r * 0.45, cy - r * 0.55, cx + r * 1.05, cy + r * 0.75), fill=ear)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    d.ellipse((cx - r * 0.5, cy + r * 0.05, cx + r * 0.5, cy + r * 0.75), fill=(255, 240, 225))
    for ex in (-0.38, 0.38):
        d.ellipse((cx + r * ex - 14, cy - r * 0.2 - 14, cx + r * ex + 14, cy - r * 0.2 + 14), fill=INK)
        d.ellipse((cx + r * ex - 4, cy - r * 0.2 - 10, cx + r * ex + 4, cy - r * 0.2 - 2), fill=(255, 255, 255))
    d.ellipse((cx - 20, cy + r * 0.12, cx + 20, cy + r * 0.12 + 28), fill=INK)
    d.arc((cx - 34, cy + r * 0.25, cx, cy + r * 0.5), 20, 160, fill=INK, width=5)
    d.arc((cx, cy + r * 0.25, cx + 34, cy + r * 0.5), 20, 160, fill=INK, width=5)


def emblem(img, cx, cy, r, color, ch):
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    d.ellipse((cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82), outline=(255, 255, 255), width=6)
    f = font(int(r * 0.95), True)
    d.text((cx - d.textlength(ch, font=f) / 2, cy - f.size * 0.62), ch, font=f, fill=(255, 255, 255))


def draw_character(img, speaker, box, brand="choko"):
    x0, y0, x1, y1 = box
    art = ROOT / "characters" / speaker / "pose.png"
    if art.exists():
        ch = Image.open(art).convert("RGBA")
        ch.thumbnail((x1 - x0, y1 - y0))
        img.paste(ch, (x0, y1 - ch.height), ch)
    else:
        r = (x1 - x0) // 2 - 10
        if speaker in ACCENT:
            placeholder_dog(img, (x0 + x1) // 2, (y0 + y1) // 2, r, ACCENT[speaker])
        else:
            b = BRANDS[brand]
            emblem(img, (x0 + x1) // 2, (y0 + y1) // 2, r, b["speakers"][speaker], b.get("emblem", "?"))


def _legacy_render_hook(t):
    """첫 1.2초 장면: 제목만 크게. 인스타 3초 시청률이 2~35%라 첫 화면에 글을 다 보이지 않는다(2026-10-26)."""
    b = BRANDS[t.get("brand", "choko")]
    img = Image.new("RGB", (W, H), b["bg"])
    d = ImageDraw.Draw(img)
    usable = W - SIDE - SAFE_RIGHT
    accent = b["speakers"][t["speaker"]]
    y = SAFE_TOP + 20
    d.rounded_rectangle((SIDE - 20, y - 20, W - SAFE_RIGHT + 20, y + 40), radius=30, fill=accent)
    d.text((SIDE + 10, y - 12), t.get("badge", b["badge"]), font=font(36, True), fill=(255, 255, 255))
    hf = font(int(104 * b["scale"]), True)
    lines = wrap(d, t.get("hook", t["title"]), hf, usable)
    block = len(lines) * int(hf.size * 1.3)
    text_block(d, (SIDE, (H - block) // 2 - 160), t.get("hook", t["title"]), hf, usable, b["ink"], gap=1.3)
    char_top = (H + block) // 2 - 60
    draw_character(img, t["speaker"], (W // 2 - 170, char_top, W // 2 + 170, char_top + 340), t.get("brand", "choko"))
    d.text((SIDE, H - SAFE_BOTTOM + 10), b["handle"], font=font(30, True), fill=accent)
    return img


def _legacy_render(t, upto=None):
    """upto: 목록형에서 앞의 몇 항목만 보이게(하나씩 나타나는 장면용)."""
    b = BRANDS[t.get("brand", "choko")]
    BG_, INK_, SUB_ = b["bg"], b["ink"], b["sub"]
    k = b["scale"]
    img = Image.new("RGB", (W, H), BG_)
    d = ImageDraw.Draw(img)
    usable = W - SIDE - SAFE_RIGHT
    accent = b["speakers"][t["speaker"]]

    # 제목
    y = SAFE_TOP + 20
    d.rounded_rectangle((SIDE - 20, y - 20, W - SAFE_RIGHT + 20, y + 40), radius=30, fill=accent)
    d.text((SIDE + 10, y - 12), t.get("badge", b["badge"]), font=font(36, True), fill=(255, 255, 255))
    y += 90
    y = text_block(d, (SIDE, y), t["title"], font(int(68 * k), True), usable, INK_, gap=1.3)
    y += 40

    # 본문 카드
    card_top = y
    card_bottom = H - SAFE_BOTTOM - 330
    d.rounded_rectangle((SIDE - 20, card_top, W - SAFE_RIGHT + 20, card_bottom), radius=36, fill=CARD)
    inner = usable - 60
    cy = card_top + 50
    if upto == 0 and t["type"] != "list":
        pass
    elif t["type"] == "list":
        n = len(t["items"])
        size = 48 if n <= 3 else 44
        for i, item in enumerate(t["items"][:upto], 1):
            d.ellipse((SIDE + 10, cy + 4, SIDE + 70, cy + 64), fill=accent)
            num = str(i)
            nf = font(38, True)
            d.text((SIDE + 40 - d.textlength(num, font=nf) / 2, cy + 8), num, font=nf, fill=(255, 255, 255))
            cy = text_block(d, (SIDE + 95, cy + 2), item, font(size), inner - 95, INK_, gap=1.3) + 34
    elif t["type"] == "one":
        text_block(d, (SIDE + 10, cy + 30), t["body"], font(int(56 * k), True), inner, INK_, gap=1.4, align="center")
    elif t["type"] == "vs":
        half = (inner - 30) // 2
        for col, (head, items, color) in enumerate(
            [(t["left_head"], t["left"], SUB_), (t["right_head"], t["right"], accent)]
        ):
            x = SIDE + 10 + col * (half + 30)
            d.rounded_rectangle((x, cy, x + half, cy + 80), radius=24, fill=color)
            hf = font(int(40 * k), True)
            d.text((x + (half - d.textlength(head, font=hf)) / 2, cy + 14), head, font=hf, fill=(255, 255, 255))
            yy = cy + 120
            for item in items:
                yy = text_block(d, (x + 10, yy), "· " + item, font(int(40 * k)), half - 20, INK_, gap=1.3) + 26
        mid = SIDE + 10 + half + 15
        d.line((mid, cy + 100, mid, card_bottom - 40), fill=(230, 220, 210), width=3)

    # 캐릭터 + 말풍선
    char_top = card_bottom + 20
    char_box = (SIDE, char_top, SIDE + 280, char_top + 280)
    draw_character(img, t["speaker"], char_box, t.get("brand", "choko"))
    bx0, by0 = SIDE + 300, char_top + 40
    bx1 = W - SAFE_RIGHT + 20
    bf = font(int(40 * k), True)
    lines = wrap(d, t["bubble"], bf, bx1 - bx0 - 60)
    by1 = by0 + 50 + len(lines) * int(bf.size * 1.35)
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=40, fill=CARD, outline=accent, width=4)
    d.polygon([(bx0 + 2, by0 + 60), (bx0 - 34, by0 + 90), (bx0 + 2, by0 + 100)], fill=CARD)
    text_block(d, (bx0 + 30, by0 + 25), t["bubble"], bf, bx1 - bx0 - 60, INK_, gap=1.35)

    # 출처 + 핸들 (UI 가림 영역 바로 위)
    d.text((SIDE, H - SAFE_BOTTOM - 30), t["source"], font=font(28), fill=SUB_)
    d.text((SIDE, H - SAFE_BOTTOM + 10), b["handle"], font=font(30, True), fill=accent)
    return img


FOLLOW = {
    "choko": "팔로우·구독하면 매일 하루 한 장",
    "silver": "팔로우·구독하면 부모님 정보 매일",
    "mom": "팔로우·구독하면 공부·살림 팁 매일",
    "ssi": "팔로우·구독하면 문서 확인 팁 매일",
    "tojung": "팔로우·구독하면 전통 상식 매일",
}


def _legacy_render_follow(t, png):
    """마지막 1.5초: 완성 카드 위에 팔로우 띠를 얹는다(2026-10-26 목표: 팔로워 증가)."""
    b = BRANDS[t.get("brand", "choko")]
    img = Image.open(png).convert("RGB")
    d = ImageDraw.Draw(img)
    accent = b["speakers"][t["speaker"]]
    msg = FOLLOW.get(t.get("brand", "choko"), "팔로우하고 다음 편 받기")
    ff = font(46, True)
    y0 = H - SAFE_BOTTOM - 470
    d.rounded_rectangle((SIDE - 20, y0, W - SAFE_RIGHT + 20, y0 + 120), radius=60, fill=accent)
    d.text(((W - SAFE_RIGHT + SIDE) / 2 - d.textlength(msg + " ＋", font=ff) / 2, y0 + 30), msg + " ＋", font=ff, fill=(255, 255, 255))
    credit(d)
    return img


# 제작 표시(XOP-20261101-3PLUS3, 2026-12-07~ 새 원본만): 마지막 장면 팔로우 띠 바로 아래 오른쪽에 작게.
# 위 200·아래 380·오른쪽 140 UI 영역 밖. 기존 원본·예약은 다시 만들지 않는다.
CREDIT_TEXT = "Claude 제작"


def credit(d):
    cf = font(26, True)
    tw = d.textlength(CREDIT_TEXT, font=cf)
    x1 = W - SAFE_RIGHT - 10
    y0 = H - SAFE_BOTTOM - 470 + 120 + 16
    d.rounded_rectangle((x1 - tw - 32, y0, x1, y0 + 46), radius=23, fill=(40, 40, 40))
    d.text((x1 - tw - 16, y0 + 7), CREDIT_TEXT, font=cf, fill=(255, 255, 255))
    return (x1 - tw - 32, y0, x1, y0 + 46)


# ── 브랜드별 양식(대장님 지시 2026-12-07, BRAND-DIFFERENTIATION-20261207) ──
# 새 편은 styles/ 의 브랜드별 렌더러로만 만든다. 렌더러가 없는 브랜드는 옛 공통 카드(_legacy_*)로
# 돌아가지 않고 멈춘다. 옛 함수는 기존 원본 재현·비교용으로만 남긴다.
class LegacyMasterBlocked(RuntimeError):
    pass


def _style(t):
    from styles import RENDERERS
    brand = t.get("brand", "choko")
    if brand not in RENDERERS:
        raise LegacyMasterBlocked(
            f"{t['id']}: '{brand}' 브랜드 양식 렌더러가 없어 만들지 않음(옛 공통 카드 마스터 금지). "
            "styles/ 에 렌더러를 만들고 실제 프레임 검수를 통과한 뒤 쓴다.")
    return RENDERERS[brand]


def render(t, upto=None):
    return _style(t).render(t, upto)


def render_hook(t):
    return _style(t).render_hook(t)


def render_follow(t, png):
    return _style(t).render_follow(t, png, credit)


# 첫 장면 시험(2026-11-01): 초코송이만 움직이는 첫 장면, 봄날·엄마는 11/08 판정까지 질문 장면 유지.
MOTION_BRANDS = {"choko", "ssi", "tojung"}
MOTION_FPS = 30
MOTION_ITEM_SECONDS = 0.4


def motion_stages(t, png):
    """글이 있는 카드로 바로 시작하고, 첫 프레임부터 내용이 아래에서 차례로 올라온다."""
    n = len(t["items"]) if t["type"] == "list" else 1
    frames_dir = png.with_name(png.stem + "-motion")
    frames_dir.mkdir(exist_ok=True)
    out = []
    per = int(MOTION_ITEM_SECONDS * MOTION_FPS)
    for k in range(n):
        base = render(t, upto=k).convert("RGB")
        full = render(t, upto=k + 1 if t["type"] == "list" else None).convert("RGB")
        box = ImageChops.difference(base, full).getbbox()
        piece = full.crop(box) if box else None
        for f in range(per):
            frame = base.copy()
            if piece:
                e = 1 - (1 - (f + 1) / per) ** 3  # 끝으로 갈수록 천천히
                off = min(int((1 - e) * 90), piece.height - 1)
                frame.paste(piece.crop((0, 0, piece.width, piece.height - off)), (box[0], box[1] + off))  # 카드 밖으로 넘치지 않게
            p = frames_dir / f"{k:02d}-{f:02d}.png"
            frame.save(p)
            out.append((p, round(1 / MOTION_FPS, 4)))
    used = sum(s for _, s in out)
    out.append((png, max(VIDEO_SECONDS - used - 1.5, 2.5)))
    follow = png.with_name(png.stem + "-follow.png")
    render_follow(t, png).save(follow)
    out.append((follow, 1.5))
    return out


def stages(t, png):
    """(이미지, 초) 목록. 제목 장면 1.2초 → 목록형은 항목이 하나씩 1초 간격으로 → 완성 카드."""
    if t.get("brand", "choko") in MOTION_BRANDS:
        return motion_stages(t, png)
    hook = png.with_name(png.stem + "-hook.png")
    render_hook(t).save(hook)
    out = [(hook, 1.2)]
    if t["type"] == "list" and len(t["items"]) > 1:
        for k in range(1, len(t["items"])):
            p = png.with_name(f"{png.stem}-s{k}.png")
            render(t, upto=k).save(p)
            out.append((p, 1.0))
    rest = VIDEO_SECONDS - sum(s for _, s in out) - 1.5
    out.append((png, max(rest, 2.5)))
    follow = png.with_name(png.stem + "-follow.png")
    render_follow(t, png).save(follow)
    out.append((follow, 1.5))
    return out


def to_video(png, mp4, brand="choko", seed="", t=None):
    """세로 카드 영상. t를 주면 제목 장면 → 항목이 하나씩 나타나는 장면 → 완성 카드, 없으면 정지 카드에 느린 줌.
    소리: 공용 배경음악(music/manifest.json, Suno Premier)에서 브랜드에 맞는 곡. 없으면 자체 합성 음원, 그것도 없으면 무음."""
    from bgm import ffmpeg_audio_args, pick, topic_text
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    seq = stages(t, png) if t else [(png, VIDEO_SECONDS)]
    total = sum(s for _, s in seq)
    track = pick(brand, seed or png.stem, topic_text(t) if t else "")
    music = ROOT / "music" / "calm-cdfg.wav"
    if track:
        audio_in, af = ffmpeg_audio_args(track, total)
    else:
        audio_in, af = (["-i", str(music)] if music.exists() else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]), "anull"
    if t:
        lst = png.with_name(png.stem + "-concat.txt")
        lst.write_text("".join(f"file '{p}'\nduration {s}\n" for p, s in seq) + f"file '{seq[-1][0]}'\n")
        video_in = ["-f", "concat", "-safe", "0", "-i", str(lst)]
        vf = f"scale={W}:{H},fps=30,format=yuv420p"
    else:
        video_in = ["-loop", "1", "-i", str(png)]
        vf = (
            f"scale=2160:3840,zoompan=z='min(zoom+0.0003,1.04)':d={VIDEO_SECONDS * 30}"
            f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=30,format=yuv420p"
        )
    cmd = [
        ff, "-y", "-loglevel", "error",
        *video_in,
        *audio_in,
        "-vf", vf, "-af", af, "-t", str(total),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
        str(mp4),
    ]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--no-video", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    topics = json.loads((ROOT / "topics.json").read_text(encoding="utf-8"))
    for t in topics:
        if args.only and t["id"] != args.only:
            continue
        png = OUT / f"{t['id']}.png"
        render(t).save(png)
        if not args.no_video:
            to_video(png, OUT / f"{t['id']}.mp4", t.get("brand", "choko"), t["id"], t)
        print("ok", t["id"])


if __name__ == "__main__":
    main()
