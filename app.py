import json
import os
import re
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from flask import Flask, render_template, request, abort, redirect, url_for, session, flash
from benchmark import report, ROOT, DOCS
from workflow import (process, correct, replay, now, POLICY, RULES, REASONS,
                      SCENARIOS, PRIORITIES, LIVE, DEFAULT_THRESHOLD)

app = Flask(__name__,static_folder="static")
app.config.update(DATABASE=ROOT/".runtime"/"cases.sqlite",SECRET_KEY=secrets.token_bytes(32),
                  MAX_CONTENT_LENGTH=32768,SESSION_COOKIE_SAMESITE="Strict",
                  TRUSTED_HOSTS=["127.0.0.1","localhost"])


def connect():
    db = Path(app.config["DATABASE"])
    db.parent.mkdir(exist_ok=True,parents=True)
    conn = sqlite3.connect(db,timeout=240)
    conn.execute("CREATE TABLE IF NOT EXISTS demo(id INTEGER PRIMARY KEY, payload TEXT)")
    return conn


def load(conn):
    row = conn.execute("SELECT payload FROM demo WHERE id=1").fetchone()
    return json.loads(row[0]) if row else dict(tickets=[],changes=[])


@app.after_request
def headers(response):
    response.headers["Content-Security-Policy"] = ("default-src 'self'; frame-ancestors 'none'; "
                                                   "base-uri 'none'; form-action 'self'; object-src 'none'")
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    return response


@app.get("/")
def index():
    with closing(connect()) as conn:
        state = load(conn)
    session.setdefault("token",secrets.token_urlsafe())
    tickets = sorted(state["tickets"],key=lambda t:t["updated"],reverse=True)
    selected = next((t for t in tickets if t["id"]==request.args.get("id")),tickets[0] if tickets else None)
    used = {e["mail"]["mid"] for t in tickets for e in t["events"]}
    results=report()
    examples=[]
    risk_score=None
    if results and results["winner"]:
        vectors=results["results"][results["winner"]]["demo"]
        examples=[round(max(row[:len(DOCS)]),3) for row in vectors[:1]]
        risk_score=round(max(vectors[1][len(DOCS):]),3)
    return render_template("index.html", tickets=tickets, ticket=selected,used=used,
            auto_threshold=session.get("auto_threshold",POLICY["autoThreshold"]),
            threshold=session.get("threshold",DEFAULT_THRESHOLD),examples=examples,risk_score=risk_score,
            changes=state["changes"],page=request.args.get("page","desk"),
            rules=POLICY,scenarios=SCENARIOS,priorities=PRIORITIES,reasons=REASONS,
            live=LIVE,report=results,mid="<"+secrets.token_hex(6)+"@demo.invalid>")


def custom(form):
    mail={k:form.get(k,"").strip() for k in SCENARIOS[0]["mail"]}
    if not re.fullmatch(r"[a-z0-9._-]+@demo\.invalid",mail["sender"]):
        raise ValueError("Použijte fiktivní adresu @demo.invalid.")
    if not re.fullmatch(r"<[a-zA-Z0-9.+_-]{1,80}@demo\.invalid>",mail["mid"]):
        raise ValueError("Neplatné Message-ID.")
    if not mail["body"] or not mail["subject"] or len(mail["body"])>1600 or len(mail["subject"])>160:
        raise ValueError("Vyplňte předmět a zprávu do 1 600 znaků.")
    return mail


@app.post("/action")
def change():
    f=request.form
    if not session.get("token") or not secrets.compare_digest(session["token"],f.get("token","")):
        abort(403)
    op=f["op"]
    page="desk"
    tid=f.get("id","")
    try:
        with closing(connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            state=load(conn)
            if op=="reset":
                state=dict(tickets=[],changes=[])
                session.pop("threshold",None)
                session.pop("auto_threshold",None)
                message="Demo připraveno od začátku"
            elif op in ("new","scenario"):
                i=int(f["scenario"]) if op=="scenario" else -1
                if op=="scenario" and not 0<=i<len(SCENARIOS):
                    abort(400)
                mail=SCENARIOS[i]["mail"] if i>=0 else custom(f)
                raw=f.get("threshold",str(session.get("threshold",DEFAULT_THRESHOLD)))
                if not re.fullmatch(r"0(?:\.\d{1,3})?|1(?:\.0{1,3})?",raw):
                    raise ValueError("Práh musí být v rozsahu 0 až 1, nejvýše na tři desetinná místa.")
                upper=f.get("auto_threshold",str(session.get("auto_threshold",POLICY["autoThreshold"])))
                if not re.fullmatch(r"0(?:\.\d{1,3})?|1(?:\.0{1,3})?",upper):
                    raise ValueError("Neplatný práh přímého přiřazení.")
                threshold=float(raw)
                ticket,message=process(mail,state["tickets"],inject=i==2,outage=i==6,threshold=threshold,auto_threshold=float(upper))
                session["auto_threshold"]=float(upper)
                session["threshold"]=threshold
                tid=ticket["id"]
            elif op=="test":
                page="quality"
                item=state["changes"][int(f["index"])]
                replay(item)
                message="Test prošel" if item["runs"][-1]["passed"] else "Test neprošel"
            else:
                t=next((x for x in state["tickets"] if x["id"]==tid),None)
                if not t or t["closed"] or f.get("revision")!=t["updated"]:
                    raise ValueError("Ticket se změnil nebo je uzavřený. Obnovte stránku.")
                if op=="save" and t["facts"] and len(f["draft"])<=4000:
                    t.update(draft=f["draft"],updated=now())
                    message="Koncept uložen. Nic se neodeslalo."
                elif op=="correct":
                    correct(state,t,f["rule"],f["priority"],f["reason"])
                    message="Přeřazení uloženo do registru oprav"
                elif op=="close":
                    t.update(closed=True,updated=now())
                    for item in state["changes"]:
                        if item["ticket"]==tid and item["reason"]==REASONS[0]:
                            item["test"]=True
                            page="quality"
                    message="Ticket uzavřen"
                else:
                    abort(400)
            conn.execute("INSERT OR REPLACE INTO demo VALUES(1,?)",(json.dumps(state),))
    except (ValueError,IndexError) as err:
        message=str(err)
    flash(message)
    return redirect(url_for("index",id=tid,page=page),303)


if __name__=="__main__":
    app.run(host="127.0.0.1",port=int(os.getenv("PORT","5097")),debug=False)
