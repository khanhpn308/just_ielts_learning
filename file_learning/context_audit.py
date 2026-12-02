"""Record local exact-path route overhead with a labeled token estimate."""

import json
from math import ceil

from file_learning.routing import ROOT, plan, recognize

SCENARIOS = (
    ("Học từ vựng", {}),
    ("Học chủ đề Environment", {"topic": "environment_and_climate"}),
    ("Hôm nay học gì?", {}),
    ("Hôm nay ôn gì?", {}),
    ("Luyện Reading", {}),
    ("Chấm bài Writing", {"skill": "writing", "submitted_ids": ["essay"]}),
    ("Xem lỗi sai", {}),
    ("Xem tiến độ", {}),
    ("Lưu kết quả buổi học", {}),
    ("Tiếp tục học", {}),
    ("Cập nhật học liệu", {}),
)


def audit():
    for text, kwargs in SCENARIOS:
        intents = recognize(text)
        planned = plan(intents, **kwargs)
        observed = {}
        for category in ("instructions", "learning", "answers"):
            observed[category] = [
                {"path": path, "local_bytes": len(raw), "estimated_tokens": ceil(len(raw.decode()) / 4)}
                for path in planned[category] if (raw := (ROOT / path).read_bytes())
            ]
        yield {"learner_request": text, "intents": intents, "local_files": observed,
               "planned_private_paths": planned["state"], "project_metrics": None}


if __name__ == "__main__":
    print(json.dumps(list(audit()), ensure_ascii=False, indent=2))
