#!/usr/bin/env python3
"""Outil de mise à jour de l'agenda Clave Salsa.

  agenda.py avance  [AAAA-MM-JJ]                retire les dates passées, avance les soirées régulières
  agenda.py fusionne FICHIER.json [AAAA-MM-JJ]  applique {"ajouts": [...], "modifs": {id: {champ: valeur}}, "retraits": [id]}
  agenda.py controle [AAAA-MM-JJ]               vérifie les données, code de sortie 1 en cas d'erreur

La date vaut aujourd'hui (heure de Paris) par défaut. Voir METHODE.md.
"""
import calendar
import datetime as dt
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

DATA = Path(__file__).resolve().parents[2] / "clave-salsa" / "data"
DEPTS = {
    "01": "Ain", "03": "Allier", "07": "Ardèche", "15": "Cantal", "26": "Drôme", "38": "Isère", "42": "Loire",
    "43": "Haute-Loire", "63": "Puy-de-Dôme", "69": "Rhône", "73": "Savoie", "74": "Haute-Savoie",
    "75": "Paris", "77": "Seine-et-Marne", "78": "Yvelines", "91": "Essonne", "92": "Hauts-de-Seine",
    "93": "Seine-Saint-Denis", "94": "Val-de-Marne", "95": "Val-d'Oise",
}
TYPES = {"soirée", "festival", "stage", "initiation", "concert"}
STYLES = {"salsa", "salsa cubaine", "salsa portoricaine", "bachata", "kizomba", "rueda", "son", "timba", "zouk", "merengue"}
CHAMPS = ["title", "type", "styles", "date", "end_date", "start_time", "recurrence", "venue", "address", "city",
          "department", "dept_code", "lat", "lng", "geo_precision", "price", "price_min", "organizer", "description",
          "source_url", "source_name", "confidence", "id", "added_on"]
PARIS = ZoneInfo("Europe/Paris")


def lire(nom):
    return json.loads((DATA / nom).read_text(encoding="utf-8"))


def ecrire(nom, valeur):
    (DATA / nom).write_text(json.dumps(valeur, ensure_ascii=False, indent=1), encoding="utf-8")


def norme(s):
    s = unicodedata.normalize("NFD", s.replace("œ", "oe").replace("Œ", "oe"))
    return re.sub(r"[^a-z0-9]+", "-", s.encode("ascii", "ignore").decode().lower()).strip("-")


def tombe(jour, rec):
    """Vrai si la règle de récurrence donne ce jour. weekday : 0 = dimanche, comme en JavaScript."""
    if jour.isoweekday() % 7 != rec["weekday"]:
        return False
    if rec["freq"] == "weekly":
        return True
    if rec["nth"] == -1:
        return jour.day + 7 > calendar.monthrange(jour.year, jour.month)[1]
    return (jour.day - 1) // 7 + 1 == rec["nth"]


def prochaine(ev, depuis):
    rec, exclues = ev["recurrence"], ev.get("exdates") or []
    jour = dt.date.fromisoformat(max(depuis, ev["date"]))
    for _ in range(400):
        s = jour.isoformat()
        if rec.get("until") and s > rec["until"]:
            return None
        if tombe(jour, rec) and s not in exclues:
            return s
        jour += dt.timedelta(days=1)
    return None


def sauver(evs, auj):
    """Trie par région puis par date, et met meta.json à jour."""
    idf = {"75", "77", "78", "91", "92", "93", "94", "95"}
    evs.sort(key=lambda e: (e["dept_code"] in idf, e["date"], e["id"]))
    ecrire("events.json", evs)
    meta = lire("meta.json")
    jour = dt.date.fromisoformat(auj)
    meta["updated_at"] = dt.datetime.now(PARIS).isoformat(timespec="seconds")
    meta["count"] = len(evs)
    meta["next_update"] = (jour + dt.timedelta(days=7 - jour.weekday())).isoformat()
    ecrire("meta.json", meta)


def avance(auj):
    garde, retires = [], []
    for ev in lire("events.json"):
        if ev.get("exdates"):
            ev["exdates"] = [d for d in ev["exdates"] if d >= auj]
            if not ev["exdates"]:
                del ev["exdates"]
        if ev.get("recurrence"):
            suivante = prochaine(ev, auj)
            if suivante:
                ev["date"] = suivante
        else:
            suivante = (ev.get("end_date") or ev["date"]) >= auj
        (garde if suivante else retires).append(ev)
    sauver(garde, auj)
    print(f"{len(garde)} gardés, {len(retires)} retirés")
    for ev in retires:
        print("  -", ev["id"])


def fusionne(fichier, auj):
    lot = json.loads(Path(fichier).read_text(encoding="utf-8"))
    evs = {e["id"]: e for e in lire("events.json")}
    villes = {(norme(c[0]), c[1]): c for c in lire("communes.json")}
    for i in lot.get("retraits", []):
        del evs[i]
    for i, champs in lot.get("modifs", {}).items():
        ev = evs[i]
        verrous = set(ev.get("locked_fields") or [])
        if verrous & champs.keys():
            sys.exit(f"{i} : champs verrouillés {sorted(verrous & champs.keys())}")
        if "exdates" in champs:
            champs = {**champs, "exdates": sorted(set(ev.get("exdates") or []) | set(champs["exdates"]))}
        ev.update(champs)
    for n in lot.get("ajouts", []):
        ev = {c: n.get(c) for c in CHAMPS}
        if ev["lat"] is None:
            c = villes.get((norme(n["city"]), n["dept_code"]))
            if not c:
                sys.exit(f"Commune inconnue, donner lat et lng : {n['city']} ({n['dept_code']})")
            ev["lat"], ev["lng"] = c[2], c[3]
        ev["department"] = DEPTS[n["dept_code"]]
        ev["geo_precision"] = n.get("geo_precision") or ("lieu" if n.get("address") else "ville")
        ev["added_on"] = auj
        fin = "rec" if n.get("recurrence") else n["date"]
        ev["id"] = f"{norme(n['title'])[:50]}-{norme(n['city'])}-{fin}"
        if n.get("exdates"):
            ev["exdates"] = n["exdates"]
        if ev["id"] in evs:
            sys.exit(f"Déjà présent : {ev['id']}")
        evs[ev["id"]] = ev
    sauver(list(evs.values()), auj)
    print(f"{len(lot.get('ajouts', []))} ajouts, {len(lot.get('modifs', {}))} modifications, {len(lot.get('retraits', []))} retraits")


def controle(auj):
    evs, erreurs = lire("events.json"), []
    for i, n in Counter(e["id"] for e in evs).items():
        if n > 1:
            erreurs.append(f"{i} : identifiant en double")
    for e in evs:
        def ko(message):
            erreurs.append(f"{e['id']} : {message}")
        for c in CHAMPS:
            if c not in e:
                ko(f"champ {c} absent")
        for c in ("title", "city", "description", "source_name"):
            if not e.get(c):
                ko(f"{c} vide")
        if DEPTS.get(e["dept_code"]) != e["department"]:
            ko("département incohérent")
        if e["type"] not in TYPES or not e["styles"] or set(e["styles"]) - STYLES:
            ko(f"type ou styles inconnus {e['type']} {e['styles']}")
        if e["confidence"] not in ("haute", "moyenne"):
            ko("confidence inconnue")
        if e.get("start_time") and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", e["start_time"]):
            ko("heure invalide")
        if not str(e["source_url"]).startswith("https://"):
            ko("source sans https")
        if not (44 < e["lat"] < 49.5 and 1.4 < e["lng"] < 7.3):
            ko("coordonnées hors zone")
        if e.get("price_min") is not None and not isinstance(e["price_min"], (int, float)):
            ko("price_min non numérique")
        dt.date.fromisoformat(e["date"])
        if e.get("recurrence"):
            if prochaine(e, auj) != e["date"]:
                ko(f"date {e['date']} différente de la prochaine occurrence")
        elif (e.get("end_date") or e["date"]) < auj:
            ko("date passée")
    if lire("meta.json")["count"] != len(evs):
        erreurs.append("meta.json : count faux")
    # Doublons probables : même lieu, même jour, deux fiches ponctuelles ou une ponctuelle sur une régulière.
    for a in evs:
        for b in evs:
            if a["id"] < b["id"] and a["venue"] and a["venue"] == b["venue"] and a["city"] == b["city"]:
                unique, autre = (a, b) if not a.get("recurrence") else (b, a)
                if unique.get("recurrence"):
                    continue
                jour = dt.date.fromisoformat(unique["date"])
                meme = (tombe(jour, autre["recurrence"]) and unique["date"] not in (autre.get("exdates") or [])
                        and autre["date"] <= unique["date"]) if autre.get("recurrence") else autre["date"] == unique["date"]
                if meme:
                    print(f"À vérifier, même lieu et même jour ({unique['date']}) : {a['id']} / {b['id']}")
    print(f"{len(evs)} événements, {len(erreurs)} erreur(s)")
    print("\n".join(erreurs))
    return 1 if erreurs else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    commande = args.pop(0) if args else ""
    fichier = args.pop(0) if commande == "fusionne" and args else None
    jour = args[0] if args else dt.datetime.now(PARIS).date().isoformat()
    if commande == "avance":
        avance(jour)
    elif commande == "fusionne" and fichier:
        fusionne(fichier, jour)
    elif commande == "controle":
        sys.exit(controle(jour))
    else:
        sys.exit(__doc__)
