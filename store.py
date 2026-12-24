import os, hashlib, secrets, json
from datetime import datetime, timezone
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    JSON,
    ForeignKey,
    Text,
    select,
    update,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, sessionmaker


def now():
    return datetime.now(timezone.utc).isoformat()


Base = declarative_base()
engine = create_engine(
    os.getenv("DATABASE_URL", "sqlite:///desk.db"), pool_pre_ping=True
)
Session = sessionmaker(engine, expire_on_commit=False)


def key():
    return Column(Integer, primary_key=True)


def text():
    return Column(String, nullable=False, default="")


class User(Base):
    __tablename__ = "users"
    id = key()
    name = text()
    email = Column(String, unique=True)
    pw = text()
    role = text()
    balance = Column(Integer, default=5000000)


class Login(Base):
    __tablename__ = "sessions"
    token = Column(String, primary_key=True)
    uid = Column(ForeignKey("users.id"))
    expires = Column(Integer)


class Payment(Base):
    __tablename__ = "payments"
    id = Column(String, primary_key=True)
    uid = Column(ForeignKey("users.id"), index=True)
    merchant = text()
    receiver = text()
    amount = Column(Integer)
    method = text()
    date = text()
    status = text()
    refund = text()
    order = text()
    reference = Column(String, unique=True)
    debit = Column(Integer)
    source = text()


class Ticket(Base):
    __tablename__ = "tickets"
    id = key()
    uid = Column(ForeignKey("users.id"), index=True)
    payment = Column(ForeignKey("payments.id"))
    category = text()
    description = text()
    priority = text()
    status = text()
    assigned = Column(ForeignKey("users.id"))
    created = Column(String, default=now)
    closed = text()
    evidence = Column(JSON)


class Event(Base):
    __tablename__ = "events"
    id = key()
    uid = Column(ForeignKey("users.id"))
    ticket = Column(ForeignKey("tickets.id"))
    at = Column(String, default=now)
    kind = text()
    body = text()


def log(s, u, kind, body="", ticket=None):
    s.add(Event(uid=u.id, kind=kind, body=body, ticket=ticket))


def hashpw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + "."
        + hashlib.scrypt(
            password.encode(), salt=salt.encode(), n=32768, r=8, p=1, maxmem=67108864
        ).hex()
    )


def dictionary(obj):
    return {
        c.name: getattr(obj, c.name)
        for c in obj.__table__.columns
        if c.name not in ("pw", "token")
    }
