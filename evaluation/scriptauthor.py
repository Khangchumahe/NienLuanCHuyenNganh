import json

# 23 ID diễn đạt lại từ v3 chuyển sang dev_v5
DEV_V5_IDS = {
    "heldout-001", "heldout-002", "heldout-003", "heldout-004", "heldout-005",
    "heldout-009", "heldout-010", "heldout-011", "heldout-013", "heldout-016",
    "heldout-017", "heldout-018", "heldout-019", "heldout-020", "heldout-021",
    "heldout-024", "heldout-026", "heldout-030", "heldout-031", "heldout-033",
    "heldout-036", "heldout-040", "heldout-042"
}

AUTHOR_MAP = {
    "member_1": "Khang",
    "member_2": "Thịnh",
    "member_3": "Phương",
    "member_4": "Khang"
}

with open("data/heldout_set_v1.jsonl", "r", encoding="utf-8") as f:
    all_rows = [json.loads(line) for line in f if line.strip()]

dev_rows, base_heldout = [], []
for r in all_rows:
    r["author"] = AUTHOR_MAP.get(r["author"], r["author"])
    if r["id"] in DEV_V5_IDS:
        dev_rows.append(r)
    else:
        base_heldout.append(r)

with open("data/dev_v5.jsonl", "w", encoding="utf-8") as f:
    for r in dev_rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

with open("data/heldout_base.jsonl", "w", encoding="utf-8") as f:
    for r in base_heldout:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Đã tách: {len(dev_rows)} câu vào data/dev_v5.jsonl | {len(base_heldout)} câu nền vào data/heldout_base.jsonl")