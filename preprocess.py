import csv, json
from pathlib import Path
from sklearn.model_selection import GroupShuffleSplit


def prepare():
    rows = []
    with open("data/complaints.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            issue = " ".join((row["Issue"] or "", row.get("Sub-issue") or "")).strip()
            narrative = (row.get("Consumer complaint narrative") or "").strip()
            product = (row["Product"] or "").strip()
            if issue and product:
                rows.append((narrative or issue, product, issue, bool(narrative)))
    groups = [r[0].casefold() for r in rows]
    if len(set(groups)) < 5:
        raise ValueError("Provide at least five distinct issues or narratives")
    train, test = next(
        GroupShuffleSplit(n_splits=1, random_state=17, test_size=0.2).split(
            rows, groups=groups
        )
    )
    parts = {"train": [rows[i] for i in train], "test": [rows[i] for i in test]}
    Path("data/split.json").write_text(json.dumps(parts), encoding="utf8")
    print(len(train), "train", len(test), "test", sum(r[3] for r in rows), "narratives")


if __name__ == "__main__":
    prepare()
