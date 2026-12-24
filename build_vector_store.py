"""Index curated simulation sections separately from Stripe documentation."""

from banking import D, embedder
import json, requests, re, numpy as np

RULES = {
    "Duplicate charge": "Charged twice, extra debit or duplicate payment. Compare order, merchant, amount and distinct settlement references. Only a second settled debit can enter duplicate refund review.",
    "Failed payment": "Payment failed but my account was debited. Check the debit and reversal status. Escalate an unreversed debit for review.",
    "Refund delay": "Refund pending, money not returned or waiting for reimbursement. Check the refund record and ask an analyst to trace pending returns.",
    "Unauthorized": "Unrecognized transactions, stolen card, unauthorized transfer or payment without permission. Escalate to security immediately for identity checks.",
    "Missing delivery": "Buyer protection for a purchase that never arrived. Collect delivery evidence and tracking details for review.",
    "Wrong recipient": "Transfer sent to the wrong person. Ask an analyst to check recipient details. Recovery is not guaranteed.",
    "Receipt conflict": "Invoice or receipt does not match a payment. Compare the amount, merchant, reference, date and status. Escalate inconsistencies.",
    "Other": "Unclear dispute. Request the transaction and a description of what went wrong. Offer a support analyst.",
}


def build():
    import faiss

    docs = [
        dict(provider="FinAgent demo", section=k, code="FA-" + str(i + 1), body=v)
        for i, (k, v) in enumerate(RULES.items())
    ]
    for topic in ["refunds", "disputes"]:
        path = D / (topic + ".md")
        url = "https://docs.stripe.com/" + topic
        if not path.exists():
            response = requests.get(url + ".md", timeout=60)
            response.raise_for_status()
            path.write_bytes(response.content)
        raw = path.read_text(encoding="utf8")
        for i, chunk in enumerate(raw.split("\n\n")):
            chunk = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", chunk).strip()
            if 70 < len(chunk) < 600 and not any(
                c in chunk for c in ["|", "`", "<", "{"]
            ):
                docs.append(
                    dict(
                        provider="Stripe",
                        section=topic,
                        code=f"{topic}-{i}",
                        body=chunk,
                        url=url,
                    )
                )
    model = embedder()
    for provider in ["FinAgent demo", "Stripe"]:
        subset = [d for d in docs if d["provider"] == provider]
        assert subset
        vectors = model.encode(
            [d["section"] + " " + d["body"] for d in subset], normalize_embeddings=True
        )
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        faiss.write_index(index, str(D / (provider + ".index")))
        (D / (provider + ".json")).write_text(json.dumps(subset))
        print(provider, len(subset))


if __name__ == "__main__":
    build()
