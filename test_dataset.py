import json
from preprocess import prepare


def test_groups(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "data"
    folder.mkdir()
    rows = ["Product,Issue,Consumer complaint narrative"]
    for i in range(20):
        rows.extend([f"Card,Payment {i},", f"Loan,Other,Payment {i}"])
    (folder / "complaints.csv").write_text("\n".join(rows))
    prepare()
    data = json.loads((folder / "split.json").read_text())
    train, test = ({row[0] for row in data[k]} for k in ("train", "test"))
    assert not train & test
    assert len(train | test) == 20
