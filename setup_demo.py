"""Initialize once. Use the existing local checkpoints on successive starts."""

import os, shutil
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
data = Path("data")
data.mkdir(exist_ok=True)
if not (data / "paysim.csv").exists():
    shutil.copy("samples/paysim.csv", data)
if (data / "smol/config.json").exists():
    os.environ.setdefault("LOCAL_MODEL", str((data / "smol").resolve()))


def init():
    # Restore the released classifier and indexes without replacing local training.
    for src in [
        *Path("checkpoints").glob("*"),
        *Path("docs").glob("*.npy"),
        Path("docs/bank_metrics.json"),
    ]:
        if src.is_file() and not (data / src.name).exists():
            shutil.copy(src, data)
    if not (data / "report.json").exists() and Path("docs/report.json").exists():
        shutil.copy("docs/report.json", data)
    if not all(
        (data / x).exists()
        for x in ("bank_metrics.json", "MiniLM.joblib", "TF-IDF.joblib")
    ):
        import banking

        banking.download()
        banking.prepare()
        banking.fit()
    if not all(
        (data / (x + ext)).exists()
        for x in ("FinAgent demo", "Stripe")
        for ext in (".index", ".json")
    ):
        import build_vector_store

        build_vector_store.build()
    from store import Session, Ticket, select
    from seed_database import seed

    seed()
    with Session() as s:
        empty = s.scalar(select(Ticket.id).limit(1)) is None
    if empty:
        print(
            "Preparing seven demo cases. First startup may download MiniLM and SmolLM2. Please wait...",
            flush=True,
        )
        from benchmark import evaluate

        evaluate(True)


if __name__ == "__main__":
    init()
