"""Banking77 model registry, calibrated soft voting and held-out reporting."""

import json
from pathlib import Path
import joblib
import numpy as np
from scipy.special import softmax
from scipy.optimize import minimize, minimize_scalar
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
)

BASE = ("MiniLM", "TF-IDF")
HUB = {
    "deberta-base": "microsoft/deberta-v3-base",
    "deberta-large": "microsoft/deberta-v3-large",
    "roberta": "FacebookAI/roberta-base",
    "distilbert": "distilbert/distilbert-base-uncased",
}
MODELS = (*BASE, *HUB, "setfit")
ROOT = Path("data/experiments")


def dataset():
    p = Path("data/bank.json")
    return json.loads((p if p.exists() else Path("checkpoints/bank.json")).read_text())


def labels_for(rows):
    labels = sorted(set(y for _, y in rows))
    if len(labels) != 77:
        raise ValueError("Expected 77 training intents")
    return labels


def load_predictor(name, labels, encoder=None, device="cpu", batch=32):
    if name not in MODELS:
        raise ValueError(f"Unknown model {name}")
    if name in BASE:
        p = Path("data") / (name + ".joblib")
        vec, clf = joblib.load(p if p.exists() else Path("checkpoints") / p.name)
        if list(clf.classes_) != labels:
            raise ValueError("Incompatible class order")
        if vec is None and encoder is None:
            from banking import embedder

            encoder = embedder()

        def predict(texts):
            features = (
                vec.transform(texts)
                if vec is not None
                else encoder.encode(texts, batch_size=batch, normalize_embeddings=True)
            )
            return clf.predict_proba(features)

        return predict
    folder = ROOT / name
    if not (folder / "metrics.json").exists():
        raise FileNotFoundError(f"Train or import {name} first")
    if json.loads((folder / "labels.json").read_text()) != labels:
        raise ValueError("Incompatible labels")
    if name == "setfit":
        from sentence_transformers import SentenceTransformer

        enc = SentenceTransformer(str(folder / "encoder"), device=device)
        clf = joblib.load(folder / "head.joblib")
        if list(clf.classes_) != labels:
            raise ValueError("SetFit head class mismatch")
        return lambda texts: clf.predict_proba(
            enc.encode(texts, batch_size=batch, normalize_embeddings=True)
        )
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(
        folder, local_files_only=True, use_fast=not name.startswith("deberta")
    )
    model = (
        AutoModelForSequenceClassification.from_pretrained(
            folder, local_files_only=True
        )
        .to(device)
        .eval()
    )
    if [model.config.id2label[i] for i in range(len(labels))] != labels:
        raise ValueError("Classifier label mismatch")

    @torch.inference_mode()
    def predict(texts):
        probs = []
        for i in range(0, len(texts), batch):
            x = tok(
                texts[i : i + batch],
                truncation=True,
                padding=True,
                max_length=128,
                return_tensors="pt",
                return_token_type_ids=False,
            ).to(device)
            probs.append(model(**x).logits.float().softmax(-1).cpu().numpy())
        return np.concatenate(probs)

    return predict


def calibrate(probs, temp):
    return softmax(np.log(np.clip(probs, 1e-15, 1)) / temp, axis=1)


def fit_vote(predictions, y):
    # All probabilities and targets passed here come from validation only.
    idx = np.arange(len(y)), y

    def loss(p):
        return -np.log(np.maximum(p, 1e-15)).mean()

    temps = []
    scores = []
    for p in predictions:
        t = minimize_scalar(
            lambda t: loss(calibrate(p, t)[idx]), bounds=(0.1, 5), method="bounded"
        ).x
        temps.append(float(t))
        scores.append(calibrate(p, t)[idx])
    a = np.array(scores)
    n = len(scores)
    result = minimize(
        lambda w: loss(w @ a),
        np.full(n, 1 / n),
        bounds=[(0, 1)] * n,
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
        method="SLSQP",
    )
    if not result.success:
        raise RuntimeError(result.message)
    return dict(temperatures=temps, weights=(result.x / result.x.sum()).tolist())


def vote(predictions, config):
    return sum(
        w * calibrate(p, t)
        for w, p, t in zip(
            config["weights"], predictions, config["temperatures"], strict=True
        )
    )


def settings():
    local = ROOT / "ensemble" / "vote.json"
    return json.loads(
        (local if local.exists() else Path("checkpoints/vote.json")).read_text()
    )


def active(name, labels, encoder):
    if name != "ensemble":
        return load_predictor(name, labels, encoder)
    cfg = settings()
    if cfg["labels"] != labels:
        raise ValueError("Vote labels do not match")
    predictors = [load_predictor(m, labels, encoder) for m in cfg["members"]]
    return lambda texts: vote([f(texts) for f in predictors], cfg)


def measure(y, p, folder, split):
    pred = p.argmax(1)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y, pred, average="macro", zero_division=0
    )
    np.save(
        folder / (split + ".npy"),
        confusion_matrix(y, pred, labels=np.arange(p.shape[1])),
    )
    return dict(
        accuracy=float(accuracy_score(y, pred)),
        precision=float(precision),
        recall=float(recall),
        macro_f1=float(f1),
        count=len(y),
    )


def report(folder, labels, targets, outputs):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "labels.json").write_text(json.dumps(labels))
    metrics = {
        split: measure(targets[split], outputs[split], folder, split)
        for split in ("validation", "test")
    }
    (folder / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(metrics, flush=True)


def ensemble(members, device="cpu", batch=32):
    if len(set(members)) != len(members) or len(members) < 2:
        raise ValueError("Choose at least two distinct classifiers")
    ds = dataset()
    labels = labels_for(ds["train"])
    splits = ("validation", "test")
    targets = {s: np.array([labels.index(y) for _, y in ds[s]]) for s in splits}
    outputs = {s: [] for s in splits}
    for name in members:
        print("Scoring", name, flush=True)
        predictor = load_predictor(name, labels, device=device, batch=batch)
        for s in splits:
            outputs[s].append(predictor([t for t, _ in ds[s]]))
        del predictor
    cfg = dict(
        members=members,
        labels=labels,
        **fit_vote(outputs["validation"], targets["validation"]),
    )
    folder = ROOT / "ensemble"
    report(folder, labels, targets, {s: vote(outputs[s], cfg) for s in splits})
    (folder / "vote.json").write_text(json.dumps(cfg, indent=2))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("members", nargs="+", choices=MODELS)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--batch", type=int, default=32)
    ensemble(**vars(parser.parse_args()))
