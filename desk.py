import os, time, secrets, re, json, hmac, threading
from pathlib import Path
from collections import defaultdict, deque
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    Response,
    UploadFile,
    File,
    Form,
)
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from store import *
from seed_database import seed, payments
import receipt, investigation as ai
from contextlib import asynccontextmanager


@asynccontextmanager
async def startup(app):
    seed()
    yield


app = FastAPI(title="FinAgent · Dispute resolution", lifespan=startup)
buckets = defaultdict(deque)


@app.middleware("http")
async def guard(req: Request, call_next):
    if int(req.headers.get("content-length", "0")) > 4400000:
        return JSONResponse({"detail": "Request too large"}, 413)
    if req.method not in ("GET", "HEAD") and req.headers.get("x-finagent") != "desk":
        return JSONResponse({"detail": "Invalid request"}, 403)
    key = (req.client.host, req.url.path in ["/api/login", "/api/register"])
    q = buckets[key]
    t = time.monotonic()
    while q and q[0] < t - 60:
        q.popleft()
    if len(q) >= (30 if key[1] else 240):
        return JSONResponse({"detail": "Try again in one minute"}, 429)
    q.append(t)
    res = await call_next(req)
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    return res


def db():
    with Session() as s:
        yield s


def require(condition, error="Not available", code=403):
    if not condition:
        raise HTTPException(code, error)


def sessionkey(req):
    return hashlib.sha256(req.cookies.get("fin", "").encode()).hexdigest()


def user(req: Request, s=Depends(db)):
    a = s.get(Login, sessionkey(req))
    require(a and a.expires > time.time(), "Sign in again", 401)
    return s.get(User, a.uid)


def analyst(u=Depends(user)):
    require(u.role in ["admin", "analyst"])
    return u


class Auth(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=120)
    password: str = Field(min_length=10, max_length=128)
    name: str = Field(default="", max_length=50)


def login(s, u, res, req):
    key = secrets.token_hex(32)
    old = s.get(Login, sessionkey(req))
    if old:
        s.delete(old)
    s.add(
        Login(
            token=hashlib.sha256(key.encode()).hexdigest(),
            uid=u.id,
            expires=int(time.time()) + 28800,
        )
    )
    log(s, u, "Sign in")
    s.commit()
    res.set_cookie(
        "fin",
        key,
        httponly=True,
        secure=req.url.scheme == "https"
        or req.headers.get("x-forwarded-proto") == "https",
        samesite="lax",
        max_age=28800,
    )
    return dictionary(u)


@app.post("/api/register")
def register(a: Auth, req: Request, res: Response, s=Depends(db)):
    require(a.name.strip(), "Enter your name", 422)
    u = User(
        email=a.email.lower(),
        name=a.name.strip(),
        role="customer",
        pw=hashpw(a.password),
    )
    s.add(u)
    try:
        s.flush()
    except IntegrityError:
        raise HTTPException(409, "Email unavailable")
    payments(s, u)
    return login(s, u, res, req)


@app.post("/api/login")
def sign(a: Auth, req: Request, res: Response, s=Depends(db)):
    u = s.scalar(select(User).where(User.email == a.email.lower()))
    require(
        u and hmac.compare_digest(u.pw, hashpw(a.password, u.pw.split(".")[0])),
        "Incorrect email or password",
        401,
    )
    return login(s, u, res, req)


@app.post("/api/logout")
def logout(req: Request, res: Response, u=Depends(user), s=Depends(db)):
    s.delete(s.get(Login, sessionkey(req)))
    log(s, u, "Sign out")
    s.commit()
    res.delete_cookie("fin")
    return True


class Line(BaseModel):
    text: str = Field(min_length=1, max_length=800)


def mask(msg):
    return re.sub(r"[\w.+-]+@[\w.-]+|(?:\d[ -]?){9,}", "[redacted]", msg.strip())


@app.post("/api/profile")
def profile(a: Line, u=Depends(user), s=Depends(db)):
    require(a.text.strip() and len(a.text) <= 50)
    u.name = a.text.strip()
    log(s, u, "Profile updated")
    s.commit()
    return True


@app.get("/api/state")
def state(u=Depends(user), s=Depends(db)):
    staff = u.role != "customer"

    def rows(cls):
        stmt = select(cls)
        if not staff:
            stmt = stmt.where(cls.uid == u.id)
        return [dictionary(x) for x in s.scalars(stmt.order_by(cls.id.desc()))]

    tickets = rows(Ticket)
    events = [
        dictionary(e)
        for e in s.scalars(select(Event).order_by(Event.id))
        if (
            e.ticket
            and (
                staff
                or (
                    e.ticket in {r["id"] for r in tickets} and e.kind != "Internal note"
                )
            )
        )
        or (not e.ticket and u.role == "admin")
    ]
    team = {v.id: v.name for v in s.scalars(select(User))} if staff else {}
    return dict(
        user=dictionary(u),
        payments=rows(Payment),
        tickets=tickets,
        events=events,
        team=team,
    )


def owned(s, u, pid):
    p = s.get(Payment, pid)
    require(p and p.uid == u.id and u.role == "customer", "Payment not found", 404)
    return p


def process(s, u, p, t, msg, checks):
    prior = t.description if t else ""
    context = msg
    if prior and (
        len(msg.split()) < 5 or re.search("status|update|next|when|why", msg, re.I)
    ):
        context = prior + " " + msg
    try:
        ev = ai.run(u.id, p.id, context, checks)
    except Exception as exc:
        import logging

        logging.exception("Investigation failed")
        raise HTTPException(
            503, "Investigation unavailable. Check model and policy setup."
        ) from exc
    if not t:
        t = Ticket(uid=u.id, payment=p.id, description=msg, status="Open")
        s.add(t)
        s.flush()
        log(s, u, "Open", "Case created", t.id)
    log(s, u, "Customer", msg, t.id)
    log(s, u, "AI investigating", "Reviewing payment evidence", t.id)
    t.category = ev["category"]
    t.priority = ev["priority"]
    t.status = ev["status"]
    t.evidence = ev
    log(s, u, "FinAgent", ev["response"], t.id)
    log(s, u, t.status, ev["action"], t.id)
    s.commit()
    return t.id


@app.post("/api/tickets")
def create(
    payment: str = Form(max_length=50),
    message: str = Form(min_length=3, max_length=800),
    file: UploadFile | None = File(None),
    u=Depends(user),
    s=Depends(db),
):
    p = owned(s, u, payment)
    checks = receipt.read(file.file.read(4194305), file.content_type, p) if file else {}
    require(mask(message), "Describe your issue", 422)
    return process(s, u, p, None, mask(message), checks)


@app.post("/api/chat/{tid}")
def chat(tid: int, a: Line, u=Depends(user), s=Depends(db)):
    t = s.get(Ticket, tid)
    require(t and t.uid == u.id and not t.closed)
    p = owned(s, u, t.payment)
    if a.text == "Request human review":
        t.status = "Escalated"
        log(s, u, "Escalated", a.text, tid)
        s.commit()
        return tid
    return process(s, u, p, t, mask(a.text), t.evidence["receipt"])


class Action(BaseModel):
    action: str
    note: str = Field(default="", max_length=800)


@app.post("/api/review/{tid}")
def review(tid: int, a: Action, u=Depends(analyst), s=Depends(db)):
    t = s.scalar(select(Ticket).where(Ticket.id == tid).with_for_update())
    require(t and not t.closed, "Case is unavailable", 409)
    what = a.action
    if what == "Assign to me":
        t.assigned = u.id
    elif what == "Internal note":
        require(a.note.strip())
    elif what in [
        "Escalated",
        "Awaiting customer information",
        "Rejected",
        "Resolved",
        "Approve refund",
    ]:
        if what == "Approve refund":
            require(
                t.status == "Pending human approval"
                and t.category == "Duplicate charge"
                and t.priority != "High",
                "Ineligible for refund",
                409,
            )
            p = s.get(Payment, t.payment)
            group = list(
                s.scalars(
                    select(Payment)
                    .where(
                        Payment.uid == p.uid,
                        Payment.order == p.order,
                        Payment.merchant == p.merchant,
                        Payment.amount == p.amount,
                    )
                    .order_by(Payment.id)
                    .with_for_update()
                )
            )
            eligible = [
                v
                for v in group
                if v.status == "Successful" and v.refund == "None" and v.debit
            ]
            require(
                len(eligible) == 2 and p.id == eligible[-1].id,
                "Only the second settled payment can be refunded",
                409,
            )
            changed = s.execute(
                update(Payment)
                .where(Payment.id == p.id, Payment.refund == "None")
                .values(refund="Refunded", status="Refunded")
            )
            require(changed.rowcount == 1, "Already processed", 409)
            s.execute(
                update(User)
                .where(User.id == p.uid)
                .values(balance=User.balance + p.amount)
            )
            what = "Resolved"
            log(s, u, "Refunded", "Simulated credit issued", tid)
        t.status = what
        if what in ["Resolved", "Rejected"]:
            t.closed = now()
    else:
        raise HTTPException(422, "Invalid action")
    log(s, u, what, mask(a.note), tid)
    s.commit()
    return tid


@app.get("/api/metrics")
def metrics(u=Depends(analyst)):
    from intent_models import ROOT, MODELS

    result = {
        k: json.loads(Path("data/" + k + ".json").read_text())
        for k in ["report", "bank_metrics", "workflow"]
        if Path("data/" + k + ".json").exists()
    }

    for name in (*MODELS, "ensemble"):
        file = ROOT / name / "metrics.json"
        if name == "ensemble" and not file.exists():
            file = Path("docs/ensemble/metrics.json")
        if file.exists():
            result.setdefault("bank_metrics", {})[name] = json.loads(file.read_text())
    result["active_model"] = os.getenv("INTENT_MODEL", "MiniLM")
    return result


@app.get("/api/library")
def library(q: str = "how do refunds work", u=Depends(analyst)):
    return ai.retrieve(q[:200], "Stripe", 3)


@app.get("/api/audit")
def audit(u=Depends(user), s=Depends(db)):
    require(u.role == "admin")
    return [
        dictionary(e)
        for e in s.scalars(select(Event).order_by(Event.id.desc()).limit(300))
    ]
