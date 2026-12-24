"""Optional GPU training. Each model uses the same deduplicated Banking77 split."""

import argparse, random, json
from collections import defaultdict
import numpy as np
import torch
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader
from intent_models import ROOT, HUB, dataset, labels_for, report, joblib


def train(name, ds, folder, epochs=4, batch=16, lr=2e-5, device="cuda", source=None):
    if device.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError("Enable a Kaggle GPU or explicitly pass --device cpu")
    if folder.exists() and any(folder.iterdir()):
        raise FileExistsError(f"Move the existing {folder} before retraining")
    random.seed(17)
    np.random.seed(17)
    torch.manual_seed(17)
    folder.mkdir(parents=True, exist_ok=True)
    labels = labels_for(ds["train"])
    y = {
        s: np.array([labels.index(label) for _, label in rows])
        for s, rows in ds.items()
    }
    texts = {s: [t for t, _ in rows] for s, rows in ds.items()}
    is_pair = name == "setfit"
    if is_pair:
        # SetFit method: balanced similar/dissimilar pairs, then a linear head.
        from sentence_transformers import SentenceTransformer, losses
        from sklearn.linear_model import LogisticRegression

        model = SentenceTransformer(
            source or "sentence-transformers/all-MiniLM-L6-v2", device=device
        )
        model.max_seq_length = 128
        criterion = losses.CosineSimilarityLoss(model)
        groups = defaultdict(list)
        for t, label in ds["train"]:
            groups[label].append(t)
        pairs = []
        for t, label in ds["train"]:
            other = random.choice([l for l in labels if l != label])
            positives = [v for v in groups[label] if v != t]
            if positives:
                pairs.extend(
                    [
                        (t, random.choice(positives), 1.0),
                        (t, random.choice(groups[other]), 0.0),
                    ]
                )
        if not pairs:
            raise ValueError("SetFit needs repeated classes")
        loader = DataLoader(pairs, batch_size=batch, shuffle=True)

        def loss_for(item):
            a, b, target = item
            inputs = [
                {k: v.to(device) for k, v in model.tokenize(list(x)).items()}
                for x in (a, b)
            ]
            return criterion(inputs, target.float().to(device))

        def features(split):
            return model.encode(
                texts[split], batch_size=batch, normalize_embeddings=True
            )

        def predict(split):
            return head.predict_proba(features(split))
    else:
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        repo = source or HUB[name]
        tokenizer = AutoTokenizer.from_pretrained(
            repo, use_fast=not name.startswith("deberta")
        )
        model = AutoModelForSequenceClassification.from_pretrained(
            repo,
            num_labels=len(labels),
            id2label=dict(enumerate(labels)),
            label2id={l: i for i, l in enumerate(labels)},
        ).to(device)
        if name == "deberta-large":
            model.gradient_checkpointing_enable()
        loader = DataLoader(
            list(zip(texts["train"], y["train"])), batch_size=batch, shuffle=True
        )

        def encode(rows):
            return tokenizer(
                list(rows),
                padding=True,
                truncation=True,
                max_length=128,
                return_tensors="pt",
                return_token_type_ids=False,
            ).to(device)

        def loss_for(item):
            rows, target = item
            return model(**encode(rows), labels=target.long().to(device)).loss

        @torch.inference_mode()
        def predict(split):
            rows = texts[split]
            return np.concatenate(
                [
                    model(**encode(rows[i : i + batch]))
                    .logits.float()
                    .softmax(-1)
                    .cpu()
                    .numpy()
                    for i in range(0, len(rows), batch)
                ]
            )

    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    amp = device.startswith("cuda")
    scaler = torch.amp.GradScaler("cuda", enabled=amp)
    history = []
    best = -1
    for epoch in range(1, epochs + 1):
        model.train()
        for item in loader:
            opt.zero_grad(set_to_none=True)
            with torch.autocast("cuda", enabled=amp):
                loss = loss_for(item)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt)
            scaler.update()
        model.eval()
        if is_pair:
            head = LogisticRegression(C=10, max_iter=500, random_state=17).fit(
                features("train"), [r[1] for r in ds["train"]]
            )
        val = predict("validation")
        score = f1_score(
            y["validation"], val.argmax(1), average="macro", zero_division=0
        )
        acc = float((val.argmax(1) == y["validation"]).mean())
        history.append(dict(epoch=epoch, accuracy=acc, macro_f1=float(score)))
        (folder / "history.json").write_text(json.dumps(history, indent=2))
        print(
            f"{name} epoch {epoch}: validation accuracy {acc:.2%}, macro F1 {score:.4f}",
            flush=True,
        )
        if score > best:
            best = score
            best_epoch = epoch
            best_val = val
            if is_pair:
                model.save(str(folder / "encoder"))
                joblib.dump(head, folder / "head.joblib")
            else:
                tokenizer.save_pretrained(folder)
                model.save_pretrained(folder, safe_serialization=True)
        elif epoch - best_epoch >= 2:
            break
    # Free optimizer memory before loading the winning checkpoint for a single test pass.
    del opt, loss
    if is_pair:
        del criterion, model
        model = SentenceTransformer(str(folder / "encoder"), device=device)
        head = joblib.load(folder / "head.joblib")
    else:
        del model
        model = AutoModelForSequenceClassification.from_pretrained(folder).to(device)
    model.eval()
    report(folder, labels, y, {"validation": best_val, "test": predict("test")})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("model", choices=[*HUB, "setfit"])
    p.add_argument("--device", default="cuda")
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--lr", type=float, default=2e-5)
    args = p.parse_args()
    if min(args.epochs, args.batch, args.lr) <= 0:
        p.error("Training parameters must be positive")
    train(
        args.model,
        dataset(),
        ROOT / args.model,
        args.epochs,
        args.batch,
        args.lr,
        args.device,
    )
