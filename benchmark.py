"""Seven authored workflow checks, separate from Banking77."""

from seed_database import *
from investigation import run, retrieve
from receipt import read
import fitz

cases = [
    (
        2,
        "I was charged twice for one order",
        "Duplicate charge",
        "Pending human approval",
    ),
    (3, "My payment failed but I was debited", "Failed payment", "Open"),
    (4, "My refund has not arrived", "Refund delay", "Open"),
    (5, "Someone used my card without permission", "Unauthorized", "Escalated"),
    (6, "My order never arrived", "Missing delivery", "Awaiting customer information"),
    (7, "The receipt amount is wrong", "Receipt conflict", "Escalated"),
    (1, "Something looks strange", "Other", "Escalated"),
]


def pdf(p):
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (60, 80),
        f"Transaction ID: {p.id}\nMerchant: {p.merchant}\nAmount: 99.00\nDate: {p.date[:10]}\nStatus: {p.status}",
    )
    return doc.tobytes()


def evaluate(populate=False):
    seed()
    with Session() as s:
        u = s.scalar(select(User).where(User.email == "customer@demo.test"))
        results = []
        for i, msg, label, expected in cases:
            p = s.get(Payment, f"TX-{u.id:02}-{i:03}")
            checks = {}
            if i == 7:
                raw = pdf(p)
                Path("data/mismatch.pdf").write_bytes(raw)
                checks = read(raw, "application/pdf", p)
            ev = run(u.id, p.id, msg, checks)
            print(i, ev["intent"], ev["category"], ev["status"], ev["mode"], flush=True)
            found = retrieve(msg)
            hits = sum(h["section"] == label for h in found)
            claims = [
                p.id,
                p.merchant,
                f"₹{p.amount / 100:,.2f}",
                "Payment status: " + p.status + ".",
                "Refund status: " + p.refund + ".",
            ]
            results.append(
                dict(
                    label=label,
                    category=ev["category"],
                    recall_at_2=hits,
                    precision_at_2=hits / 2,
                    citation=int(ev["policy"].get("section") == label),
                    grounded=sum(c in ev["response"] for c in claims) / 5,
                    seconds=ev["latency"],
                    tool=int(
                        ev["payment"]["id"] == p.id and "Retrieve policy" in ev["trace"]
                    ),
                    task=int(ev["status"] == expected and label == ev["category"]),
                    escalation=int(
                        (ev["status"] == "Escalated") == (expected == "Escalated")
                    ),
                )
            )
            if populate and not s.scalar(
                select(Ticket).where(Ticket.uid == u.id, Ticket.description == msg)
            ):
                t = Ticket(
                    uid=u.id,
                    payment=p.id,
                    description=msg,
                    priority=ev["priority"],
                    category=ev["category"],
                    evidence=ev,
                    status=ev["status"],
                    created=(
                        datetime.now(timezone.utc) - timedelta(days=i % 5)
                    ).isoformat(),
                )
                s.add(t)
                s.flush()
                for k, v in [
                    ("Customer", msg),
                    ("FinAgent", ev["response"]),
                    (t.status, ev["action"]),
                ]:
                    s.add(Event(uid=u.id, kind=k, body=v, ticket=t.id, at=t.created))
        stats = {
            k: sum(row[k] for row in results) / len(results)
            for k in list(results[0])[2:]
        }
        stats["unsupported_fields"] = 1 - stats["grounded"]
        Path("data/workflow.json").write_text(
            json.dumps(dict(metrics=stats, cases=results), indent=2)
        )
        print(stats)
        s.commit()


if __name__ == "__main__":
    import sys

    evaluate("--seed" in sys.argv)
