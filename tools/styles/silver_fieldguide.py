"""봄날 수첩 B_FIELD_GUIDE: 부모님과 챙기는 자녀를 위한 생활 현장 안내서.

- 위: 생활 현장 장면(산책길·부엌·버스 정류장·현관) + 핵심 숫자를 크게 보여 주는 돋보기 원.
- 가운데: 짙은 초록 띠 위의 큰 흰 제목(Noto Sans CJK KR Black).
- 아래: 한 번에 한 확인 지점. 방금 나온 항목만 진하게 강조. 본문 56px 이상.
- 70대가 읽기 편한 크기와 대비. 작은 글씨 번호 목록 카드 금지.
"""
import re

from PIL import Image, ImageDraw

from .common import rotate, H, SAFE_BOTTOM, SAFE_RIGHT, SAFE_TOP, SIDE, W, Canvas, hexc, seed, vgrad, wrap, font

PAPER, GREEN, SKY, DEEP = hexc("#F6FAF4"), hexc("#2E6E4E"), hexc("#BBDCE6"), hexc("#214B35")
INK = (22, 40, 30)
SCENES = ["walk", "kitchen", "bus", "door"]
HANDLE = "@ljw57183800"
BODY_MIN = 56


def key_figure(t):
    """제목·질문에서 숫자+단위 하나를 뽑아 돋보기 안에 크게. 없으면 None."""
    text = (t.get("title", "") + " " + t.get("hook", "")).replace("\n", " ")
    m = re.search(r"(영하\s?)?\d[\d,.]*\s?(%|g|kg|도|세|살|년생|만\s?원|원|분|시간|회|개|일|월|mm|cm|dB|번)?", text)
    if not m:
        return None
    s = m.group(0).replace(" ", "")
    return s if len(s) <= 6 else None


def _scene(cv, t, box):
    """현장 장면 한 칸. 단순한 평면 삽화(직접 제작)."""
    img, d = cv.img, cv.d
    x0, y0, x1, y1 = box
    kind = SCENES[rotate(t, len(SCENES))]
    vgrad(img, box, (226, 240, 246), SKY)
    gy = y0 + int((y1 - y0) * 0.68)
    if kind == "walk":
        d.rectangle((x0, gy, x1, y1), fill=(170, 206, 160))
        d.polygon([(x0 + 360, gy), (x0 + 520, gy), (x1, y1), (x0 + 200, y1)], fill=(232, 222, 196))
        for i, x in enumerate((x0 + 90, x1 - 150)):
            d.rectangle((x - 10, gy - 160, x + 10, gy + 20), fill=(110, 86, 60))
            d.ellipse((x - 100, gy - 300, x + 100, gy - 110), fill=(120, 170, 120))
        d.rectangle((x0 + 120, gy + 40, x0 + 330, gy + 60), fill=(120, 90, 60))  # 벤치
        d.rectangle((x0 + 130, gy + 60, x0 + 145, gy + 110), fill=(90, 70, 50))
        d.rectangle((x0 + 305, gy + 60, x0 + 320, gy + 110), fill=(90, 70, 50))
    elif kind == "kitchen":
        d.rectangle((x0, gy, x1, y1), fill=(220, 226, 214))
        d.rectangle((x0, gy - 20, x1, gy + 10), fill=(200, 208, 196))
        d.rectangle((x0 + 60, y0 + 50, x0 + 300, gy - 60), fill=(240, 244, 238), outline=(160, 176, 166), width=6)  # 냉장고
        d.line((x0 + 60, y0 + 200, x0 + 300, y0 + 200), fill=(160, 176, 166), width=6)
        for i in range(3):
            d.rounded_rectangle((x0 + 380 + i * 120, gy - 110, x0 + 470 + i * 120, gy - 20), radius=12,
                                fill=((240, 220, 180), (200, 224, 210), (236, 200, 196))[i])
    elif kind == "bus":
        d.rectangle((x0, gy, x1, y1), fill=(200, 204, 200))
        d.rectangle((x0, gy + 60, x1, gy + 76), fill=(250, 250, 250))
        d.rectangle((x0 + 120, y0 + 60, x0 + 140, gy), fill=(90, 100, 96))
        d.rounded_rectangle((x0 + 40, y0 + 50, x0 + 220, y0 + 180), radius=16, fill=GREEN)
        d.rounded_rectangle((x0 + 330, gy - 200, x1 - 30, gy - 10), radius=30, fill=(120, 170, 200))
        for i in range(4):
            d.rectangle((x0 + 360 + i * 105, gy - 170, x0 + 440 + i * 105, gy - 100), fill=(220, 238, 246))
    else:  # door
        d.rectangle((x0, gy, x1, y1), fill=(214, 200, 180))
        d.rectangle((x0 + 120, y0 + 40, x0 + 380, gy), fill=(170, 130, 96), outline=(120, 90, 66), width=8)
        d.ellipse((x0 + 330, y0 + 260, x0 + 352, y0 + 282), fill=(240, 210, 120))
        d.rectangle((x0 + 450, y0 + 120, x0 + 600, y0 + 260), fill=(250, 250, 244), outline=(150, 150, 140), width=4)
        d.rectangle((x0 + 450, gy - 70, x0 + 640, gy), fill=(180, 160, 130))
    return kind


def _magnifier(cv, t, cx, cy, r):
    fig = key_figure(t)
    d = cv.d
    d.ellipse((cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14), fill=DEEP)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255))
    d.line((cx + r * 0.72, cy + r * 0.72, cx + r * 1.25, cy + r * 1.25), fill=DEEP, width=34)
    label = fig or "봄"
    size = 130
    while size > 48 and cv.d.textlength(label, font=font("sans_black", size)) > r * 1.6:
        size -= 4
    cv.text((cx, cy), label, font("sans_black", size), GREEN, anchor="mm")


def _title_band(cv, text, y, size=78):
    f = font("sans_black", size)
    width = W - SIDE - SAFE_RIGHT - 40
    lines = wrap(cv.d, text, f, width)
    h = len(lines) * int(size * 1.22) + 56
    cv.d.rectangle((0, y, W, y + h), fill=DEEP)
    cv.block(SIDE + 10, y + 26, text, f, width, (255, 255, 255), gap=1.22)
    return y + h


def _items(t):
    if t["type"] == "list":
        return t["items"]
    if t["type"] == "one":
        return [x for x in t["body"].split("\n\n") if x.strip()] or [t["body"]]
    return [f"{t['left_head']}: " + ", ".join(t["left"]), f"{t['right_head']}: " + ", ".join(t["right"])]


def _items_height(cv, items, size):
    width = W - SIDE - SAFE_RIGHT - 120
    f = font("sans_bold", size)
    return sum(len(wrap(cv.d, x.replace("\n", " "), f, width)) * int(size * 1.28) + 34 for x in items)


def _title_height(cv, text, size=78):
    return len(wrap(cv.d, text, font("sans_black", size), W - SIDE - SAFE_RIGHT - 40)) * int(size * 1.22) + 56


def _checkpoints(cv, t, y, upto, bottom):
    """확인 지점: 큰 체크 상자 + 56px 이상 굵은 글씨. 마지막으로 나온 항목만 연두 강조."""
    items = _items(t)
    n = len(items) if upto is None else upto
    size = 64
    width = W - SIDE - SAFE_RIGHT - 120
    while size > BODY_MIN:
        need = sum(len(wrap(cv.d, x.replace("\n", " "), font("sans_bold", size), width)) * int(size * 1.28) + 34 for x in items)
        if y + need <= bottom:
            break
        size -= 2
    f = font("sans_bold", size)
    for i, item in enumerate(items[:n]):
        lines = wrap(cv.d, item.replace("\n", " "), f, width)
        h = len(lines) * int(size * 1.28) + 18
        if i == n - 1 and upto is not None:
            cv.d.rounded_rectangle((SIDE - 20, y - 10, W - SAFE_RIGHT + 20, y + h), radius=22, fill=(214, 236, 214))
        cv.d.rounded_rectangle((SIDE, y + 8, SIDE + 64, y + 72), radius=10, outline=GREEN, width=7)
        cv.d.line((SIDE + 14, y + 40, SIDE + 30, y + 58), fill=GREEN, width=9)
        cv.d.line((SIDE + 30, y + 58, SIDE + 56, y + 20), fill=GREEN, width=9)
        cv.block(SIDE + 100, y, item.replace("\n", " "), f, width, INK, gap=1.28)
        y += h + 16
    return y


def _footer(cv, t):
    cv.text((SIDE, H - SAFE_BOTTOM - 48), t.get("source", ""), font("sans_medium", 32), (60, 84, 70))
    cv.d.text((SIDE, H - SAFE_BOTTOM + 12), HANDLE, font=font("sans_bold", 32), fill=GREEN)


def _badge(cv, t):
    b = t.get("badge", "봄날 수첩 · 생활 현장 안내")
    f = font("sans_bold", 38)
    cv.text((SIDE, SAFE_TOP + 10), b, f, GREEN)


def render(t, upto=None):
    cv = Canvas(PAPER)
    _badge(cv, t)
    sx0, sy0 = 0, SAFE_TOP + 70
    bottom = H - SAFE_BOTTOM - 70
    title = t["title"].replace("\n", " ") if len(t["title"]) < 14 else t["title"]
    need = _title_height(cv, title) + 40 + _items_height(cv, _items(t), 64)
    scene_h = max(360, min(760, bottom - sy0 - need - 20))
    _scene(cv, t, (sx0, sy0, W, sy0 + scene_h))
    r = min(170, scene_h // 2 - 50)
    _magnifier(cv, t, W - SAFE_RIGHT - r - 20, sy0 + scene_h // 2 + 10, r)
    if t.get("bubble"):
        f = font("sans_bold", 40)
        tw = cv.d.textlength(t["bubble"], font=f)
        bx = SIDE
        by = sy0 + 30
        cv.d.rounded_rectangle((bx - 10, by - 6, bx + tw + 30, by + 64), radius=14, fill=(255, 255, 255), outline=GREEN, width=4)
        cv.text((bx + 10, by + 6), t["bubble"], f, DEEP)
    y = _title_band(cv, title, sy0 + scene_h)
    _checkpoints(cv, t, y + 40, upto, bottom)
    _footer(cv, t)
    render.last_canvas = cv
    return cv.img


def render_hook(t):
    """첫 장면: 질문 하나를 아주 크게. 위 장면 + 돋보기."""
    cv = Canvas(PAPER)
    _badge(cv, t)
    sy0 = SAFE_TOP + 70
    _scene(cv, t, (0, sy0, W, sy0 + 640))
    _magnifier(cv, t, W // 2, sy0 + 320, 190)
    f = font("sans_black", 96)
    text = t.get("hook", t["title"])
    lines = wrap(cv.d, text, f, W - SIDE - SAFE_RIGHT - 20)
    y = sy0 + 700
    cv.block(SIDE, y, text, f, W - SIDE - SAFE_RIGHT - 20, INK, gap=1.25)
    _footer(cv, t)
    render_hook.last_canvas = cv
    return cv.img


FOLLOW = "＋ 팔로우: 부모님 생활 정보 매일"


def render_follow(t, png, credit):
    """마지막 1.5초: 현장 장면 + 제목 띠 + 큰 초록 팔로우 단추(확인 지점을 덮지 않는 별도 장면)."""
    cv = Canvas(PAPER)
    _badge(cv, t)
    sy0 = SAFE_TOP + 70
    _scene(cv, t, (0, sy0, W, sy0 + 420))
    _magnifier(cv, t, W - SAFE_RIGHT - 170, sy0 + 210, 150)
    title = t["title"].replace("\n", " ") if len(t["title"]) < 14 else t["title"]
    y = _title_band(cv, title, sy0 + 420)
    y0 = H - SAFE_BOTTOM - 470
    cv.d.rounded_rectangle((SIDE - 20, y0, W - SAFE_RIGHT + 20, y0 + 120), radius=18, fill=GREEN, outline=DEEP, width=6)
    cv.text(((SIDE + W - SAFE_RIGHT) / 2, y0 + 60), FOLLOW, font("sans_black", 50), (255, 255, 255), anchor="mm")
    if y + 30 < y0 - 90:
        cv.block(SIDE, y + 30, "부모님께 이 영상을 보내 드리세요", font("sans_bold", 56), W - SIDE - SAFE_RIGHT, INK)
    _footer(cv, t)
    credit(cv.d)
    render_follow.last_canvas = cv
    return cv.img
