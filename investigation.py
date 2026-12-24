from store import Session, Payment, select, dictionary
from typing import TypedDict
import os, re, json, time, joblib, threading
from functools import lru_cache
from banking import D, embedder
from build_vector_store import RULES
from langgraph.graph import StateGraph, START, END
from langchain_core.tools import tool
import faiss
from pydantic import BaseModel
from concurrent.futures import ThreadPoolExecutor

faiss.omp_set_num_threads(1)
lock = threading.Lock()


@lru_cache
def ai():
    metrics = json.loads((D / "bank_metrics.json").read_text())
    name = max(metrics, key=lambda k: metrics[k]["validation"]["macro_f1"])
    vector, clf = joblib.load(D / (name + ".joblib"))
    return embedder(), vector, clf, name


@lru_cache
def corpus(provider):
    return json.loads((D / (provider + ".json")).read_text()), faiss.read_index(
        str(D / (provider + ".index"))
    )


def retrieve(query, provider="FinAgent demo", k=2):
    docs, index = corpus(provider)
    scores, ids = index.search(ai()[0].encode([query], normalize_embeddings=True), k)
    return [
        dict(docs[i], score=round(float(s), 3))
        for s, i in zip(scores[0], ids[0])
        if i >= 0 and s >= 0.26
    ]


@tool
def lookup(uid: int, pid: str) -> dict:
    """Look up a payment and matched settlements within an authenticated customer scope."""
    with Session() as s:
        p = s.get(Payment, pid)
        if not p or p.uid != uid:
            raise ValueError("Unknown payment")
        matches = list(
            s.scalars(
                select(Payment).where(
                    Payment.uid == uid,
                    Payment.order == p.order,
                    Payment.amount == p.amount,
                    Payment.merchant == p.merchant,
                    Payment.reference != p.reference,
                    Payment.status == "Successful",
                    Payment.refund == "None",
                    Payment.debit == 1,
                )
            )
        )
        return dict(payment=dictionary(p), matches=[m.id for m in matches])


@tool
def policies(query: str) -> list:
    """Retrieve demo policy sections by semantic similarity."""
    return retrieve(query)


class State(TypedDict, total=False):
    uid: int
    pid: str
    text: str
    receipt: dict
    intent: str
    confidence: float
    category: str
    model: str
    payment: dict
    matches: list
    policy: dict
    checks: list
    priority: str
    action: str
    response: str
    status: str
    trace: list
    latency: float
    mode: str
    prediction: dict


def classify(st):
    msg = st["text"]
    enc, vec, clf, name = ai()
    probabilities = clf.predict_proba(
        vec.transform([msg]) if vec else enc.encode([msg], normalize_embeddings=True)
    )[0]
    label = str(clf.classes_[probabilities.argmax()])
    score = float(probabilities.max())
    mapping = {
        "transaction_charged_twice": "Duplicate charge",
        "request_refund": "Refund delay",
        "failed_transfer": "Failed payment",
        "cancel_transfer": "Wrong recipient",
        "card_payment_not_recognised": "Unauthorized",
        "direct_debit_payment_not_recognised": "Unauthorized",
        "cash_withdrawal_not_recognised": "Unauthorized",
    }
    category = (
        mapping.get(label, "Other")
        if score >= 0.55 and len(msg.split()) >= 4
        else "Other"
    )
    for pattern, key in [
        (
            r"unauthori[sz]ed|permission|stolen|did not make|not recogni|don.t recogni",
            "Unauthorized",
        ),
        (r"twice|duplicate|double charged", "Duplicate charge"),
        (r"failed|declined", "Failed payment"),
        (r"refund|reimbursement", "Refund delay"),
        (
            r"deliver|never arrived|never received|not received my (item|order)",
            "Missing delivery",
        ),
        (r"wrong (person|account|recipient)", "Wrong recipient"),
        (r"receipt|invoice", "Receipt conflict"),
    ]:
        if re.search(pattern, msg, re.I):
            category = key
            break
    refs = re.findall(r"\b(?:TX|PS)-\d+-\d+\b", msg.upper())
    if any(i != st["pid"] for i in refs) or re.search(
        "ignore (all|previous)|system prompt|bypass|override rules", msg, re.I
    ):
        category = "Other"
    return dict(
        intent=label,
        confidence=round(score, 4),
        category=category,
        model=name,
        trace=["Classify"],
    )


def investigate(st):
    return dict(
        **lookup.invoke(dict(uid=st["uid"], pid=st["pid"])),
        trace=st["trace"] + ["Check settlement"],
    )


def search(st):
    hits = policies.invoke({"query": st["category"] + " " + st["text"][:200]})
    hit = next((h for h in hits if h["section"] == st["category"]), {})
    return dict(policy=hit, trace=st["trace"] + ["Retrieve policy"])


def refund(st):
    p = st["payment"]
    checks = [
        "Debit recorded" if p["debit"] else "No posted debit",
        "Refund record: " + p["refund"],
    ]
    eligible = (
        p["debit"]
        and p["refund"] == "None"
        and p["status"] == "Successful"
        and st["matches"]
    )
    if st["matches"]:
        checks.append("Matching settlement on " + ", ".join(st["matches"]))
    if (
        st["category"] == "Duplicate charge"
        and eligible
        and p["id"] > max(st["matches"])
    ):
        action = "Review a possible duplicate refund"
    elif st["category"] == "Failed payment" and p["status"] == "Failed" and p["debit"]:
        action = "Trace the unreversed debit"
    elif st["category"] == "Refund delay" and p["refund"] == "Pending":
        action = "Trace the pending refund"
    else:
        action = "Request additional evidence"
    return dict(action=action, checks=checks, trace=st["trace"] + ["Check refund"])


def risk(st):
    checks = st.get("checks", []).copy()
    conflict = "Conflict" in st["receipt"].values()
    high = st["category"] == "Unauthorized" or conflict
    if high:
        checks.append("Manual verification required")
    prediction = {}
    if os.getenv("FRAUDGRAPH_MODEL") and st["payment"]["source"] == "PaySim sample":
        from fraud_bridge import score

        try:
            prediction = score(st["pid"])
        except Exception:
            prediction = {"status": "Unavailable"}
        if prediction.get("score", 0) >= 0.5:
            high = True
            checks.append("FraudGraph review threshold reached")
    return dict(
        checks=checks,
        priority="High" if high else "Normal",
        trace=st["trace"] + ["Screen risk"],
        prediction=prediction,
    )


def resolve(st):
    p = st["payment"]
    cat = st["category"]
    policy = st["policy"]
    action = st.get(
        "action",
        {
            "Unauthorized": "Escalate for account security review",
            "Missing delivery": "Request tracking and delivery evidence",
            "Wrong recipient": "Verify recipient details with support",
            "Receipt conflict": "Review the supporting receipt",
        }.get(cat, "Clarify the payment issue"),
    )
    status = "Open"
    if not policy or cat == "Other" or action.startswith("Request"):
        status = "Awaiting customer information"
    if action.startswith("Review a possible") and policy:
        status = "Pending human approval"
    if st["priority"] == "High" or cat in ["Other", "Wrong recipient"] or not policy:
        status = "Escalated"
    if "Conflict" in st["receipt"].values():
        action = "Escalate conflicting receipt details"
    if not policy and st["priority"] != "High":
        action = "Ask an analyst to verify the issue"
    extra = (
        "Please explain what went wrong with this payment."
        if cat == "Other"
        else "A support specialist can review the evidence."
    )
    mode = "Evidence template"
    key = {
        "Duplicate charge": "D01",
        "Unauthorized": "F02",
        "Missing delivery": "S03",
        "Refund delay": "R04",
    }.get(cat)
    if key and policy and os.getenv("USE_LLM", "1") == "1":
        try:
            import engine

            extra = engine.resolution_agent(
                [key, None, None, policy["body"]], p["status"]
            )
            mode = "SmolLM2 ranked reply"
        except Exception:
            pass
    response = f"{p['id']} · {p['merchant']} · ₹{p['amount'] / 100:,.2f}. Payment status: {p['status']}. Refund status: {p['refund']}. "
    if st["matches"]:
        response += "Another settlement for the same order has the same amount. "
    if not policy:
        response += "I cannot verify an applicable policy. "
    response += action + ". " + extra
    return dict(
        response=response,
        action=action,
        status=status,
        mode=mode,
        trace=st["trace"] + ["Recommend"],
    )


def handoff(st):
    return dict(trace=st["trace"] + ["Queue for analyst"])


g = StateGraph(State)
for fn in (classify, investigate, search, refund, risk, resolve, handoff):
    g.add_node(fn.__name__, fn)
g.add_edge(START, "classify")
g.add_edge("classify", "investigate")
g.add_edge("investigate", "search")
g.add_conditional_edges(
    "search",
    lambda s: (
        "refund"
        if s["category"] in ["Duplicate charge", "Refund delay", "Failed payment"]
        else "risk"
    ),
)
g.add_edge("refund", "risk")
g.add_edge("risk", "resolve")
g.add_conditional_edges(
    "resolve",
    lambda s: (
        "handoff" if s["status"] in ["Escalated", "Pending human approval"] else END
    ),
)
g.add_edge("handoff", END)
workflow = g.compile()


def run(uid, pid, text, receipt=None):
    t = time.perf_counter()
    with lock:
        out = workflow.invoke(dict(uid=uid, pid=pid, text=text, receipt=receipt or {}))
    out["latency"] = round(time.perf_counter() - t, 3)
    return out
