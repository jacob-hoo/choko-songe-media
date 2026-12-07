"""엄마는 늦깎이 대학생 M_CAMPUS_COLLAGE: 과제 연습 일지·캠퍼스 노트 콜라주.

- 라벤더 모눈 바탕 위에 비대칭으로 겹친 종이: 기울어진 포스트잇(제목, Nanum Pen Script),
  줄 노트(내용, 고딕 본문), 흑백 스케치 사진 조각, 마스킹테이프.
- 진행 흔적: 지운 초안 줄, 손글씨 체크, 여백 메모(말풍선 대신).
- 씨부엉의 정돈된 도구 화면, 초코의 카페 캐릭터 장면과 구분. 실제 사용 후기처럼 꾸미지 않는다.
"""
from PIL import Image, ImageDraw

from .common import rotate, TextOverflow, check_glyphs, H, SAFE_BOTTOM, SAFE_RIGHT, SAFE_TOP, SIDE, W, Canvas, hexc, seed, wrap, font

LAV, PURPLE, PAPER, INK = hexc("#EEE3F1"), hexc("#9654A0"), hexc("#FFFDF8"), hexc("#483E4D")
HANDLE = "@boxheysoo"
SKETCH = ["laptop", "books", "jars", "timer"]


def pen(s):
    """Nanum Pen Script에 없는 문장부호를 같은 뜻의 글자로 바꾼다(글꼴을 몰래 바꾸지 않음)."""
    return s.replace("·", ", ").replace("→", "-").replace("…", "...")


def _grid(cv):
    d = cv.d
    for x in range(0, W, 54):
        d.line((x, 0, x, H), fill=(228, 212, 232), width=2)
    for y in range(0, H, 54):
        d.line((0, y, W, y), fill=(228, 212, 232), width=2)


def _tape(cv, cx, cy, angle, w=180):
    layer = Image.new("RGBA", (w, 56), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rectangle((0, 0, w, 56), fill=(214, 196, 222, 190))
    r = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    cv.img.paste(r, (int(cx - r.width / 2), int(cy - r.height / 2)), r)


def _sticky(cv, text, center, angle, size=96, wmax=700):
    f = font("pen", size)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    check_glyphs(f, pen(text))
    lines = wrap(probe, pen(text), f, wmax - 80)
    w = int(min(wmax, max(probe.textlength(l, font=f) for l in lines) + 100))
    h = len(lines) * int(size * 1.08) + 90
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((6, 10, w, h), fill=(120, 90, 130, 60))
    d.rectangle((0, 0, w - 8, h - 10), fill=(236, 214, 244, 255))
    y = 40
    for l in lines:
        d.text((40, y), l, font=f, fill=INK)
        y += int(size * 1.08)
    box = cv.paste_rotated(layer, center, angle)
    _tape(cv, center[0], box[1] + 24, angle + 3, 160)
    return box


def _sketch(cv, kind, center, angle):
    """흑백 스케치 사진 조각(직접 그린 선화)."""
    w, h = 300, 340
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((0, 0, w, h), fill=(250, 250, 250, 255))
    d.rectangle((18, 18, w - 18, h - 70), fill=(214, 214, 214, 255))
    g = (70, 70, 70, 255)
    if kind == "laptop":
        d.rectangle((60, 70, 240, 180), outline=g, width=6)
        d.polygon([(40, 190), (260, 190), (280, 230), (20, 230)], outline=g, width=6)
        for i in range(3):
            d.line((80, 95 + i * 25, 200 - i * 30, 95 + i * 25), fill=g, width=5)
    elif kind == "books":
        for i in range(4):
            d.rectangle((50 + i * 10, 200 - i * 40, 250 - i * 6, 236 - i * 40), outline=g, width=5)
    elif kind == "jars":
        for i in range(3):
            x = 50 + i * 75
            d.rectangle((x, 110, x + 60, 230), outline=g, width=5)
            d.rectangle((x - 5, 95, x + 65, 115), fill=g)
    else:
        d.ellipse((80, 70, 220, 210), outline=g, width=7)
        d.line((150, 140, 150, 95), fill=g, width=6)
        d.line((150, 140, 185, 150), fill=g, width=6)
        d.rectangle((135, 50, 165, 70), fill=g)
    return cv.paste_rotated(layer, center, angle, has_text=False)


def _notebook(cv, t, box, angle, upto):
    """줄 노트 한 장: 내용 줄마다 손글씨 체크. 맨 위에 지운 초안 한 줄."""
    x0, y0, x1, ymax = box
    w = x1 - x0
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    if t["type"] == "list":
        items = t["items"]
    elif t["type"] == "one":
        items = [x for x in t["body"].split("\n\n") if x.strip()]
    else:
        items = [f"{t['left_head']}: " + ", ".join(t["left"]), f"{t['right_head']}: " + ", ".join(t["right"])]
    width = w - 230
    size = 52
    while True:
        bf = font("sans_medium", size)
        need = sum(len(wrap(d, x.replace("\n", " "), bf, width)) * (size + 20) + 14 for x in items)
        if 140 + need + 100 <= ymax - y0 or size <= 40:
            break
        size -= 2
    if 140 + need + 100 > ymax - y0:
        raise TextOverflow(f"노트에 다 안 들어감: {t['id']}")
    h = max(140 + need + 130, 620)
    h = min(h, ymax - y0)
    y0 += int((ymax - y0 - h) * 0.45)  # 남는 자리는 노트 위아래로 나눠 비대칭 여백
    y1 = y0 + h
    _notebook.bottom = y1
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((8, 12, w, h), fill=(110, 80, 120, 50))
    d.rectangle((0, 0, w - 8, h - 12), fill=PAPER + (255,))
    for yy in range(150, h - 30, 66):
        d.line((30, yy, w - 40, yy), fill=(216, 206, 228), width=2)
    d.line((90, 0, 90, h - 12), fill=(226, 170, 196), width=3)
    pf = font("pen", 58)
    tag = pen(t.get("badge", "오늘의 과제 연습"))
    d.text((110, 30), tag, font=pf, fill=PURPLE)
    tw = d.textlength(tag, font=pf)
    d.line((110, 96, 110 + tw, 92), fill=PURPLE, width=4)
    n = len(items) if upto is None else upto
    check_glyphs(pf, tag)
    y = 140
    for i, item in enumerate(items[:n]):
        txt = item.replace("\n", " ")
        d.text((110, y - 6), f"{i + 1}.", font=font("pen", 64), fill=PURPLE)
        check_glyphs(bf, txt)
        for line in wrap(d, txt, bf, width):
            d.text((170, y), line, font=bf, fill=INK)
            y += size + 20
        # 손글씨 체크
        cx = w - 70
        d.line((cx - 26, y - 44, cx - 10, y - 24), fill=PURPLE, width=7)
        d.line((cx - 10, y - 24, cx + 20, y - 74), fill=PURPLE, width=7)
        y += 14
    src = t.get("source", "")
    check_glyphs(font("sans", 28), src)
    d.text((110, h - 70), src, font=font("sans", 28), fill=(120, 110, 126))
    return cv.paste_rotated(layer, ((x0 + x1) / 2, (y0 + y1) / 2), angle)


def _margin_note(cv, text, center, angle):
    f = font("pen", 66)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    s = pen(text)
    check_glyphs(f, s)
    lines = wrap(probe, s, f, 520)
    w = int(max(probe.textlength(l, font=f) for l in lines)) + 30
    h = len(lines) * 70 + 30
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = 10
    for l in lines:
        d.text((10, y), l, font=f, fill=PURPLE)
        y += 70
    d.line((10, h - 8, w - 10, h - 14), fill=PURPLE, width=4)
    return cv.paste_rotated(layer, center, angle)


def _draft_page(cv, center, angle):
    """첫 장면 아래쪽: 빈 줄 노트에 '초안' 손글씨와 지운 줄(진행 흔적)."""
    w, h = 760, 300
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((0, 0, w, h), fill=PAPER + (255,))
    for yy in range(80, h, 60):
        d.line((24, yy, w - 24, yy), fill=(216, 206, 228), width=2)
    d.text((40, 14), "오늘 과제 초안", font=font("pen", 60), fill=PURPLE)
    d.line((40, 130, 520, 124), fill=INK, width=5)
    d.line((40, 190, 380, 186), fill=INK, width=5)
    d.line((40, 140, 520, 112), fill=PURPLE, width=4)  # 지운 줄
    return cv.paste_rotated(layer, center, angle)


def _layout(t):
    return rotate(t, 3)


def render(t, upto=None):
    cv = Canvas(LAV)
    _grid(cv)
    v = _layout(t)
    sk = SKETCH[rotate(t, len(SKETCH), 2)]
    n_items = len(t.get("items", [])) or 2
    nb_top = 640 if n_items <= 3 else 600
    if v == 0:
        _sketch(cv, sk, (W - SAFE_RIGHT - 130, SAFE_TOP + 220), 6)
        _sticky(cv, t["title"], (SIDE + 330, SAFE_TOP + 240), -3, size=104, wmax=660)
        _notebook(cv, t, (SIDE - 10, nb_top, W - SAFE_RIGHT + 10, H - SAFE_BOTTOM - 110), -1.5, upto)
        note_at, note_ang = (W - SAFE_RIGHT - 230, H - SAFE_BOTTOM - 85), -4
    elif v == 1:
        _sketch(cv, sk, (SIDE + 140, SAFE_TOP + 230), -7)
        _sticky(cv, t["title"], (SIDE + 520, SAFE_TOP + 230), 3, size=104, wmax=580)
        _notebook(cv, t, (SIDE, nb_top, W - SAFE_RIGHT, H - SAFE_BOTTOM - 110), 1.5, upto)
        note_at, note_ang = (SIDE + 250, H - SAFE_BOTTOM - 85), 3
    else:
        _sticky(cv, t["title"], (W // 2 - 40, SAFE_TOP + 190), -2, size=108, wmax=760)
        _sketch(cv, sk, (W - SAFE_RIGHT - 120, nb_top - 40), 9)
        _notebook(cv, t, (SIDE - 10, nb_top + 20, W - SAFE_RIGHT - 30, H - SAFE_BOTTOM - 110), -1, upto)
        note_at, note_ang = (W // 2, H - SAFE_BOTTOM - 85), -2
    if t.get("bubble") and (upto is None or upto >= n_items):
        ny = min(_notebook.bottom + 90, H - SAFE_BOTTOM - 85)
        _margin_note(cv, t["bubble"], (note_at[0], ny), note_ang)
    cv.d.text((SIDE, H - SAFE_BOTTOM + 12), HANDLE, font=font("sans_bold", 30), fill=PURPLE)
    render.last_canvas = cv
    return cv.img


def render_hook(t):
    """첫 장면: 질문을 큰 포스트잇 한 장에 손글씨로. 스케치 조각과 테이프."""
    cv = Canvas(LAV)
    _grid(cv)
    sk = SKETCH[rotate(t, len(SKETCH), 2)]
    _sketch(cv, sk, (SIDE + 200, SAFE_TOP + 260), -6)
    _draft_page(cv, (W // 2 + 40, 1330), -4 if seed(t) % 2 else 3)
    _sticky(cv, t.get("hook", t["title"]), (W // 2 - 20, 900), 2 if seed(t) % 2 else -2, size=118, wmax=820)
    cv.d.text((SIDE, H - SAFE_BOTTOM + 12), HANDLE, font=font("sans_bold", 30), fill=PURPLE)
    render_hook.last_canvas = cv
    return cv.img


FOLLOW = "팔로우하고 같이 공부해요 +"


def render_follow(t, png, credit):
    """마지막 1.5초: 제목 포스트잇 + 스케치 + 여백 메모, 보라 종이띠 팔로우(노트 내용을 덮지 않는 별도 장면)."""
    cv = Canvas(LAV)
    _grid(cv)
    sk = SKETCH[rotate(t, len(SKETCH), 2)]
    _sketch(cv, sk, (W - SAFE_RIGHT - 140, SAFE_TOP + 230), 7)
    _sticky(cv, t["title"], (SIDE + 330, SAFE_TOP + 300), -3, size=110, wmax=660)
    if t.get("bubble"):
        _margin_note(cv, t["bubble"], (W // 2, 880), -2)
    y0 = H - SAFE_BOTTOM - 470
    layer = Image.new("RGBA", (W - SAFE_RIGHT - SIDE + 40, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(0, 8), (layer.width, 0), (layer.width - 6, 120), (4, 112)], fill=PURPLE + (255,))
    d.text((layer.width / 2, 58), FOLLOW, font=font("pen", 78), fill=(255, 255, 255), anchor="mm")
    cv.img.paste(layer, (SIDE - 20, y0), layer)
    cv.text_boxes.append((SIDE - 20, y0, SIDE - 20 + layer.width, y0 + 120))
    cv.d.text((SIDE, H - SAFE_BOTTOM + 12), HANDLE, font=font("sans_bold", 30), fill=PURPLE)
    credit(cv.d)
    render_follow.last_canvas = cv
    return cv.img
