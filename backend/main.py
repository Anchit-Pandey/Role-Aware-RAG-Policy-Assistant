import os, time, hmac
import jwt
from fastapi import FastAPI, Depends, HTTPException, UploadFile, Form, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import db, rag

db.init()
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])
SECRET = os.environ["JWT_SECRET"]

class Login(BaseModel):
    username: str
    password: str

class Chat(BaseModel):
    question: str
    session: str

def user(authorization: str = Header("")):
    try:
        return jwt.decode(authorization.removeprefix("Bearer "), SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Please sign in again")

def admin(u=Depends(user)):
    if u["role"] != "admin":
        raise HTTPException(403, "Admins only")
    return u

@app.post("/login")
def login(body: Login):
    rows = db.query("SELECT * FROM users WHERE username=%s", (body.username,))
    if not rows or not hmac.compare_digest(rows[0]["pw"], db.hash_pw(body.password, body.username)):
        raise HTTPException(401, "Wrong username or password")
    token = jwt.encode({"sub": body.username, "role": rows[0]["role"],
                        "exp": int(time.time()) + 8 * 3600}, SECRET, algorithm="HS256")
    return {"token": token, "role": rows[0]["role"]}

@app.post("/chat")
def chat(body: Chat, u=Depends(user)):
    past = db.query("""SELECT role, content FROM messages WHERE username=%s AND session=%s
        ORDER BY id DESC LIMIT 6""", (u["sub"], body.session))
    history = "\n".join(f"{m['role']}: {m['content']}" for m in reversed(past))
    out = rag.graph.invoke({"question": body.question, "role": u["role"], "history": history})
    for role, content in (("user", body.question), ("assistant", out["answer"])):
        db.query("INSERT INTO messages(username,session,role,content) VALUES (%s,%s,%s,%s)",
                 (u["sub"], body.session, role, content))
    return {"answer": out["answer"], "sources": out["sources"]}

@app.get("/documents")
def documents(u=Depends(user)):
    return db.query("SELECT * FROM documents WHERE visibility = ANY(%s) ORDER BY id",
                    (rag.ACCESS[u["role"]],))

def read(file: UploadFile):
    try:
        return rag.extract(file.file.read())
    except Exception as e:
        raise HTTPException(400, f"Could not read PDF: {e}")

@app.post("/documents")
def upload(file: UploadFile, visibility: str = Form("all"), u=Depends(admin)):
    if visibility not in rag.ACCESS["admin"]:
        raise HTTPException(400, "Invalid visibility")
    parts = read(file)
    doc = db.query("INSERT INTO documents(name,visibility) VALUES (%s,%s) RETURNING *",
                   (file.filename, visibility))[0]
    try:
        rag.index(doc["id"], doc["name"], visibility, 1, parts)
    except Exception:
        delete(doc["id"], u)
        raise
    return doc

def chunk_ids(doc_id):
    return [r["id"] for r in db.query("SELECT id FROM chunks WHERE document_id=%s", (doc_id,))]

@app.put("/documents/{doc_id}")
def update(doc_id: int, file: UploadFile, u=Depends(admin)):
    rows = db.query("SELECT * FROM documents WHERE id=%s", (doc_id,))
    if not rows:
        raise HTTPException(404, "Document not found")
    parts, old, version = read(file), chunk_ids(doc_id), rows[0]["version"] + 1
    rag.index(doc_id, file.filename, rows[0]["visibility"], version, parts)
    rag.remove(old)
    db.query("UPDATE documents SET name=%s, version=%s WHERE id=%s",
             (file.filename, version, doc_id))
    return {"ok": True}

@app.delete("/documents/{doc_id}")
def delete(doc_id: int, u=Depends(admin)):
    rag.remove(chunk_ids(doc_id))
    db.query("DELETE FROM documents WHERE id=%s", (doc_id,))
    return {"ok": True}
