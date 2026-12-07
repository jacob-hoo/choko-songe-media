"""새 양식으로 실제 mp4를 끝까지 만들어 보는 시험(게시·예약·커밋 없음). 출력은 지정 폴더에만.

사용: tools/.venv/bin/python tools/styles/video_test.py <출력폴더> <topic_id> [...]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import make_cards  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
topics = {t["id"]: t for t in json.loads((make_cards.ROOT / "topics.json").read_text(encoding="utf-8"))}
for tid in sys.argv[2:]:
    t = dict(topics[tid])
    t["id"] = "styletest-" + tid  # 기존 원본 파일 이름과 겹치지 않게
    png = out / f"{t['id']}.png"
    make_cards.render(t).save(png)
    make_cards.to_video(png, out / f"{t['id']}.mp4", t.get("brand", "choko"), tid, t)
    print("ok", out / f"{t['id']}.mp4")
