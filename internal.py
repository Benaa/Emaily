"""Fictional, in-process WSGI service. Never mounted on the public app."""
import re
from flask import Flask, request, abort

CLIENTS = {"jana@demo.invalid":"Jana Horská", "marek@demo.invalid":"Marek Jarní"}
POLICIES = {"SML-1042":("jana@demo.invalid","Havarijní pojištění"),
            "SML-1077":("marek@demo.invalid","Povinné ručení")}
CLAIMS = {"SK-208":("SML-1077","V šetření"), "SK-105":("SML-1042","Čeká na podklady")}


class Manual(Exception):
    pass


def service(tickets, principal, outage=False):
    app = Flask("internal", static_folder=None)

    @app.before_request
    def guard():
        if outage:
            abort(503)
        if principal not in CLIENTS:
            abort(403)

    def owned(key):
        if POLICIES.get(key, (None,))[0] != principal:
            abort(403)

    @app.get("/api/clients/me")
    def client():
        return dict(client=CLIENTS[principal])

    @app.get("/api/policies/<key>")
    def policy(key):
        owned(key)
        return dict(policy=key, product=POLICIES[key][1])

    @app.get("/api/claims/<key>")
    def claim(key):
        if key not in CLAIMS:
            abort(403)
        pid, status = CLAIMS[key]
        owned(pid)
        return dict(policy=pid, claim=key, status=status)

    @app.get("/api/tickets/by-message")
    def ticket():
        for t in tickets:
            if any(e["mail"]["mid"] == request.args["mid"] for e in t["events"]):
                if t["owner"] != principal or t["closed"] or not t["facts"]:
                    abort(403)
                return dict(id=t["id"])
        abort(404)

    return app.test_client()


def verify(mail, tickets, policies, claims, trace, outage):
    api = service(tickets, mail["sender"], outage)

    def get(path, **args):
        resp = api.get("/api/"+path, query_string=args)
        trace.append(f"GET /api/{path} · {resp.status_code}")
        if resp.status_code == 503:
            raise Manual("Interní API je nedostupné.")
        if resp.status_code != 200:
            raise Manual("Vazbu na ticket nebo oprávnění k údajům nelze ověřit.")
        return resp.get_json()

    refs = set((mail["reply"]+" "+mail["refs"]).split())
    if len(refs)>15:
        raise Manual("Příliš mnoho odkazů na zprávy.")
    matches = {get("tickets/by-message", mid=mid)["id"] for mid in sorted(refs)}
    if len(matches)>1:
        raise Manual("Hlavičky odkazují na různé tickety.")
    old = next((t for t in tickets if t["id"] in matches), None)
    if not old and re.match(r"^\s*(re|odp|fw|fwd)\s*(?:\[\d+\])?\s*:",mail["subject"],re.I):
        raise Manual("Odpověď nemá ověřitelné hlavičky vlákna.")
    if old:
        policies.add(old["facts"]["policy"])
        if old["facts"].get("claim"):
            claims.add(old["facts"]["claim"])
    if len(claims)>1:
        raise Manual("Neshodují se čísla škod.")
    facts = {}
    if claims:
        facts = get("claims/"+next(iter(claims)))
        policies.add(facts["policy"])
    if len(policies)!=1:
        raise Manual("Chybí jednoznačná vazba na smlouvu.")
    return old, facts | get("policies/"+next(iter(policies))) | get("clients/me")
