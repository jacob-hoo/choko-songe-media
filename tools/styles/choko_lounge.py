"""초코송이 C_DOG_LOUNGE: 강아지 초코·송이의 장면이 화면 대부분을 차지하는 음악 라운지형.

- 장면(비 오는 카페 / 시험 전날 밤 책상 / 산책길 / 눈 오는 밤 창가)과 구도(강아지 위치)를 편마다 돌린다.
- 캐릭터 외형 정본이 아직 없으므로 두 강아지는 뒷모습 참고 삽화로만 그린다(새 외형 확정 금지).
- 글자는 위 걸이 간판(제목)과 아래 대화 메모(내용)로 짧게. Gowun Dodum(OFL).
"""
import math

from PIL import Image, ImageDraw

from .common import (rotate, H, SAFE_BOTTOM, SAFE_RIGHT, SAFE_TOP, SIDE, W, Canvas, hexc, lerp, seed, vgrad, wrap,
                     font)

CORAL, APRICOT, CHOKO, SONGE = hexc("#D98D75"), hexc("#F6DAB4"), hexc("#7A4A2C"), hexc("#E2A05C")
INK, CREAM = (58, 36, 26), (255, 246, 232)
DOG = {"choko": CHOKO, "song-e": SONGE}
SCENES = ["rain-cafe", "exam-night", "walk", "snow-night"]
MOOD_SCENE = {"rain-cafe": "rain-cafe", "exam-night": "exam-night", "snow-night": "snow-night"}
HANDLE = "@choko_songe_family"


def scene_of(t):
    # 회차마다 장면을 돌린다(최근 7편 안에서 같은 장면이 두 번 이어지지 않게).
    return SCENES[rotate(t, len(SCENES))]


def _dog_back(d, cx, floor, s, color):
    """뒷모습 강아지: 몸·머리·늘어진 귀·꼬리. s=크기 배율."""
    dark = tuple(max(0, c - 40) for c in color)
    d.ellipse((cx - 95 * s, floor - 170 * s, cx + 95 * s, floor), fill=color)            # 몸
    d.ellipse((cx - 70 * s, floor - 300 * s, cx + 70 * s, floor - 160 * s), fill=color)  # 머리
    d.ellipse((cx - 92 * s, floor - 270 * s, cx - 48 * s, floor - 170 * s), fill=dark)   # 왼귀
    d.ellipse((cx + 48 * s, floor - 270 * s, cx + 92 * s, floor - 170 * s), fill=dark)   # 오른귀
    d.arc((cx + 60 * s, floor - 120 * s, cx + 170 * s, floor - 10 * s), 200, 330, fill=dark, width=int(16 * s))  # 꼬리
    d.ellipse((cx - 40 * s, floor - 205 * s, cx + 40 * s, floor - 175 * s), fill=lerp(color, (255, 255, 255), 0.25))  # 목 털


def _window(d, box, glass_top, glass_bot, img):
    x0, y0, x1, y1 = box
    vgrad(img, box, glass_top, glass_bot)
    d.rectangle(box, outline=CHOKO, width=16)
    d.line(((x0 + x1) // 2, y0, (x0 + x1) // 2, y1), fill=CHOKO, width=10)
    d.line((x0, (y0 + y1) // 2, x1, (y0 + y1) // 2), fill=CHOKO, width=10)


def _scene(cv, t, kind, dogs_x):
    img, d = cv.img, cv.d
    k = seed(t, "detail")
    if kind == "walk":
        vgrad(img, (0, 0, W, 1200), (250, 214, 186), CORAL)
        d.ellipse((620, 300, 820, 500), fill=(255, 236, 200))  # 저녁 해
        d.ellipse((-300, 900, 700, 1400), fill=(196, 132, 104))
        d.ellipse((400, 940, 1400, 1450), fill=(184, 120, 96))
        d.rectangle((0, 1100, W, H), fill=(170, 112, 90))
        d.polygon([(380, 1100), (700, 1100), (1000, H), (80, H)], fill=APRICOT)  # 산책길
        for i, x in enumerate((120, 930, 200)):
            y = 760 + i * 40
            d.rectangle((x - 8, y, x + 8, y + 260), fill=(110, 70, 50))
            d.ellipse((x - 90, y - 150, x + 90, y + 40), fill=(150, 96, 70) if i % 2 else (166, 108, 80))
        floor = 1230
    else:
        night = kind in ("exam-night", "snow-night")
        wall_top, wall_bot = ((150, 88, 84), CORAL) if night else (APRICOT, CORAL)
        vgrad(img, (0, 0, W, H), wall_top, wall_bot)
        wx = 150 + (k % 3) * 60
        box = (wx - 60, 400, wx + 640, 1120)
        glass = ((70, 66, 110), (196, 130, 128)) if night else ((170, 186, 200), (236, 206, 196))
        _window(d, box, glass[0], glass[1], img)
        if kind == "rain-cafe":
            for i in range(60):
                x = box[0] + 20 + (i * 97 + k) % (box[2] - box[0] - 40)
                y = box[1] + 20 + (i * 53 + k) % (box[3] - box[1] - 90)
                d.line((x, y, x - 6, y + 46), fill=(232, 238, 245), width=3)
        elif kind == "snow-night":
            for i in range(70):
                x = box[0] + 20 + (i * 89 + k) % (box[2] - box[0] - 40)
                y = box[1] + 20 + (i * 61 + k) % (box[3] - box[1] - 40)
                r = 4 + i % 5
                d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 250, 255))
        else:  # exam-night: 달과 별, 스탠드
            d.ellipse((box[2] - 190, box[1] + 50, box[2] - 80, box[1] + 160), fill=(255, 238, 190))
            for i in range(14):
                x = box[0] + 40 + (i * 131 + k) % (box[2] - box[0] - 80)
                y = box[1] + 40 + (i * 71 + k) % 300
                d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(255, 245, 210))
            lx = 880
            d.polygon([(lx - 40, 880), (lx + 40, 880), (lx + 150, 1180), (lx - 150, 1180)], fill=(255, 226, 170))
            d.rectangle((lx - 6, 820, lx + 6, 880), fill=CHOKO)
            d.ellipse((lx - 50, 780, lx + 50, 850), fill=(236, 160, 100))
        # 창턱·탁자
        d.rectangle((0, 1160, W, 1200), fill=(120, 72, 46))
        d.rectangle((0, 1200, W, H), fill=(176, 110, 74) if not night else (140, 84, 60))
        mx = box[2] + 70 if box[2] + 70 < 940 else box[0] - 80
        d.rectangle((mx - 34, 1100, mx + 34, 1160), fill=CREAM)  # 머그
        d.arc((mx + 20, 1110, mx + 60, 1150), 270, 90, fill=CREAM, width=8)
        for j in range(3):
            d.arc((mx - 20 + j * 16, 1040, mx + j * 16, 1095), 200, 340, fill=(255, 240, 225), width=4)
        if kind == "exam-night":
            for j, c in enumerate(((96, 120, 150), (170, 90, 80), (200, 170, 110))):
                d.rectangle((120 + j * 6, 1120 - j * 26, 330 - j * 10, 1146 - j * 26), fill=c)
        floor = 1180
    # 두 강아지(뒷모습). 말하는 쪽이 조금 앞.
    speaker = t.get("speaker", "choko")
    for name, x in dogs_x.items():
        s = 1.3 if name == "choko" else 1.07
        if name == speaker:
            s *= 1.06
        _dog_back(d, x, floor + (20 if kind == "walk" else 0), s, DOG[name])
    return floor


def _dogs_x(t):
    v = rotate(t, 3, 1)
    return [{"choko": 300, "song-e": 590}, {"song-e": 290, "choko": 580}, {"choko": 470, "song-e": 740}][v]


def _sign(cv, text, y, big=False):
    """걸이 간판(제목). 끈 두 줄 + 크림 판."""
    f = font("gowun", 80 if big else 70)
    width = W - SIDE - SAFE_RIGHT - 60
    lines = wrap(cv.d, text, f, width - 40)
    h = len(lines) * int(f.size * 1.25) + 60
    x0, x1 = SIDE + 10, W - SAFE_RIGHT - 10
    cv.d.line((x0 + 80, SAFE_TOP - 10, x0 + 80, y), fill=CHOKO, width=6)
    cv.d.line((x1 - 80, SAFE_TOP - 10, x1 - 80, y), fill=CHOKO, width=6)
    cv.d.rounded_rectangle((x0, y, x1, y + h), radius=28, fill=CREAM, outline=CHOKO, width=6)
    cv.block(x0 + 30, y + 26, text, f, x1 - x0 - 60, INK, gap=1.25, align="center")
    return y + h


def _note(cv, t, upto):
    """아래 대화 메모: 항목을 초코·송이 색 점으로 번갈아 붙인 짧은 말."""
    x0, x1 = SIDE - 10, W - SAFE_RIGHT + 10
    f = font("gowun", 44)
    width = x1 - x0 - 120
    rows = []
    if t["type"] == "list":
        for i, item in enumerate(t["items"][:upto]):
            rows.append((("choko", "song-e")[i % 2], item))
    elif t["type"] == "one":
        if upto != 0:
            rows.append((t.get("speaker", "choko"), t["body"].replace("\n\n", "\n")))
    else:  # vs
        rows.append(("choko", f"{t['left_head']} · " + " / ".join(t["left"])))
        rows.append(("song-e", f"{t['right_head']} · " + " / ".join(t["right"])))
    heights = [len(wrap(cv.d, txt, f, width)) * int(f.size * 1.3) + 22 for _, txt in rows]
    full_rows = len(t.get("items", [])) if t["type"] == "list" else len(rows) or 1
    # 메모 크기는 다 보였을 때 기준으로 고정(항목이 하나씩 올라와도 판이 커지지 않게)
    all_h = sum(len(wrap(cv.d, x, f, width)) * int(f.size * 1.3) + 22
                for x in (t.get("items") or [r[1] for r in rows] or [""]))
    src_f = font("gowun", 28)
    bottom = H - SAFE_BOTTOM - 10
    top = bottom - all_h - 120
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((x0, top, x1, bottom), radius=36, fill=CREAM + (236,))
    cv.img.paste(layer, (0, 0), layer)
    y = top + 34
    for (who, txt), h in zip(rows, heights):
        cv.d.ellipse((x0 + 34, y + 12, x0 + 64, y + 42), fill=DOG[who])
        cv.block(x0 + 90, y, txt, f, width, INK, gap=1.3)
        y += h
    cv.text((x0 + 34, bottom - 50), t.get("source", ""), src_f, (120, 90, 70))
    return top, full_rows


def _bubble(cv, t, dogs_x, floor):
    if not t.get("bubble"):
        return
    who = t.get("speaker", "choko") if t.get("speaker") in DOG else "choko"
    cx = dogs_x[who]
    f = font("gowun", 40)
    tw = min(cv.d.textlength(t["bubble"], font=f), 560)
    lines = wrap(cv.d, t["bubble"], f, 560)
    bw, bh = tw + 60, len(lines) * 54 + 36
    bx0 = max(SIDE, min(cx - bw / 2, W - SAFE_RIGHT - bw))
    by1 = floor - 420
    cv.d.rounded_rectangle((bx0, by1 - bh, bx0 + bw, by1), radius=30, fill=(255, 255, 255), outline=DOG[who], width=5)
    cv.d.polygon([(cx - 18, by1 - 2), (cx + 18, by1 - 2), (cx, by1 + 30)], fill=(255, 255, 255))
    cv.block(bx0 + 30, by1 - bh + 16, t["bubble"], f, bw - 60, INK, gap=1.3)


def _handle(cv, y=None):
    # 계정명은 기존 카드처럼 UI 띠 자리(아래 380 안쪽)에 둔다. 글자 안전영역 검사 대상 아님.
    cv.d.text((SIDE, H - SAFE_BOTTOM + 12), HANDLE, font=font("gowun", 30), fill=CREAM)


def render(t, upto=None):
    cv = Canvas(APRICOT)
    kind = scene_of(t)
    dx = _dogs_x(t)
    floor = _scene(cv, t, kind, dx)
    _sign(cv, t.get("badge_title") or t["title"], SAFE_TOP + 30)
    _bubble(cv, t, dx, floor)
    n = len(t.get("items", [])) if t["type"] == "list" else None
    _note(cv, t, upto if upto is not None else n)
    _handle(cv)
    render.last_canvas = cv
    return cv.img


def render_hook(t):
    cv = Canvas(APRICOT)
    kind = scene_of(t)
    dx = _dogs_x(t)
    _scene(cv, t, kind, dx)
    _sign(cv, t.get("hook", t["title"]), SAFE_TOP + 60, big=True)
    _handle(cv)
    render_hook.last_canvas = cv
    return cv.img


FOLLOW = "팔로우하면 매일 초코·송이 라운지"


def render_follow(t, png, credit):
    """마지막 1.5초: 같은 장면에서 내용 메모를 내리고 갈색 걸이 팔로우 간판을 건다(내용을 덮지 않음)."""
    cv = Canvas(APRICOT)
    dx = _dogs_x(t)
    floor = _scene(cv, t, scene_of(t), dx)
    _sign(cv, t["title"], SAFE_TOP + 30)
    _bubble(cv, t, dx, floor)
    d = cv.d
    y0 = H - SAFE_BOTTOM - 470
    x0, x1 = SIDE - 10, W - SAFE_RIGHT + 10
    d.line((x0 + 90, y0 - 50, x0 + 90, y0), fill=CHOKO, width=6)
    d.line((x1 - 90, y0 - 50, x1 - 90, y0), fill=CHOKO, width=6)
    d.rounded_rectangle((x0, y0, x1, y0 + 120), radius=20, fill=CHOKO)
    cv.text(((x0 + x1) / 2, y0 + 60), FOLLOW, font("gowun", 46), CREAM, anchor="mm")
    cv.text((SIDE, H - SAFE_BOTTOM - 50), t.get("source", ""), font("gowun", 28), (255, 240, 225))
    _handle(cv)
    credit(d)
    render_follow.last_canvas = cv
    return cv.img
