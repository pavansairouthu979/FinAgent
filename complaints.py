import joblib
from pathlib import Path

model = joblib.load("data/model.joblib") if Path("data/model.joblib").exists() else None


def match(text):
    q = model["encoder"].transform([text])
    if not q.nnz:
        return "No matching terms"
    sims = (model["vectors"] @ q.T).toarray().ravel()
    i = int(sims.argmax())
    return f"Predicted product: {model['clf'].predict(q)[0]} · nearest issue: {model['issues'][i]} · cosine {sims[i]:.2f}"
