import joblib, json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


def train():
    parts = json.loads(Path("data/split.json").read_text(encoding="utf8"))
    text, y, issues, flags = zip(*parts["train"])
    encoder = TfidfVectorizer(ngram_range=(1, 2), max_features=40000, sublinear_tf=True)
    vectors = encoder.fit_transform(text)
    clf = LogisticRegression(
        class_weight="balanced", max_iter=500, solver="lbfgs", random_state=17
    ).fit(vectors, y)
    checkpoint = dict(
        encoder=encoder,
        vectors=vectors,
        clf=clf,
        issues=issues,
        products=y,
        narratives=sum(flags),
        test=parts["test"],
    )
    joblib.dump(checkpoint, "data/model.tmp")
    Path("data/model.tmp").replace("data/model.joblib")
    print("Saved classifier and retrieval index")


if __name__ == "__main__":
    train()
