"""Reproducible intent comparison on Banking77, separate from CFPB."""

import csv, json, joblib, numpy as np, re, sys
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
)
from collections import Counter

D = Path("data")
D.mkdir(exist_ok=True)


def download():
    import requests

    for part in ["train", "test"]:
        path = D / (part + ".csv")
        if not path.exists():
            r = requests.get(
                "https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/banking_data/"
                + path.name,
                timeout=120,
            )
            r.raise_for_status()
            path.write_bytes(r.content)


def clean(s):
    return " ".join(re.findall(r"\w+", s.casefold()))


def prepare():
    seen = set()

    def read(part):
        rows = []
        for row in csv.DictReader(open(D / (part + ".csv"), encoding="utf8")):
            k = clean(row["text"])
            if k and row["category"] and k not in seen:
                rows.append([row["text"], row["category"]])
                seen.add(k)
        return rows

    test = read("test")
    rows = read("train")
    train, val = train_test_split(
        rows, stratify=[i[1] for i in rows], test_size=0.15, random_state=17
    )
    sets = dict(train=train, validation=val, test=test)
    assert len(set(r[1] for r in train)) == 77
    (D / "bank.json").write_text(json.dumps(sets))
    print({k: len(v) for k, v in sets.items()}, flush=True)


def embedder():
    from sentence_transformers import SentenceTransformer
    import torch

    torch.set_num_threads(2)
    return SentenceTransformer(
        "data/mini"
        if (D / "mini/model.safetensors").exists()
        else "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
    )


def fit():
    sets = json.loads((D / "bank.json").read_text())
    rows = sum(sets.values(), [])
    texts, y = map(list, zip(*rows))
    n = len(sets["train"])
    m = n + len(sets["validation"])
    metrics = {}
    for kind in ["TF-IDF", "MiniLM"]:
        if kind == "TF-IDF":
            vector = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
            vector.fit(texts[:n])
            X = vector.transform(texts)
        else:
            vector = None
            encoder = embedder()
            X = encoder.encode(
                texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False
            )
        clf = LogisticRegression(C=10, max_iter=400, random_state=17).fit(X[:n], y[:n])
        metrics[kind] = {}
        for split, idx in [("validation", slice(n, m)), ("test", slice(m, None))]:
            pred = clf.predict(X[idx])
            truth = y[idx]
            p, r, f, _ = precision_recall_fscore_support(
                truth, pred, average="macro", zero_division=0
            )
            metrics[kind][split] = dict(
                accuracy=accuracy_score(truth, pred),
                precision=p,
                recall=r,
                macro_f1=f,
                count=len(pred),
            )
            np.save(
                D / f"{kind}-{split}.npy",
                confusion_matrix(truth, pred, labels=clf.classes_),
            )
        print(kind, metrics[kind], flush=True)
        joblib.dump((vector, clf), D / (kind + ".joblib"))
        (D / "bank_metrics.json").write_text(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    download()
    prepare()
    fit()
