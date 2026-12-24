"""Optional local FraudGraph checkpoint. Only use with matching PaySim rows."""

import csv, os, itertools, joblib, numpy as np, torch
from functools import lru_cache
from torch import nn


@lru_cache
def network():
    _, state, *_ = joblib.load(os.environ["FRAUDGRAPH_MODEL"])
    model = nn.Sequential(nn.Linear(16, 32), nn.ReLU(), nn.Linear(32, 1))
    model.load_state_dict(state)
    return model.eval()


def score(pid):
    i = int(pid.split("-")[-1])
    with open("data/paysim.csv") as f:
        rows = list(itertools.islice(csv.DictReader(f), i + 1))

    def features(r):
        a, b = float(r["amount"]), float(r["oldbalanceOrg"])
        return [np.log1p(a), np.log1p(b), float(abs(a - b) < 0.01)] + [
            float(r["type"] == k)
            for k in ["TRANSFER", "CASH_OUT", "PAYMENT", "CASH_IN", "DEBIT"]
        ]

    x = features(rows[i])
    prev = [features(r) for r in rows[:i] if r["nameDest"] == rows[i]["nameDest"]][-5:]
    return {
        "score": float(
            network()(
                torch.tensor(
                    x + (np.mean(prev, axis=0).tolist() if prev else [0] * 8),
                    dtype=torch.float32,
                )
            )
            .sigmoid()
            .item()
        )
    }
