"""Comunicazioni con il testo: dati finti, nessuna rete."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cvv_client as cv
import registry as R
import school_notices as N


class FakeClient:
    def __init__(self): self.read = []
    def notice_text(self, code, pid):
        self.read.append(pid)
        if pid == 3: raise cv.CVError("HTTP 500")
        return "Testo %s" % pid
    def notice_attachment(self, code, pid, num): return b"finto"


def nota(pid, day, files=()):
    return {"pubId": pid, "evtCode": "CF", "pubDT": day + "T10:00:00+01:00", "cntTitle": "Circolare %s" % pid,
            "attachments": [{"fileName": f, "attachNum": i + 1} for i, f in enumerate(files)]}


class Notices(unittest.TestCase):
    def setUp(self):
        self.client, self.logins = FakeClient(), 0
        items = [nota(1, "2026-11-01"), nota(2, "2026-12-10", ["a.pdf", "b.exe"]), nota(3, "2026-12-11"), nota(4, "2026-12-12")]
        class Reg:
            def list_records(s, source=None, kind=None, status=None):
                return [{"source": source, "kind": kind, "source_uid": str(n["pubId"]), "item_date": n["pubDT"][:10]} for n in items] if kind == "notice" else []
            def get_versions(s, source, kind, uid): return [{"raw": n} for n in items if str(n["pubId"]) == uid]
        self.reg = Reg()

    def factory(self):
        self.logins += 1
        return self.client

    def collect(self, known): return N.collect(self.reg, known, "2026-12-01", self.factory, {}, lambda cfg, p: ("PDF letto", "finto"))

    def test_solo_nuove_con_allegati(self):
        out = self.collect({"cvv:4"})
        self.assertEqual([x["uid"] for x in out], ["cvv:2", "cvv:3"])
        self.assertIn("PDF letto", out[0]["testo"]); self.assertIn("non leggibile", out[0]["testo"])
        self.assertEqual(self.logins, 1)

    def test_errore_resta_il_titolo(self):
        x = self.collect({"cvv:2", "cvv:4"})[0]
        self.assertEqual((x["titolo"], x["testo"]), ("Circolare 3", "")); self.assertTrue(x["errori"])

    def test_niente_di_nuovo_nessun_accesso(self):
        self.assertEqual(self.collect({"cvv:2", "cvv:3", "cvv:4"}), []); self.assertEqual((self.logins, self.client.read), (0, []))


if __name__ == "__main__":
    unittest.main()
