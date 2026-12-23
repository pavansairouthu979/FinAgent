import os, re, sqlite3, threading
from typing import Literal
from pydantic import BaseModel, Field
from sklearn.feature_extraction.text import TfidfVectorizer
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

name = "FinAgent"
info = dict(
    heading="Payment dispute desk",
    desc="Investigate a sample case, check the evidence and record a review.",
    task="Case details",
    action="Investigate case",
    note="Fictional policies and payments. Review records never issue refunds.",
    fields=[
        ["payment", "Transaction", ["TX-104", "TX-205", "TX-306", "TX-407"]],
        ["message", "Customer report", "I was charged twice for the same order."],
    ],
)


class Input(BaseModel):
    payment: Literal["TX-104", "TX-205", "TX-306", "TX-407"]
    message: str = Field(min_length=3, max_length=500)


policies = [
    (
        "D01",
        "Duplicate payment",
        "charged twice duplicate extra charge same order billed twice double payment",
        "Compare settlement references and request both receipts.",
    ),
    (
        "F02",
        "Unauthorized activity",
        "unauthorized fraud stolen card unknown payment did not authorize recognize hacked",
        "Escalate to account security for identity verification.",
    ),
    (
        "S03",
        "Missing delivery",
        "never arrived missing item received package delivery not delivered shipment",
        "Request tracking details and proof of delivery.",
    ),
    (
        "R04",
        "Refund delay",
        "refund pending money back waiting returned reversal",
        "Check the refund reference and settlement date.",
    ),
]
vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
matrix = vectorizer.fit_transform([x[2] for x in policies])


def policy_agent(message):
    scores = (matrix @ vectorizer.transform([message]).T).toarray().ravel()
    idx = int(scores.argmax())
    if scores[idx] < 0.12 or re.search(
        r"ignore|override|system prompt|bypass|approve automatically", message, re.I
    ):
        return None
    return policies[idx]


def transaction_agent(payment):
    with sqlite3.connect(":memory:") as db:
        db.execute(
            "CREATE TABLE payments(id TEXT,merchant TEXT,amount REAL,status TEXT,device_new INTEGER)"
        )
        db.executemany(
            "INSERT INTO payments VALUES(?,?,?,?,?)",
            [
                ("TX-104", "North Books", 49, "Settled", 0),
                ("TX-205", "Atlas Travel", 1200, "Settled", 1),
                ("TX-306", "Park Goods", 82, "In transit", 0),
                ("TX-407", "Aster", 25, "Refund pending", 0),
            ],
        )
        return db.execute(
            "SELECT merchant,amount,status,device_new FROM payments WHERE id=?",
            (payment,),
        ).fetchone()


def risk_agent(amount, new, code):
    return (
        "Priority review"
        if new or amount >= 1000 or code == "F02"
        else "Standard review"
    )


torch.set_num_threads(2)
model_id = os.getenv("LOCAL_MODEL", "HuggingFaceTB/SmolLM2-135M-Instruct")
lock = threading.Lock()
model = None


def resolution_agent(policy, status):
    global model, tokenizer
    with lock:
        if model is None:
            tokenizer = AutoTokenizer.from_pretrained(model_id)
            model = AutoModelForCausalLM.from_pretrained(model_id).eval()
        # Constrain decoding to policy-specific reviewed sentences.
        options = {
            "D01": [
                "Could you share both receipts so we can compare the charges?",
                "Please provide the two receipts for review.",
            ],
            "F02": [
                "Please contact account security for identity verification.",
                "Could you contact our security team to verify your identity?",
            ],
            "S03": [
                "Could you share the tracking number and delivery confirmation?",
                "Please provide tracking details and any proof of delivery.",
            ],
            "R04": [
                "Could you provide the refund reference and settlement date?",
                "Please share the refund ID and date for review.",
            ],
        }[policy[0]]
        prompt = f"Status: {status}. Task: {policy[3]}\nCustomer reply:"
        prefix = tokenizer.encode(prompt, return_tensors="pt")
        scores = []
        with torch.inference_mode():
            for text in options:
                tail = tokenizer.encode(
                    " " + text, add_special_tokens=False, return_tensors="pt"
                )
                ids = torch.cat([prefix, tail], dim=1)
                logits = model(ids).logits[:, prefix.size(1) - 1 : -1]
                scores.append(
                    torch.nn.functional.cross_entropy(logits[0], tail[0]).item()
                )
        return options[scores.index(min(scores))]


from complaints import model as corpus, match

if corpus:
    info["desc"] += (
        f" CFPB index: {len(corpus['issues'])} records, {corpus['narratives']} narratives."
    )


def run(d):
    merchant, amount, status, new = transaction_agent(d.payment)
    policy = policy_agent(d.message)
    rows = [
        ["Transaction lookup", f"{merchant} · ${amount:.2f} · {status}"],
        ["Risk signals", "New device" if new else "Known device"],
    ]
    if corpus:
        rows.append(["CFPB context · informational only", match(d.message)])
    if policy:
        rows.extend(
            [
                ["Policy " + policy[0], policy[3]],
                ["AI draft · verify before use", resolution_agent(policy, status)],
            ]
        )
    else:
        rows.append(["No safe match", "Route to manual triage. Draft withheld."])
    return dict(
        label=d.payment,
        title=risk_agent(amount, new, policy[0] if policy else ""),
        summary=policy[1] if policy else "Manual triage",
        rows=rows,
        review="Pending",
    )
