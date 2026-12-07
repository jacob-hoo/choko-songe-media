"""브랜드별 양식 렌더러의 공통 부품(글꼴 로딩·안전영역·줄바꿈·회전 붙이기)만 둔다.

장면 구조(레이아웃 골격)는 브랜드 파일마다 따로 있다. 색만 바꾸는 공통 카드 마스터를 만들지 않는다
(대장님 지시 2026-12-07, BRAND-DIFFERENTIATION-20261207).
"""
import hashlib
import re
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
# 쇼츠/릴스/틱톡 UI가 덮는 영역: 위 200, 아래 380, 오른쪽 140. 왼쪽 여백 70.
SAFE_TOP, SAFE_BOTTOM, SAFE_RIGHT, SIDE = 200, 380, 140, 70
SAFE_BOX = (SIDE - 30, SAFE_TOP, W - SAFE_RIGHT + 30, H - SAFE_BOTTOM)

NOTO = Path("/usr/share/fonts/opentype/noto")
# OFL 1.1 서체(지이사 정본 키트, 비공개). 공개 저장소에 서체 파일을 올리지 않는다.
KIT_FONTS = Path(os.environ.get(
    "NJ_BRAND_FONTS",
    str(Path.home() / "work/brand-identity-20261207/kit/운영/브랜드차별화/2026-12-07/서체"),
))
FONT_FILES = {
    "sans": NOTO / "NotoSansCJK-Regular.ttc",
    "sans_medium": NOTO / "NotoSansCJK-Medium.ttc",
    "sans_bold": NOTO / "NotoSansCJK-Bold.ttc",
    "sans_black": NOTO / "NotoSansCJK-Black.ttc",
    "gowun": KIT_FONTS / "gowundodum-GowunDodum-Regular.ttf",
    "pen": KIT_FONTS / "nanumpenscript-NanumPenScript-Regular.ttf",
}
_TTC_KR = 1  # Noto Sans CJK .ttc 안의 KR 얼굴 순서(JP=0, KR=1, SC=2, TC=3, HK=4)
_cache = {}


class MissingFont(RuntimeError):
    pass


def font(kind, size):
    """글꼴이 없으면 기본 고딕으로 조용히 바꾸지 않고 멈춘다(제작기준 규칙 6)."""
    key = (kind, size)
    if key not in _cache:
        path = FONT_FILES[kind]
        if not path.exists():
            raise MissingFont(f"브랜드 서체 없음: {kind} → {path}")
        idx = _TTC_KR if path.suffix == ".ttc" else 0
        f = ImageFont.truetype(str(path), size, index=idx)
        if path.suffix == ".ttc" and "KR" not in " ".join(f.getname()):
            raise MissingFont(f"KR 얼굴이 아님: {f.getname()}")
        _cache[key] = f
    return _cache[key]


_notdef = {}


def missing_glyphs(fnt, s):
    """글꼴에 없는 글자(빈 네모로 찍히는 글자)를 찾는다."""
    key = id(fnt)
    if key not in _notdef:
        _notdef[key] = bytes(fnt.getmask("\U0010FFFF"))
    nd = _notdef[key]
    return sorted({ch for ch in s if not ch.isspace() and bytes(fnt.getmask(ch)) == nd})


def check_glyphs(fnt, s):
    missing = missing_glyphs(fnt, s)
    if missing:
        raise MissingFont(f"글꼴에 없는 글자 {missing!r}: {fnt.getname()} / {s!r}")


class TextOverflow(RuntimeError):
    pass


def seed(t, salt=""):
    return int(hashlib.sha1((t["id"] + salt).encode()).hexdigest(), 16)


def episode(t):
    """주제 id의 회차 번호(097-…, s134-…, h135-…, m058-…). 연속 편이 다른 장면·구도가 되게 돌리는 데 쓴다."""
    m = re.search(r"(\d+)", t["id"])
    return int(m.group(1)) if m else seed(t)


def rotate(t, n, offset=0):
    return (episode(t) + offset) % n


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


class Canvas:
    """그리면서 글자 상자를 모아 두고, 안전영역 밖으로 나간 글자를 검사한다."""

    def __init__(self, bg):
        self.img = Image.new("RGB", (W, H), bg)
        self.d = ImageDraw.Draw(self.img)
        self.text_boxes = []

    def text(self, xy, s, fnt, fill, anchor="la"):
        missing = missing_glyphs(fnt, s)
        if missing:
            raise MissingFont(f"글꼴에 없는 글자 {missing!r}: {fnt.getname()} / {s!r}")
        self.d.text(xy, s, font=fnt, fill=fill, anchor=anchor)
        if s.strip():
            self.text_boxes.append(self.d.textbbox(xy, s, font=fnt, anchor=anchor))

    def block(self, x, y, text, fnt, width, fill, gap=1.3, align="left"):
        for line in wrap(self.d, text, fnt, width):
            lx = x + (width - self.d.textlength(line, font=fnt)) / 2 if align == "center" else x
            self.text((lx, y), line, fnt, fill)
            y += int(fnt.size * gap)
        return y

    def paste_rotated(self, layer, center, angle, has_text=True):
        """RGBA 조각을 돌려 붙인다. 글자가 있는 조각은 회전 후 외곽 상자를 글자 상자로 등록."""
        r = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
        x, y = int(center[0] - r.width / 2), int(center[1] - r.height / 2)
        self.img.paste(r, (x, y), r)
        if has_text:
            bb = r.getchannel("A").getbbox()
            if bb:
                self.text_boxes.append((x + bb[0], y + bb[1], x + bb[2], y + bb[3]))
        return (x, y, x + r.width, y + r.height)

    def violations(self):
        x0, y0, x1, y1 = SAFE_BOX
        return [b for b in self.text_boxes if b[0] < x0 - 1 or b[1] < y0 - 1 or b[2] > x1 + 1 or b[3] > y1 + 1]


def lerp(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def vgrad(img, box, top, bottom):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        d.line((x0, y, x1, y), fill=lerp(top, bottom, (y - y0) / max(1, y1 - y0 - 1)))


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def source_text(t):
    s = t.get("source", "")
    return s


def credit_box():
    """make_cards.credit()이 그리는 'Claude 제작' 표시 자리(팔로우 띠 바로 아래 오른쪽)."""
    return (W - SAFE_RIGHT - 200, H - SAFE_BOTTOM - 470 + 136, W - SAFE_RIGHT - 10, H - SAFE_BOTTOM - 470 + 182)
