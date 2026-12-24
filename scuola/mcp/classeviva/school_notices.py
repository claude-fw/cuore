#!/usr/bin/env python3
"""COMUNICAZIONI NUOVE CON IL TESTO: circolari di ClasseViva (testo e allegati) e annunci di Classroom.

L'elenco viene dal Registry (sola lettura); da ClasseViva si scaricano solo i testi delle circolari non ancora note.
Aprire una circolare la segna come LETTA su ClasseViva (scelta voluta). Gli allegati non restano su disco.

    echo '["cvv:123"]' | school_notices.py --dal 2026-12-01     # stdin: uid gia' noti; stdout: elenco JSON delle nuove
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cvv_client as cv  # noqa: E402
import registry as R  # noqa: E402
import school_files as F  # noqa: E402

MAX_TEXT = 12000


def attachment_text(client, raw, a, cfg, text_of):
    data = client.notice_attachment(raw["evtCode"], raw["pubId"], a["attachNum"])
    ext = os.path.splitext(a.get("fileName") or "")[1].lower()
    if ext not in F.ALLOWED or ext in F.AUDIO:
        return "(allegato non leggibile)"
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "allegato" + ext)
        with open(path, "wb") as f:
            f.write(data)
        return text_of(cfg, path)[0] or "(allegato non leggibile)"


def notice(client, raw, cfg, text_of):
    """Un errore su una circolare non ferma le altre: resta il titolo, con l'errore dichiarato."""
    parts, errors = [], []
    try:
        parts.append(client.notice_text(raw["evtCode"], raw["pubId"]))
    except cv.CVError as e:
        errors.append(str(e))
    for a in raw.get("attachments") or []:
        try:
            parts.append("[Allegato: %s]\n%s" % (a.get("fileName"), attachment_text(client, raw, a, cfg, text_of)))
        except cv.CVError as e:
            errors.append(str(e))
    return "\n\n".join(p for p in parts if p)[:MAX_TEXT], errors


def collect(reg, known, since, client_factory, cfg, text_of=F.file_text):
    raw_of = lambda r: reg.get_versions(r["source"], r["kind"], r["source_uid"])[-1]["raw"]
    out, client = [], None
    for r in reg.list_records("classeviva", "notice", "present"):
        uid = "cvv:%s" % r["source_uid"]
        if uid in known or (r["item_date"] or "") < since:
            continue
        client = client or client_factory()
        raw = raw_of(r)
        text, errors = notice(client, raw, cfg, text_of)
        out.append({"uid": uid, "fonte": "ClasseViva", "data": r["item_date"], "titolo": raw.get("cntTitle") or "", "testo": text, "errori": errors})
    courses = {r["source_uid"]: raw_of(r).get("name") for r in reg.list_records("classroom", "course")}
    for r in reg.list_records("classroom", "announcement", "present"):
        uid = "cls:%s" % r["source_uid"]
        if uid in known or (r["item_date"] or "") < since:
            continue
        raw = raw_of(r)
        out.append({"uid": uid, "fonte": "Classroom", "data": r["item_date"], "titolo": courses.get(r["source_uid"].split("/")[0]) or "Classroom",
                    "testo": (raw.get("text") or "")[:MAX_TEXT], "errori": []})
    return out


def _login():
    c = cv.Client(*cv.load_credentials())
    c.login()
    return c


if __name__ == "__main__":
    import school_job as J
    ap = argparse.ArgumentParser(description="Comunicazioni nuove con il testo")
    ap.add_argument("--dal", required=True)
    a = ap.parse_args()
    cfg = F._load(os.path.join(J.default_state_dir(), F.CONFIG)) or {}
    cfg["python_testo"] = os.path.expanduser(cfg.get("python_testo") or sys.executable)
    reg = R.Registry.from_snapshot(R.default_path())
    print(json.dumps(collect(reg, set(json.load(sys.stdin)), a.dal, _login, cfg), ensure_ascii=False))
