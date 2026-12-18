"""Cosine similarities, cached demo queries or online CPU inference."""
from functools import lru_cache
import os
from benchmark import DOCS, CORPUS, SIGNALS, SAMPLES, report


@lru_cache(maxsize=1)
def encoder(name, revision):
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(name, revision=revision, device="cpu", trust_remote_code=False)
    return model, model.encode(CORPUS+SIGNALS, normalize_embeddings=True)


def sparse(s):
    s = s.lower()
    return {s[i:i+3] for i in range(len(s)-2)}


def lookup(body):
    result = report()
    key = result and result["winner"]
    live = os.getenv("EMAILY_DENSE") == "1"
    if key and (body in SAMPLES or live):
        item = result["results"][key]
        if live:
            model, vectors = encoder(item["model"], item["revision"])
            scores = (vectors @ model.encode(body,normalize_embeddings=True)).tolist()
            label = key
        else:
            scores = item["demo"][SAMPLES.index(body)]
            label = key+" · záznam"
    else:
        q = sparse(body)
        scores = [len(q & s)/max(1,len(q)*len(s))**0.5 for s in map(sparse,CORPUS+SIGNALS)]
        label = "Textová shoda"
    order = sorted(range(len(DOCS)), key=lambda i:-scores[i])
    return dict(engine=label, dense=label!="Textová shoda", signal=round(max(scores[len(DOCS):]),3),
                order=[DOCS[i][0] for i in order],
                scores={d[0]:round(scores[i],3) for i,d in enumerate(DOCS)})


def classification_rules(body, search, rules, shortcut):
    """Retrieve linked routing criteria, never staff, client records or response prose."""
    by_doc={r["doc"]:r["id"] for r in rules.values() if r["doc"]}
    by_doc.update(P10="R06",P11="R06")
    ids=["R02","R03"] if shortcut else []
    query=sparse(body)
    def relevance(key):
        row=rules[key]
        terms=sparse(row["category"]+" "+row["condition"])
        lexical=len(query & terms)/max(1,len(query)*len(terms))**0.5
        semantic=max(search.get("scores",{}).get(doc,0) for doc in by_doc if by_doc[doc]==key)
        return .7*semantic+.3*lexical
    ids.extend(sorted(dict.fromkeys(by_doc.values()),key=relevance,reverse=True))
    return [dict(id=key,category=rules[key]["category"],condition=rules[key]["condition"])
            for key in list(dict.fromkeys(ids))[:3]]


def reply_lookup(body, category, product, allowed):
    """Separate, product-filtered search after assignment. No policy number in query."""
    rows=[row for row in DOCS if row[0] in allowed]
    if not rows:
        return None
    query=f"{category}. {product}. {body}"
    result=report()
    key=result and result["winner"]
    if key and os.getenv("EMAILY_DENSE")=="1":
        item=result["results"][key]
        model, vectors=encoder(item["model"],item["revision"])
        q=model.encode(query,normalize_embeddings=True)
        scores={row[0]:float(vectors[DOCS.index(row)] @ q) for row in rows}
        engine=key
    else:
        q=sparse(query)
        scores={}
        for code,title,passage in rows:
            words=sparse(title+". "+passage)
            scores[code]=len(q & words)/max(1,len(q)*len(words))**0.5
        engine="Textová shoda"
    code,title,passage=max(rows,key=lambda row:scores[row[0]])
    return dict(id=code,title=title,text=passage,score=round(scores[code],3),
                engine=engine,product=product,category=category,candidates=len(rows))
