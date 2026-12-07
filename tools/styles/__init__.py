"""브랜드별 양식 렌더러(BRAND-DIFFERENTIATION-20261207).

브랜드마다 장면 구조가 다른 모듈을 쓴다. 여기 없는 브랜드는 옛 공통 카드로 돌아가지 않고 멈춘다.
"""
from . import choko_lounge, mom_collage, silver_fieldguide

RENDERERS = {
    "choko": choko_lounge,
    "silver": silver_fieldguide,
    "mom": mom_collage,
}
STYLE_META = {
    "choko": {"style_id": "C_DOG_LOUNGE", "layout_family": "character_lounge_scene",
              "image_language": "강아지 초코·송이 뒷모습 장면(카페·밤 책상·산책·눈 오는 밤), 글자는 걸이 간판과 대화 메모"},
    "silver": {"style_id": "B_FIELD_GUIDE", "layout_family": "senior_life_fieldguide",
               "image_language": "생활 현장 장면 + 핵심 숫자 돋보기, 초록 제목 띠, 한 번에 한 확인 지점(56px 이상)"},
    "mom": {"style_id": "M_CAMPUS_COLLAGE", "layout_family": "study_diary_collage",
            "image_language": "라벤더 모눈 위 비대칭 포스트잇·줄 노트·흑백 스케치·테이프, 손글씨 체크와 여백 메모"},
}
MOTION_PLAN = {
    "choko": "장면 고정, 대화 메모 줄이 아래에서 차례로 올라옴 → 마지막 갈색 걸이 팔로우 간판",
    "silver": "질문 장면 1.2초 → 확인 지점 하나씩(방금 나온 줄 강조) → 완성 → 초록 팔로우 단추",
    "mom": "포스트잇 질문 1.2초 → 노트 줄 하나씩 체크 → 여백 메모 → 보라 종이띠 팔로우",
}
