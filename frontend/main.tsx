import React, { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  LayoutDashboard,
  MessagesSquare,
  WalletCards,
  ChartNoAxesCombined,
  UserRound,
  BookOpen,
  ArrowRight,
  ArrowUpRight,
  Activity,
  Clock3,
  CheckCircle2,
  TriangleAlert,
  LogOut,
  Menu,
  Moon,
  Sun,
  Bell,
  Plus,
  Search,
  Download,
  Paperclip,
  Send,
  ChevronRight,
  Layers3,
  Headphones,
  Landmark,
  RefreshCcw,
  X,
  Check,
  FileText,
  CircleDollarSign,
  LockKeyhole,
  Eye,
  EyeOff,
} from "lucide-react";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  XAxis,
  Tooltip,
  CartesianGrid,
  Cell,
  PieChart,
  Pie,
} from "recharts";
import { Button as B } from "./button";
import "./style.css";
const money = (n: number) =>
  "₹" + (n / 100).toLocaleString("en-IN", { minimumFractionDigits: 2 });
const date = (v: string) =>
  new Date(v).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
const scenarios = [
  "Something looks strange",
  "I was charged twice for one order",
  "My payment failed but I was debited",
  "My refund has not arrived",
  "Someone used my card without permission",
  "My order never arrived",
  "The receipt amount is wrong",
];
const colors = [
  "#4e56d7",
  "#14ac98",
  "#f4ae51",
  "#8e75ee",
  "#e67582",
  "#61a5f3",
  "#a1aabc",
];
const icons: any = {
  Overview: LayoutDashboard,
  Transactions: WalletCards,
  Cases: MessagesSquare,
  Evaluation: ChartNoAxesCombined,
  Policies: BookOpen,
  Activity,
  Profile: UserRound,
  Notifications: Bell,
};
const badge = (v: string) => (
  <span
    className={
      "badge " +
      (v.match(/Resol|Successful|Refunded|Match/)
        ? "ok"
        : v.match(/Escalat|High|Failed|Rejected|Conflict/)
          ? "bad"
          : v.match(/Pending|Await/)
            ? "wait"
            : "")
    }
  >
    {v}
  </span>
);
function Logo() {
  return (
    <div className="logo">
      <i>
        <Layers3 />
      </i>
      FinAgent
    </div>
  );
}
async function api(path: string, body?: any) {
  const form = body instanceof FormData;
  const r = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: {
      "X-FinAgent": "desk",
      ...(!form ? { "Content-Type": "application/json" } : {}),
    },
    body: form ? body : JSON.stringify(body),
  });
  const j = await r.json();
  if (!r.ok)
    throw Error(
      typeof j.detail === "string"
        ? j.detail
        : "Check your input and try again",
    );
  return j;
}
function Auth({ login, busy }: any) {
  const [reg, set] = state(false),
    [show, eye] = state(false);
  return (
    <main className="login">
      <section>
        <Logo />
        <div className="pitch">
          <small>PAYMENT OPERATIONS</small>
          <h1>
            Every dispute,
            <br />
            clearly understood.
          </h1>
          <p>
            Trace a payment, check the evidence and work together on the right
            resolution.
          </p>
          <div className="art">
            <div className="orb">
              <ShieldCheck size={55} />
            </div>
            <div className="chip a">
              <WalletCards />
              Payment
            </div>
            <div className="chip b">
              <FileText />
              Evidence
            </div>
            <div className="chip c">
              <CheckCircle2 />
              Review
            </div>
          </div>
        </div>
        <span className="fine">
          FinAgent &nbsp; / &nbsp; Simulation workspace
        </span>
      </section>
      <section>
        <form
          className="signin"
          onSubmit={(e) => {
            e.preventDefault();
            login(Object.fromEntries(new FormData(e.currentTarget)), reg);
          }}
        >
          <h1>{reg ? "Create an account" : "Welcome back"}</h1>
          <p>
            {reg
              ? "Start with a simulated customer account."
              : "Sign in to your resolution workspace."}
          </p>
          {reg && (
            <label>
              Full name
              <input name="name" required maxLength={50} />
            </label>
          )}
          <label>
            Email address
            <input
              type="email"
              name="email"
              required
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <div className="relative">
              <input
                name="password"
                type={show ? "text" : "password"}
                required
                minLength={10}
                placeholder="At least 10 characters"
              />
              <button
                type="button"
                aria-label="Toggle password"
                className="eye"
                onClick={() => eye(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </div>
          </label>
          <B disabled={busy} className="w-full">
            {reg ? "Create account" : "Sign in"} <ArrowRight />
          </B>
          <p className="center">
            {reg ? "Already registered?" : "New to FinAgent?"}{" "}
            <button type="button" onClick={() => set(!reg)}>
              {reg ? "Sign in" : "Create account"}
            </button>
          </p>
          <div className="rule">Explore the demo</div>
          <div className="flex gap-2">
            {["customer", "analyst", "admin"].map((r, i) => {
              const I = [UserRound, Headphones, Landmark][i];
              return (
                <B
                  variant="outline"
                  key={r}
                  type="button"
                  disabled={busy}
                  className="flex-1 flex-col capitalize"
                  onClick={() =>
                    login({
                      email: r + "@demo.test",
                      password: "Harbor!2026Demo",
                    })
                  }
                >
                  <I />
                  {r}
                </B>
              );
            })}
          </div>
          <footer>
            <LockKeyhole size={14} /> Demo data only · No real transfers
          </footer>
        </form>
      </section>
    </main>
  );
}
function Table({ rows, open, pay = false }: any) {
  const [q, search] = state(""),
    [filter, set] = state(""),
    [page, go] = state(0);
  const data = rows.filter(
    (r: any) =>
      (!filter || filter === r.status) &&
      [
        r.id,
        r.merchant,
        r.category,
        r.payment,
        r.order,
        r.description,
        r.status,
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  return (
    <article>
      <div className="toolbar">
        <div className="search">
          <Search />
          <input
            placeholder={pay ? "Search transactions" : "Search cases"}
            value={q}
            onChange={(e) => {
              search(e.target.value);
              go(0);
            }}
          />
        </div>
        <select
          aria-label="Filter status"
          value={filter}
          onChange={(e) => {
            set(e.target.value);
            go(0);
          }}
        >
          <option value="">All statuses</option>
          {Array.from(new Set<string>(rows.map((r: any) => r.status))).map(
            (s) => (
              <option key={s}>{s}</option>
            ),
          )}
        </select>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {(pay
                ? [
                    "Transaction",
                    "Merchant",
                    "Date",
                    "Amount",
                    "Payment",
                    "Refund",
                    "",
                  ]
                : [
                    "Case",
                    "Issue",
                    "Payment",
                    "Opened",
                    "Priority",
                    "Status",
                    "",
                  ]
              ).map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.slice(page * 8, page * 8 + 8).map((r: any) => (
              <tr key={r.id} onClick={() => open(r)}>
                {pay ? (
                  <>
                    <td>{r.id}</td>
                    <td>{r.merchant}</td>
                    <td>{date(r.date)}</td>
                    <td>{money(r.amount)}</td>
                    <td>{badge(r.status)}</td>
                    <td>{r.refund}</td>
                  </>
                ) : (
                  <>
                    <td>#{r.id}</td>
                    <td>{r.category}</td>
                    <td>{r.payment}</td>
                    <td>{date(r.created)}</td>
                    <td>{badge(r.priority)}</td>
                    <td>{badge(r.status)}</td>
                  </>
                )}
                <td>
                  <button aria-label={"Open " + r.id}>
                    <ChevronRight />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!data.length && <p className="empty">No matching records</p>}
      <div className="toolbar">
        <p>{data.length} records</p>
        <div className="flex gap-3">
          <button disabled={!page} onClick={() => go(page - 1)}>
            Previous
          </button>
          {page + 1}
          <button
            disabled={(page + 1) * 8 >= data.length}
            onClick={() => go(page + 1)}
          >
            Next
          </button>
        </div>
      </div>
    </article>
  );
}
function Overview({ d, nav, open }: any) {
  const t = d.tickets,
    p = d.payments,
    staff = d.user.role != "customer";
  const active = t.filter((v: any) => !v.closed),
    pending = p.filter((v: any) => v.refund === "Pending").length;
  const closed = t.filter((v: any) => v.closed);
  const cards = staff
    ? [
        ["Total complaints", t.length, MessagesSquare],
        ["Active cases", active.length, Clock3],
        [
          "Escalated",
          t.filter((x: any) => x.status === "Escalated").length,
          TriangleAlert,
        ],
        ["Pending refunds", pending, CircleDollarSign],
      ]
    : [
        ["Available balance", money(d.user.balance), WalletCards],
        ["Payments", p.length, Activity],
        ["Active cases", active.length, MessagesSquare],
        ["Pending refunds", pending, CircleDollarSign],
      ];
  const days = Array.from({ length: 7 }, (_, i) => {
    let v = new Date(Date.now() - (6 - i) * 86400000);
    return {
      day: date(v.toISOString()),
      Cases: t.filter((x: any) =>
        x.created.startsWith(v.toISOString().slice(0, 10)),
      ).length,
    };
  });
  const cats = Array.from(new Set<string>(t.map((x: any) => x.category))).map(
    (name) => ({
      name,
      value: t.filter((v: any) => v.category === name).length,
    }),
  );
  return (
    <>
      <div className="kpis">
        {cards.map(([title, num, I]: any, i: number) => (
          <article key={title}>
            <i className={"ic i" + i}>
              <I />
            </i>
            <p>{title}</p>
            <strong>{num}</strong>
          </article>
        ))}
      </div>
      <div className="charts">
        <article>
          <div className="between">
            <h3>Complaint volume</h3>
            <small>Last 7 days</small>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={days} margin={{ top: 20 }}>
              <CartesianGrid
                vertical={false}
                strokeDasharray="4 4"
                stroke="#8995ad40"
              />
              <XAxis
                dataKey="day"
                tick={{ fontSize: 11, fill: "#8995ad" }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip cursor={{ fill: "#7865ea11" }} />
              <Bar
                dataKey="Cases"
                fill="#535bdc"
                radius={[5, 5, 0, 0]}
                maxBarSize={40}
              />
            </BarChart>
          </ResponsiveContainer>
          <small>
            {closed.length} closed · Average resolution{" "}
            {closed.length
              ? (
                  closed.reduce(
                    (sum: number, r: any) =>
                      sum + Date.parse(r.closed) - Date.parse(r.created),
                    0,
                  ) /
                  closed.length /
                  3600000
                ).toFixed(1) + " hrs"
              : "unavailable"}
          </small>
        </article>
        <article>
          <h3>Issue breakdown</h3>
          {cats.length ? (
            <div className="donut">
              <div>
                <PieChart width={154} height={180}>
                  <Pie
                    data={cats}
                    dataKey="value"
                    innerRadius={48}
                    outerRadius={70}
                    paddingAngle={3}
                    stroke="none"
                  >
                    {cats.map((c, i) => (
                      <Cell key={i} fill={colors[i % 7]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </div>
              <div>
                {cats.map((c, i) => (
                  <div className="legend" key={c.name}>
                    <i style={{ background: colors[i % 7] }} />
                    {c.name}
                    <b>{c.value}</b>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <p className="empty">No cases yet</p>
          )}
        </article>
      </div>
      <article>
        <div className="between">
          <h3>Recent cases</h3>
          <button onClick={() => nav("Cases")}>
            View all <ArrowUpRight />
          </button>
        </div>
        {t.slice(0, 5).map((v: any) => (
          <button className="record" key={v.id} onClick={() => open(v)}>
            <i className="ic">
              <FileText />
            </i>
            <div>
              <b>{v.category}</b>
              <small>
                #{v.id} · {v.payment}
              </small>
            </div>
            {badge(v.status)}
            <ChevronRight />
          </button>
        ))}
        {!t.length && <p className="empty">New cases will appear here.</p>}
      </article>
    </>
  );
}
function Facts({ data }: any) {
  return (
    <div className="facts">
      {Object.entries(data).map(([k, v]) => (
        <div key={k}>
          <small>{k}</small>
          <b>{String(v)}</b>
        </div>
      ))}
    </div>
  );
}
function Payment({ p, submit, busy, staff }: any) {
  const [message, set] = state("");
  return (
    <div className="split">
      <article>
        <h3>{p.merchant}</h3>
        <strong>{money(p.amount)}</strong>
        {badge(p.status)}
        <Facts
          data={{
            Transaction: p.id,
            Date: p.date,
            Receiver: p.receiver,
            Method: p.method,
            Order: p.order,
            Reference: p.reference,
            Refund: p.refund,
            Source: p.source,
          }}
        />
      </article>
      {!staff && (
        <article>
          <h3>Report a problem</h3>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              f.set("payment", p.id);
              if (!(f.get("file") as File).size) f.delete("file");
              submit("tickets", f);
            }}
          >
            <label>
              What happened?
              <textarea
                required
                minLength={3}
                maxLength={800}
                name="message"
                value={message}
                onChange={(e) => set(e.target.value)}
                placeholder="Describe the problem in your own words…"
              />
            </label>
            <div className="flex gap-2 flex-wrap">
              {[
                "Charged twice",
                "Payment failed",
                "Unauthorized payment",
                "Missing refund",
              ].map((v) => (
                <button
                  type="button"
                  key={v}
                  className="badge"
                  onClick={() => set(v)}
                >
                  {v}
                </button>
              ))}
            </div>
            <label>
              <Paperclip /> Receipt or invoice · Optional
              <input type="file" name="file" accept=".pdf,.png,.jpg,.jpeg" />
            </label>
            <small>
              PNG, JPEG or PDF up to 4 MB. Use only fictional information.
            </small>
            <B disabled={busy} className="mt-5">
              Start investigation <ArrowRight />
            </B>
          </form>
        </article>
      )}
    </div>
  );
}
function Case({ ticket: t, d, staff, submit, busy }: any) {
  const v = t.evidence,
    events = d.events.filter((e: any) => e.ticket === t.id),
    p = d.payments.find((p: any) => p.id === t.payment);
  const [note, set] = state("");
  const review = (action: string) => {
    if (
      action === "Approve refund" &&
      !confirm("Credit this simulated refund?")
    )
      return;
    submit("review/" + t.id, { action, note });
    set("");
  };
  const chat = (text: string) => {
    submit("chat/" + t.id, { text });
    set("");
  };
  return (
    <div className="split case">
      <div>
        <article>
          <div className="between">
            <h3>{t.category}</h3>
            {badge(t.status)}
          </div>
          <small>
            Case #{t.id} · Opened {date(t.created)} ·{" "}
            {d.team[t.assigned] || (t.assigned ? "Assigned" : "Unassigned")}
          </small>
          <div className="messages">
            {events.map((e: any) =>
              ["Customer", "FinAgent"].includes(e.kind) ? (
                <section
                  key={e.id}
                  className={e.kind === "Customer" ? "bubble right" : "bubble"}
                >
                  <small>{e.kind}</small>
                  {e.body}
                </section>
              ) : (
                <div key={e.id} className="step">
                  <Check /> {e.kind} {e.body && " · " + e.body}
                </div>
              ),
            )}
          </div>
          {!t.closed && (
            <>
              <label>
                {staff ? "Analyst response or internal note" : "Follow up"}
                <textarea
                  maxLength={800}
                  value={note}
                  onChange={(e) => set(e.target.value)}
                  placeholder={
                    staff
                      ? "Add context before choosing an action"
                      : "Ask about this payment…"
                  }
                />
              </label>
              <div className="actions">
                {staff ? (
                  [
                    "Assign to me",
                    "Internal note",
                    "Awaiting customer information",
                    "Escalated",
                    "Rejected",
                    "Resolved",
                    ...(t.status === "Pending human approval"
                      ? ["Approve refund"]
                      : []),
                  ].map((v) => (
                    <B
                      key={v}
                      disabled={busy || (v === "Internal note" && !note.trim())}
                      variant={v === "Approve refund" ? "default" : "outline"}
                      onClick={() => review(v)}
                    >
                      {v}
                    </B>
                  ))
                ) : (
                  <>
                    <B
                      disabled={!note.trim() || busy}
                      onClick={() => chat(note)}
                    >
                      Send <Send />
                    </B>
                    <B
                      variant="outline"
                      disabled={busy}
                      onClick={() => chat("Request human review")}
                    >
                      Request human review
                    </B>
                  </>
                )}
              </div>
            </>
          )}
          {staff && (
            <a
              className="download"
              download={"case-" + t.id + ".json"}
              href={
                "data:application/json;charset=utf-8," +
                encodeURIComponent(
                  JSON.stringify({ ticket: t, events, payment: p }, null, 2),
                )
              }
            >
              <Download /> Investigation report
            </a>
          )}
        </article>
      </div>
      <div>
        <article>
          <div className="between">
            <h3>Payment evidence</h3>
            {badge(t.priority)}
          </div>
          <Facts
            data={{
              Reference: p.id,
              Merchant: p.merchant,
              Amount: money(p.amount),
              Settlement: p.reference,
              Payment: p.status,
              Refund: p.refund,
            }}
          />
          {Object.keys(v.receipt).length > 0 && (
            <>
              <h3>Receipt comparison</h3>
              <Facts data={v.receipt} />
            </>
          )}
        </article>
        <article>
          <h3>Investigation</h3>
          <p>{v.action}</p>
          {v.checks.map((x: string) => (
            <div className="step" key={x}>
              <Check />
              {x}
            </div>
          ))}
          {v.policy.code && (
            <div className="citation">
              <b>
                {v.policy.provider} · {v.policy.code}
              </b>
              <p>{v.policy.body}</p>
            </div>
          )}
          <details>
            <summary>How this was checked</summary>
            <p>{v.trace.join(" → ")}</p>
            <p>
              {v.model} · {v.intent} ({Math.round(v.confidence * 100)}%)
            </p>
            <p>
              {v.mode} · {v.latency}s
            </p>
            {v.prediction.score != null && (
              <p>GraphSAGE score {v.prediction.score}</p>
            )}
          </details>
        </article>
      </div>
    </div>
  );
}
function Metrics({ data }: any) {
  return (
    <>
      <article>
        <h3>Banking77 · 77 intents</h3>
        <p>Held-out customer questions · macro averages · Active model {data.active_model}</p>
        {Object.entries(data.bank_metrics || {}).map(([k, v]: any) => (
          <div key={k}>
            <h4>{k}</h4>
            <Facts
              data={Object.fromEntries(
                Object.entries(v.test).map(([k, x]: any) => [
                  k,
                  k === "count" ? x : (x * 100).toFixed(2) + "%",
                ]),
              )}
            />
          </div>
        ))}
      </article>
      <article>
        <h3>Investigation checks</h3>
        <p>
          Seven authored scenarios · groundedness checks five payment fields
          only
        </p>
        {data.workflow ? (
          <Facts
            data={Object.fromEntries(
              Object.entries(data.workflow.metrics).map(([k, x]: any) => [
                k.replaceAll("_", " "),
                k === "seconds"
                  ? x.toFixed(2) + " s"
                  : (100 * x).toFixed(1) + "%",
              ]),
            )}
          />
        ) : (
          <p>Run benchmark.py first.</p>
        )}
      </article>
      <article>
        <h3>CFPB · product classification</h3>
        <p>
          Structured issue labels are a separate experiment from natural
          language intent detection.
        </p>
        <Facts data={data.report || {}} />
      </article>
    </>
  );
}
function App() {
  const [d, set] = state<any>(),
    [page, go] = state("Overview"),
    [id, choose] = state<any>(),
    [busy, spin] = state(false),
    [error, alert] = state(""),
    [mobile, menu] = state(false),
    [dark, theme] = state(false),
    [extra, load] = state<any>(),
    [query, q] = state("refund");
  const staff = d?.user.role !== "customer";
  const nav = (p: string, i?: any) => {
    go(p);
    choose(i);
    menu(false);
    load(null);
    window.scrollTo(0, 0);
  };
  async function refresh() {
    set(await api("state"));
  }
  async function work(fn: any) {
    if (busy) return;
    spin(true);
    try {
      await fn();
    } catch (e: any) {
      alert(e.message);
    } finally {
      spin(false);
    }
  }
  useEffect(() => {
    refresh().catch(() => set(null));
  }, []);
  useEffect(() => {
    if (error) {
      const timer = setTimeout(() => alert(""), 5500);
      return () => clearTimeout(timer);
    }
  }, [error]);
  useEffect(() => {
    let route: any = {
      Evaluation: "metrics",
      Activity: "audit",
      Policies: "library?q=" + encodeURIComponent(query),
    };
    if (route[page])
      api(route[page])
        .then(load)
        .catch((e) => alert(e.message));
  }, [page]);
  const login = (a: any, r = false) =>
    work(async () => {
      await api(r ? "register" : "login", a);
      await refresh();
      nav("Overview");
    });
  const submit = (path: string, body: any) =>
    work(async () => {
      let i = await api(path, body);
      await refresh();
      nav("Case", i);
      alert("Case updated");
    });
  const open = (v: any) => nav("Case", v.id);
  const key =
    page === "Case" ? "Cases" : page === "Payment" ? "Transactions" : page;
  const u = d?.user,
    links = [
      "Overview",
      "Transactions",
      "Cases",
      ...(staff ? ["Evaluation", "Policies"] : []),
      ...(u?.role === "admin" ? ["Activity"] : []),
      "Notifications",
      "Profile",
    ];
  const notice = error && (
    <button className="toast" onClick={() => alert("")}>
      {error} <X />
    </button>
  );
  if (d === undefined) return <div className="loading">Opening FinAgent…</div>;
  if (!d)
    return (
      <>
        <Auth login={login} busy={busy} />
        {notice}
      </>
    );
  return (
    <div className={dark ? "dark shell" : "shell"}>
      {notice}
      {busy && <div className="loading">Checking records…</div>}
      <aside className={mobile ? "visibleMenu" : ""}>
        <Logo />
        <small>WORKSPACE</small>
        {links.map((k) => {
          const I = icons[k];
          return (
            <button
              className={key === k ? "active" : ""}
              key={k}
              onClick={() => nav(k)}
            >
              <I />
              {k}
              {k === "Cases" && <em>{d.tickets.length}</em>}
            </button>
          );
        })}
        <div className="bottom">
          <div className="avatar">{u.name[0]}</div>
          <div>
            <b>{u.name}</b>
            <small>{u.role}</small>
          </div>
          <button
            aria-label="Sign out"
            title="Sign out"
            onClick={() =>
              work(async () => {
                await api("logout", {});
                set(null);
              })
            }
          >
            <LogOut />
          </button>
        </div>
      </aside>
      {mobile && (
        <button
          aria-label="Close menu"
          className="overlay"
          onClick={() => menu(false)}
        />
      )}
      <div className="workspace">
        <header>
          <button aria-label="Menu" onClick={() => menu(true)} className="hamb">
            <Menu />
          </button>
          <b className="capitalize">{u.role} portal</b>
          <span className="demo">Simulation</span>
          <div className="flex gap-4 ml-auto">
            <button title="Refresh" onClick={() => work(refresh)}>
              <RefreshCcw />
            </button>
            <button title="Toggle theme" onClick={() => theme(!dark)}>
              {dark ? <Sun /> : <Moon />}
            </button>
            <button title="Notifications" onClick={() => nav("Notifications")}>
              <Bell />
            </button>
          </div>
        </header>
        <main className="content">
          <div className="between heading">
            <div>
              {key !== page && (
                <button onClick={() => nav(key)}>
                  ← Back to {key.toLowerCase()}
                </button>
              )}
              <h1>
                {page === "Overview"
                  ? staff
                    ? "Resolution overview"
                    : "Hello, " + u.name.split(" ")[0]
                  : page === "Case"
                    ? "Case #" + id
                    : page === "Payment"
                      ? id
                      : page}
              </h1>
            </div>
            {page === "Overview" && (
              <B onClick={() => nav(staff ? "Cases" : "Transactions")}>
                {staff ? "Review cases" : "Report a payment"}
                <ArrowRight />
              </B>
            )}
          </div>
          {page === "Overview" && <Overview {...{ d, nav, open }} />}
          {page === "Cases" && <Table rows={d.tickets} open={open} />}
          {page === "Transactions" && (
            <Table
              pay
              rows={[...d.payments].sort(
                (a, b) =>
                  b.date.localeCompare(a.date) || a.id.localeCompare(b.id),
              )}
              open={(v: any) => nav("Payment", v.id)}
            />
          )}
          {page === "Payment" && (
            <Payment
              p={d.payments.find((v: any) => v.id === id)}
              {...{ submit, busy, staff }}
            />
          )}
          {page === "Case" && (
            <Case
              ticket={d.tickets.find((v: any) => v.id === id)}
              {...{ submit, d, busy, staff }}
            />
          )}
          {page === "Notifications" && (
            <article>
              {d.events.length === 0 && <p>No notifications yet.</p>}
              {[...d.events]
                .reverse()
                .filter((v: any) => v.ticket)
                .map((v: any) => (
                  <button
                    key={v.id}
                    className="record"
                    onClick={() => nav("Case", v.ticket)}
                  >
                    <Bell />
                    <div>
                      <b>
                        #{v.ticket} · {v.kind}
                      </b>
                      <small>{v.body}</small>
                    </div>
                    <small>{date(v.at)}</small>
                  </button>
                ))}
            </article>
          )}
          {page === "Profile" && (
            <article>
              <h3>{u.email}</h3>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const text = new FormData(e.currentTarget).get("name");
                  work(async () => {
                    await api("profile", { text });
                    await refresh();
                    alert("Profile saved");
                  });
                }}
              >
                <label>
                  Display name
                  <input
                    name="name"
                    defaultValue={u.name}
                    required
                    maxLength={50}
                  />
                </label>
                <B>Save profile</B>
              </form>
            </article>
          )}
          {page === "Evaluation" && extra?.bank_metrics && (
            <Metrics data={extra} />
          )}
          {page === "Activity" && Array.isArray(extra) && (
            <article>
              {extra.map((r: any) => (
                <div key={r.id} className="record">
                  <div>
                    <b>
                      {r.kind} · {d.team[r.uid]}
                    </b>
                    <small>{r.body}</small>
                  </div>
                  <small>{date(r.at)}</small>
                </div>
              ))}
            </article>
          )}
          {page === "Policies" && (
            <article>
              <h3>Stripe reference library</h3>
              <p>
                Public documentation · separate from FinAgent simulation
                policies
              </p>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  work(async () =>
                    load(await api("library?q=" + encodeURIComponent(query))),
                  );
                }}
              >
                <input
                  value={query}
                  onChange={(e) => q(e.target.value)}
                  required
                />
                <B>Search policies</B>
              </form>
              {Array.isArray(extra) &&
                (!extra.length ? (
                  <p>No relevant policy found</p>
                ) : (
                  extra.map((r: any) => (
                    <div className="citation" key={r.code}>
                      <a href={r.url} target="_blank" rel="noreferrer">
                        Stripe · {r.code} ↗
                      </a>
                      <p>{r.body}</p>
                    </div>
                  ))
                ))}
            </article>
          )}
          {["Activity", "Policies", "Evaluation"].includes(page) && !extra && (
            <div className="skeleton" />
          )}
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
