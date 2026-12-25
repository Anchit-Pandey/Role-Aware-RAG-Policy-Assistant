import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = "http://localhost:8000";

async function call(path, token, options = {}) {
  const r = await fetch(API + path, {
    ...options,
    headers: { ...(token && { Authorization: `Bearer ${token}` }), ...options.headers },
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || "Request failed");
  return data;
}
const json = (body) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function App() {
  const [auth, setAuth] = useState(null);
  const [msgs, setMsgs] = useState([]);
  const [docs, setDocs] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [session, setSession] = useState(() => String(Date.now()));

  const run = async (fn) => {
    setBusy(true); setError("");
    try { await fn(); } catch (e) { setError(e.message); }
    setBusy(false);
  };
  const load = async () => setDocs(await call("/documents", auth.token));
  useEffect(() => { if (auth) run(load); }, [auth]);

  const submit = (fn) => (e) => {
    e.preventDefault();
    const form = e.target;
    run(async () => { await fn(new FormData(form)); form.reset(); });
  };

  if (!auth) return (
    <>
      <h1>Policy desk</h1>
      <form onSubmit={submit(async (f) => setAuth(await call("/login", null, json(Object.fromEntries(f)))))}>
        <input name="username" placeholder="admin, hr or employee" required />
        <input name="password" type="password" placeholder="Password" required />
        <button>Sign in</button>
      </form>
      <p role="alert">{error}</p>
    </>
  );

  const ask = submit(async (f) => {
    const question = f.get("q");
    const res = await call("/chat", auth.token, json({ question, session }));
    setMsgs((m) => [...m, { you: true, answer: question }, res]);
  });

  return (
    <>
      <h1>Policy desk</h1>
      <p>Signed in as {auth.role}{" "}
        <button onClick={() => { setAuth(null); setMsgs([]); setDocs([]); setSession(String(Date.now())); }}>Sign out</button></p>
      <details>
        <summary>Documents ({docs.length})</summary>
        {docs.map((d) => (
          <div key={d.id}>
            {d.name} (v{d.version}, {d.visibility}){" "}
            {auth.role === "admin" && <>
              <label>Replace <input type="file" accept=".pdf" onChange={(e) => {
                const body = new FormData();
                body.append("file", e.target.files[0]);
                run(async () => { await call(`/documents/${d.id}`, auth.token, { method: "PUT", body }); await load(); });
              }} /></label>
              <button onClick={() => run(async () => { await call(`/documents/${d.id}`, auth.token, { method: "DELETE" }); await load(); })}>Delete</button>
            </>}
          </div>
        ))}
        {auth.role === "admin" && (
          <form onSubmit={submit(async (body) => { await call("/documents", auth.token, { method: "POST", body }); await load(); })}>
            <input type="file" name="file" accept=".pdf" required />
            <select name="visibility"><option value="all">Everyone</option><option value="hr">HR and admin</option><option value="admin">Admin only</option></select>
            <button>Upload</button>
          </form>
        )}
      </details>
      {msgs.map((m, i) => (
        <div key={i} className={m.you ? "msg you" : "msg"}>
          {m.answer}
          <div>{m.sources?.map((s) => <span className="src" key={s.n}>[{s.n}] {s.name}, page {s.page}</span>)}</div>
        </div>
      ))}
      <p role="alert">{busy ? "Working…" : error}</p>
      <form onSubmit={ask}>
        <input name="q" placeholder="Ask about your documents" required />
        <button disabled={busy}>Ask</button>
      </form>
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
