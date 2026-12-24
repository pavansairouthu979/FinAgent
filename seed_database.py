from store import *
from datetime import timedelta
from pathlib import Path
import csv, itertools


def payments(s, u):
    records = [
        ("North Books", 2000, "Successful", "None"),
        ("North Books", 2000, "Successful", "None"),
        ("Metro Rail", 650, "Failed", "Not started"),
        ("Aster Home", 1450, "Successful", "Pending"),
        ("Orbit Tech", 8750, "Successful", "None"),
        ("Paper Lane", 980, "Successful", "None"),
        ("City Foods", 440, "Pending", "None"),
        ("Blue Cab", 760, "Reversed", "Reversed"),
        ("East Mart", 300, "Refunded", "Refunded"),
        ("Lake Travel", 1500, "Under investigation", "None"),
    ]
    for i, (merchant, amount, status, refund) in enumerate(records, 1):
        s.add(
            Payment(
                id=f"TX-{u.id:02}-{i:03}",
                uid=u.id,
                merchant=merchant,
                receiver=f"M-{merchant[:3]}",
                amount=amount * 100,
                method="Card",
                date=(
                    datetime.now(timezone.utc) - timedelta(days=i // 2, hours=i)
                ).isoformat(timespec="seconds"),
                status=status,
                refund=refund,
                order=f"ORD-{u.id}-{max(2, i)}",
                reference=f"STL-{u.id}-{i}",
                debit=int(i not in [7, 8, 9]),
                source="Demo",
            )
        )
    path = Path("data/paysim.csv")
    if path.exists():
        with path.open() as f:
            for i, r in enumerate(itertools.islice(csv.DictReader(f), 12)):
                s.add(
                    Payment(
                        id=f"PS-{u.id:02}-{i:03}",
                        uid=u.id,
                        merchant="PaySim " + r["type"],
                        receiver=r["nameDest"],
                        amount=round(float(r["amount"]) * 100),
                        method=r["type"],
                        date=(
                            datetime.now(timezone.utc) - timedelta(days=10 + i)
                        ).isoformat(timespec="seconds"),
                        status="Successful",
                        refund="None",
                        order=f"PS-{i}",
                        reference=f"PS-{u.id}-{i}",
                        debit=1,
                        source="PaySim sample",
                    )
                )


def seed():
    Base.metadata.create_all(engine)
    with Session.begin() as s:
        for role, name in [
            ("customer", "Asha Rao"),
            ("analyst", "Dev Shah"),
            ("admin", "Mira Das"),
        ]:
            email = role + "@demo.test"
            if s.scalar(select(User).where(User.email == email)):
                continue
            u = User(
                name=name,
                role=role,
                email=email,
                pw=hashpw(os.getenv("DEMO_PASSWORD", "Harbor!2026Demo")),
            )
            s.add(u)
            s.flush()
            if role == "customer":
                payments(s, u)


if __name__ == "__main__":
    seed()
