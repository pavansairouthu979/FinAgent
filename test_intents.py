import numpy as np
import intent_models as im


def test_weights_and_order():
    a = np.array([[0.8, 0.2], [0.1, 0.9]])
    config = im.fit_vote([a, 1 - a], np.array([0, 1]))
    assert np.isclose(sum(config["weights"]), 1)
    p = im.vote([a, 1 - a], config)
    assert list(p.argmax(1)) == [0, 1]
    assert np.allclose(p.sum(1), 1)


def test_local_model_roundtrip(tmp_path, monkeypatch):
    # Exercise both training paths without downloading or scoring a production model.
    from transformers import DistilBertTokenizerFast, DistilBertConfig, DistilBertModel
    from train_intents import train
    import torch

    torch.set_num_threads(1)
    monkeypatch.setattr(im, "ROOT", tmp_path)
    source = tmp_path / "tiny"
    source.mkdir()
    vocab = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "pay", "bank"] + [
        str(i) for i in range(77)
    ]
    (source / "vocab.txt").write_text("\n".join(vocab))
    DistilBertTokenizerFast(
        vocab_file=str(source / "vocab.txt"), model_max_length=128
    ).save_pretrained(source)
    DistilBertModel(
        DistilBertConfig(
            vocab_size=len(vocab), dim=16, hidden_dim=24, n_layers=1, n_heads=2
        )
    ).save_pretrained(source)
    rows = [(f"{v} {i}", str(i)) for i in range(77) for v in ("bank", "pay")]
    ds = {
        "train": rows,
        "validation": [(f"bank pay {i}", str(i)) for i in range(77)],
        "test": [(f"pay bank {i}", str(i)) for i in range(77)],
    }
    for name in ("distilbert", "setfit"):
        train(
            name,
            ds,
            tmp_path / name,
            epochs=1,
            batch=32,
            device="cpu",
            source=str(source),
        )
        f = im.load_predictor(name, im.labels_for(rows))
        probs = f(["pay 1"])
        assert probs.shape == (1, 77) and np.isclose(probs.sum(), 1)
