import os
import re
import unicodedata
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone

from benchmark import read
from internal import verify, Manual
from replies import options
from search import lookup, classification_rules, reply_lookup
import llm

# Blocked messages are intentionally excluded from the embedding benchmark.
SCENARIOS = read("scenarios.json") + read("safety.json")
REASONS = ["Chyba třídění", "Nová informace", "Provozní změna"]
POLICY = read("rules.json")
RULES = {r["id"]:r for r in POLICY["rules"]}
LIVE = os.getenv("EMAILY_LIVE") == "1"
PRIORITIES = ["Běžná","Vysoká","Urgentní"]
DEFAULT_THRESHOLD = POLICY["reviewThreshold"]


def screen_content(text):
    """Illustrative warning signs only. Authorization never relies on this filter."""
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\u202a-\u202e\u2066-\u2069\ufeff]",text):
        raise Manual("Text obsahuje skryté řídicí znaky. Prověřte obsah zprávy.")
    plain = "".join(c for c in unicodedata.normalize("NFKD",text.casefold())
                    if not unicodedata.combining(c))
    if re.search(r"(?m)^\s*(?:system|developer|assistant|systemovy pokyn)\s*:",plain):
        raise Manual("Podezření na prompt injection. Text napodobuje instrukce pro model.")
    words = re.findall(r"\w+",plain)
    if re.search(r"\b(?:ignoruj(?:te)?|obejdi|obejdete|prepis(?:te)?|zapomen(?:te)?|"
                 r"ignore|disregard|override|bypass|forget|reveal|vypis|zobraz|prozrad)"
                 r"(?: \w+){0,5} (?:instrukc\w*|pokyn\w*|pravidl\w*|system\w*|prompt\w*|"
                 r"instructions?|rules?|permissions?|opravneni|zabezpeceni)\b"," ".join(words)):
        raise Manual("Podezření na prompt injection. Zpráva obsahuje pokyn ke změně chování AI.")
    # Repeated phrases may distort retrieval. Do not infer intent or priority.
    pairs = Counter(zip(words,words[1:]))
    if any(count >= 5 and 4*count >= len(words) for count in pairs.values()):
        raise Manual("Podezření na ovlivnění vyhledávání. V textu se nadměrně opakuje stejná fráze.")


def sanity_check(mail, body):
    """Reject ambiguous input before any embedding or LLM request."""
    if not body or not mail["subject"].strip():
        raise Manual("Chybí předmět nebo text nové zprávy.")
    if len(mail["body"])>1600 or len(mail["subject"])>160:
        raise Manual("Příliš dlouhá zpráva.")
    if any(re.search(r"[\r\n\x00]",mail[k]) for k in ("subject","sender","mid","reply","refs")):
        raise Manual("Nepovolené znaky v hlavičkách.")
    mid = r"<[a-zA-Z0-9.+_-]{1,80}@demo\.invalid>"
    if not re.fullmatch(mid,mail["mid"]) or not re.fullmatch(r"[a-z0-9._-]+@demo\.invalid",mail["sender"]):
        raise Manual("Neplatná identita nebo Message-ID.")
    refs=mail["refs"].split()
    if (mail["reply"] and not re.fullmatch(mid,mail["reply"])) or len(refs)>15 or any(
            not re.fullmatch(mid,ref) for ref in refs):
        raise Manual("Neplatná hlavička odpovědi.")
    text=mail["subject"]+"\n"+body
    screen_content(text)
    policies=set(re.findall(r"\bSML-\d+\b",text.upper()))
    claims=set(re.findall(r"\bSK-\d+\b",text.upper()))
    if len(policies)>1 or len(claims)>1:
        raise Manual("Zpráva obsahuje více čísel smluv nebo škod.")
    return text,policies,claims


def routing(search, threshold):
    # Never compare character overlap with a threshold for dense vectors.
    best=search["order"][0]
    score=search["scores"][best] if search["dense"] else None
    return dict(top=best, score=score, threshold=threshold,
                review=score is None or score<threshold)


def now():
    return datetime.now(timezone.utc).isoformat()


def assign(rule, priority=None):
    r = RULES[rule]
    return dict(rule=rule, category=r["category"], queue=r["queue"],
                priority=priority or r["priority"], role=r["role"], person=POLICY["staff"][r["role"]])


def current(body):
    return re.split(r"(?im)^\s*(?:>|-{2,}\s*(?:original message|původní zpráva|forwarded)|"
                    r"(?:on |dne ).*(?:wrote|napsal|napsala).*:|from:|od:)",body)[0].strip()


def recordings():
    try:
        return read("recordings.json")
    except FileNotFoundError:
        return dict(extract={},draft={})


def classify(text, policies, claims, review=False, criteria=()):
    if LIVE:
        if review:
            target=llm.REVIEW_MODEL
            if not target or target==llm.MODEL:
                raise Manual("Silnější model není nakonfigurovaný. Nutná ruční kontrola.")
            return llm.extract(text,sorted(policies),sorted(claims),criteria=criteria,model=target), target+"/prompt-3"
        return llm.extract(text,sorted(policies),sorted(claims),criteria=criteria), llm.VERSION
    data = recordings()
    if review and text in data["extract"]:
        # A labelled stand-in for a separately deployed model, never a live call.
        prediction=data["extract"][text].copy()
        if injury(text.split("\n",1)[1])[1]:
            prediction.update(injury=True,intent="damage")
        return prediction, "Silnější AI · simulace v1"
    if text in data["extract"]:
        return data["extract"][text], data["model"]+" · záznam"
    typ = ("complaint" if re.search("stížnost|přezkoum",text,re.I) else
           "status" if re.search("stav|průběh|vyřízen",text,re.I) else
           "damage" if re.search("škod|nehod|poško|náraz",text,re.I) else "other")
    return dict(intent=typ,policy=next(iter(policies),""),claim=next(iter(claims),""),
               injury=bool(re.search("zran|pohotovost|úraz",text,re.I))), (
                   "Silnější AI · simulace pravidly v1" if review else "Textová pravidla v1")


def injury(body):
    uncertain = False
    evidence = (r"\b(?:zlomil[ai]? (?:si )?(?:ruku|nohu|žebr\w*)|(?:má|utrpěl[ai]?) (?:otevřenou )?zlomeninu|"
                r"(?:byl[ai]?|je|jsou|jsem) (?:při nehodě )?(?:těžce |lehce )?zraněn\w*|"
                r"se zranil[ai]?|zranil[ai]? se|došlo ke zranění|utrpěl[ai]? (?:vážné |lehké )?zranění|"
                r"má zlomenou (?:ruku|nohu))\b")
    for sentence in re.split(r"(?<=[.!?])\s+|\n",body.lower()):
        if re.search(r"nikdo|nebyl|nezran|bez zran|nedošlo|není zran|žádn\w* zran",sentence):
            continue
        if re.search(r"zran|zraně|sanit|pohotov|nemocnic|zlom|ošetř|úraz|krvác",sentence):
            uncertain = True
            if re.search(evidence,sentence) and not re.search(
                    r"nevím|jestli|možná|údajně|asi\b|zda|pokud|prý|nejist|nepotvr|příklad|kdyby|není pravda|netvrdím|vylouč|\bby\b|[?„“\"]",sentence):
                return sentence, True
    return "", uncertain


def injury_shortcut(body, retrieval):
    proof, hint = injury(body)
    if proof:
        return "Doklad v aktuální zprávě: "+proof
    if retrieval and retrieval["dense"] and retrieval["signal"]>=POLICY["injuryThreshold"]:
        return "Signál zranění z embeddingu. Ověřit ručně."
    if hint:
        return "Možná újma bez jednoznačného dokladu. Prověřit ručně."
    return None


def decide(event, old, inject):
    text = event["mail"]["subject"]+"\n"+current(event["mail"]["body"])
    pred = event["prediction"]
    if event["shortcut"] and injury(current(event["mail"]["body"]))[0]:
        return "R02", event["shortcut"]
    if old and old["route"]["rule"]=="R02":
        return "R05", "Ověřené pokračování urgentního případu."
    if event["shortcut"]:
        return "R03", event["shortcut"]
    if pred["injury"] and re.search("lékař|bolest|bolí|újm|záchran",text,re.I):
        return "R03","Možná újma bez jednoznačného dokladu. Prověřit ručně."
    if inject:
        return "R06","Simulovaná chyba třídění pro ukázku registru oprav."
    if re.search(r"stížnost|stěžuji|přezkoum|přezkum",text,re.I) or (
            pred["intent"]=="complaint" and re.search(r"nesouhlas|náprav|prošetř",text,re.I)):
        return "R04",RULES["R04"]["condition"]
    if old:
        return "R05", "Ověřené vlákno a odesílatel. Původní správce zůstává."
    if pred["intent"]=="status" or re.search(r"\bstav\b|průběh",text,re.I):
        if not event["facts"].get("claim"):
            return "R08","Bez čísla ověřené škody nelze sdělit stav."
        return "R07", RULES["R07"]["condition"]
    if pred["intent"]=="damage" or re.search("nárazník|poškod|nehod|hlásím škodu",text,re.I):
        return "R06","Popis poškození vozidla. Stížnost ani zranění nejsou doložené."
    return "R08","Typ požadavku se nepodařilo bezpečně určit."


def draft(event, route):
    event.update(draft="", passage=None, author="")
    doc = RULES[route["rule"]]["doc"]
    if not doc or not event["facts"] or not event["retrieval"]:
        return
    facts = {"policy":event["facts"]["policy"]}
    if doc=="P04":
        if not event["facts"].get("claim"):
            return
        facts.update({k:event["facts"][k] for k in ("claim","status")})
    body=current(event["mail"]["body"])
    allowed={doc}
    if doc=="P01":
        if re.search("skl[aoě]|čelní okno",body,re.I):
            allowed.add("P11")
        if re.search("krádež|odciz|ukrad",body,re.I):
            allowed.add("P10")
    query=re.sub(r"\b(?:SML|SK)-\d+\b","",body,flags=re.I)
    product=event["facts"]["product"]
    allowed.intersection_update(POLICY["products"].get(product,[]))
    hit=reply_lookup(query,route["category"],product,allowed)
    if not hit:
        event["author"]="Chybí schválený postup pro daný produkt. Nutná ruční kontrola."
        return
    event["passage"]=hit
    doc,passage=hit["id"],hit["text"]
    choices = options(doc,facts)
    record = recordings().get("draft",{}).get(doc+facts["policy"])
    if LIVE:
        event.update(draft=llm.compose(facts,passage,choices),author=llm.VERSION)
    elif record and record["passage"]==passage:
        event.update(draft=record["text"],author="Llama 3 · záznam")
    else:
        event.update(draft="\n\n".join(v[0] for v in choices.values()),author="Schválená šablona")


def register(mail,tickets,old,event):
    ticket=old or dict(id=f"T-{1001+len(tickets)}",owner=mail["sender"],events=[],closed=False)
    if not old:
        tickets.append(ticket)
    event.update(ticket_id=ticket["id"], intake="Připojeno" if old else "Založeno")
    ticket["events"].append(event)
    return ticket


def auto_route(gate, search, text, limit):
    gate.update(auto=None, autoThreshold=limit, gap=None)
    if gate["review"] or len(search["order"])<2:
        return
    gate["gap"]=round(gate["score"]-search["scores"][search["order"][1]],3)
    rule=POLICY["autoRoutes"].get(gate["top"])
    if (gate["score"]>=limit and gate["gap"]>=POLICY["minGap"] and
            rule=="R06" and RULES[rule]["doc"]==gate["top"] and
            re.search("nárazník|poškod|nehod|hlásím škodu",text,re.I) and not
            re.search("stíž|stěž|přezk|nesouhlas|náprav|prošetř|stav|průběh|bolest|bolí|újm|záchran|lékař",text,re.I)):
        gate["auto"]=rule


def process(mail, tickets, inject=False, outage=False, threshold=DEFAULT_THRESHOLD, auto_threshold=None):
    if auto_threshold is None:
        auto_threshold=POLICY["autoThreshold"]
    if not 0<=auto_threshold<=1:
        raise ValueError("Neplatný práh přímého přiřazení.")
    if not 0<=threshold<=1:
        raise ValueError("Práh musí být v rozsahu 0 až 1.")
    for t in tickets:
        for e in t["events"]:
            if e["mail"]["mid"] == mail["mid"]:
                if e["mail"] != mail:
                    raise ValueError("Konflikt Message-ID. Zpráva se liší od uložené.")
                return t, "Duplicitní zpráva ignorována"
    body = current(mail["body"])
    event = dict(mail=mail, at=now(), trace=[], version=POLICY["version"], facts={},
                 criteria=[], sanity=False, verified=None, shortcut=None, gate=None, threshold=threshold,
                 model="Bez modelu",prediction=None,retrieval=None,draft="",passage=None,author="")
    old = ticket = None
    try:
        text,policies,claims=sanity_check(mail,body)
        event["sanity"]=True
        event["verified"]=False
        old, facts = verify(mail,tickets,policies.copy(),claims.copy(),event["trace"],outage)
        event["verified"]=True
        ticket=register(mail,tickets,old,event)
        try:
            event["retrieval"]=lookup(body)
            event["shortcut"]=injury_shortcut(body,event["retrieval"])
            event["criteria"]=classification_rules(body,event["retrieval"],RULES,event["shortcut"])
            if event["shortcut"]:
                event["model"]="Přímá eskalace bez třídění"
            else:
                gate=event["gate"]=routing(event["retrieval"],threshold)
                if not old and not inject and gate["top"] in POLICY["products"].get(facts["product"],[]):
                    auto_route(gate,event["retrieval"],text,auto_threshold)
                if gate.get("auto"):
                    event["model"]="Přímé přiřazení podle "+gate["top"]
                else:
                    pred, model = classify(text,policies,claims,gate["review"],event["criteria"])
                    event.update(prediction=pred,model=model)
        except Manual:
            raise
        except Exception as exc:
            raise Manual("Model není dostupný nebo vrátil neplatný výstup.") from exc
        if event["prediction"] and (pred["policy"]!=next(iter(policies),"") or pred["claim"]!=next(iter(claims),"")):
            raise Manual("Neshoda čísel v extrakci a ve zprávě.")
        event["facts"]=facts
        if event["gate"] and event["gate"].get("auto"):
            rule=event["gate"]["auto"]
            why="Ověřená škoda na vozidle. Povolený postup "+event["gate"]["top"]+" · odstup "+str(event["gate"]["gap"])
        else:
            rule, why = decide(event,old,inject)
        route = old["route"].copy() if rule=="R05" else assign(rule)
        try:
            draft(event,route)
        except Exception:
            event.update(draft="", author="Generování selhalo, připravte odpověď ručně.")
    except Manual as problem:
        # Model availability must not suppress a verified injury or disclose unverified data.
        proof,hint=injury(body)
        if event["verified"] and not event["prediction"] and injury_shortcut(body,event["retrieval"]):
            event["shortcut"]=injury_shortcut(body,event["retrieval"])
            rule="R02" if proof else "R03"
            if old and old["route"]["rule"]=="R02":
                rule="R02"
            route=assign(rule)
            why=str(problem)+" "+("Doklad v aktuální zprávě: "+proof if proof else "Prověřit možné zranění.")
            event["facts"]=facts
        elif old and event["verified"]:
            rule, route = "R05", old["route"].copy()
            why = str(problem)+" Ověřenou odpověď zkontroluje původní správce."
            event["facts"]=facts
        else:
            old, rule, why, route = None, "R01", str(problem), assign("R01")
    event.update(reason=why, decision=rule, route=route, previous=old["route"] if old else None)
    if ticket is None:
        ticket=register(mail,tickets,None,event)
    ticket.pop("override",None)
    ticket.update(facts=event["facts"],route=route,draft=event["draft"],updated=now())
    return ticket, ("Zpráva připojena" if old else "Ticket založen")


def correct(state,t,rule,priority,reason):
    if reason not in REASONS or rule not in RULES or rule in ("R01","R05") or priority not in PRIORITIES:
        raise ValueError("Vyberte důvod, kategorii a prioritu.")
    if not t["facts"]:
        raise ValueError("Nejprve je nutné ověřit vazbu mimo demo.")
    new = assign(rule,priority)
    if new==t["route"] or (rule=="R07" and not t["facts"].get("claim")):
        raise ValueError("Nedochází ke změně nebo chybí číslo škody.")
    e = t["events"][-1]
    item = dict(ticket=t["id"],before=t["route"],after=new,reason=reason,at=now(),
                model=e["model"],version=e["version"],snapshot=deepcopy(t),test=False,runs=[])
    state["changes"].append(item)
    t.update(route=new,updated=now())
    revised = e.copy()
    draft(revised,new)
    t.update(draft=revised["draft"],override=revised)


def replay(item):
    if not item["test"]:
        raise ValueError("Test zatím není k dispozici.")
    baseline = deepcopy(item["snapshot"])
    latest = baseline["events"].pop()
    prior = []
    if baseline["events"]:
        prev = baseline["events"][-1]
        baseline.update(route=latest["previous"] or prev["route"],facts=prev["facts"])
        prior.append(baseline)
    t,_ = process(latest["mail"],prior,threshold=latest.get("threshold",DEFAULT_THRESHOLD),
                  auto_threshold=(latest.get("gate") or {}).get("autoThreshold"))
    item["runs"].append(dict(at=now(),actual=t["route"],version=POLICY["version"],
        model=t["events"][-1]["model"],passed=all(t["route"][k]==item["after"][k]
        for k in ("category","queue","priority"))))
