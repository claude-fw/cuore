"""school_files: scelta, materia, cartelle, aggiornamenti. Dati sintetici, nessuna rete, cartelle temporanee."""
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import cls_client as C      # noqa: E402
import school_files as F    # noqa: E402

NOW = dt.datetime(2026, 12, 4, 20, 0, tzinfo=dt.timezone.utc)


def ref(fid, corso, anno="2026-27", conf=(), materia=None, titolo="Appunti", data="2026-11-10"):
    return {"id": "r" + fid, "drive_file_id": fid, "titolo": titolo, "url": "https://drive.google.com/" + fid,
            "stato_materiale": "identificato_non_acquisito",
            "attribuzione": {"stato": "determinata" if materia else "possibile", "materia": materia},
            "padre": {"anno": anno, "data": data, "titolo": "Lezione", "testo": None, "corso": {"nome": corso, "confermato_per": list(conf)}}}


class Drive:
    """Google finto: {id: (mime, modificato, byte)}; registra le richieste."""

    def __init__(self, files):
        self.files, self.calls = files, []

    def __call__(self, provider, path, params):
        self.calls.append((path, params))
        fid = path.split("/")[0]
        if fid not in self.files:
            raise C.ClassroomApiError(404, "not_found", "x")
        mime, mod, data = self.files[fid]
        if "fields" in params:
            return json.dumps({"name": "x.pdf", "mimeType": mime, "modifiedTime": mod}).encode()
        return data


class Giro(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.cfg = {"scuola": os.path.join(t.name, "Scuola"), "brain": os.path.join(t.name, "Brain")}
        os.makedirs(os.path.join(self.cfg["scuola"], "Matematica "))         # nome con lo spazio finale
        os.makedirs(self.cfg["brain"])
        self.state, self.text = {"file": {}}, "testo"

    def run_it(self, refs, drive, now=NOW):
        return F.run(self.cfg, self.state, refs, "2026-27", now, lambda: "t", get=drive, text_of=lambda c, p: (self.text, "prova"))

    def tree(self, root="scuola"):
        return sorted(os.path.relpath(os.path.join(d, f), self.cfg[root]) for d, _, fs in os.walk(self.cfg[root]) for f in fs)

    def test_choice_of_courses_and_years(self):
        refs = [ref("a", "Storia dell'arte e disegno"), ref("b", "RELIGIONE"), ref("c", "Scienze Motorie"), ref("d", "Teatro"),
                ref("e", "Inglese", "2025-26", ("inglese",), "inglese"), ref("f", "SF", "2025-26", ("storia", "filosofia")),
                ref("g", "MF", "2024-25", ("matematica", "fisica")), ref("h", "Scienze naturali"), ref("i", "L", "2025-26", (), None)]
        self.assertEqual({k: v["candidati"] for k, v in F.wanted(refs, "2026-27").items()},
                         {"a": ["arte"], "f": ["filosofia", "storia"], "h": ["scienze"]})

    def test_guess_only_when_clear(self):
        mf = ["fisica", "matematica"]
        self.assertEqual(F.guess(mf, "Compiti_fisica Natale", "funzione funzione funzione funzione"), "fisica")
        self.assertEqual(F.guess(mf, "Presentazioni Open Day", "forza energia massa velocita newton"), "altro")
        self.assertEqual(F.guess(mf, "Equazioni e disequazioni", "funzione esponenziale"), "matematica")
        self.assertEqual(F.guess(mf, "x", "forza energia massa velocità equazione"), "fisica")
        self.assertIsNone(F.guess(mf, "Avviso", "ci vediamo domani"))
        self.assertIsNone(F.guess(mf, "x", "forza forza energia funzione funzione equazione"))

    def test_download_folder_note_and_index(self):
        d = Drive({"a": (F.PDF, "m1", b"uno")})
        res = self.run_it([ref("a", "M", conf=("matematica",), materia="matematica", titolo="Log/aritmi: 1.pdf")], d)
        self.assertEqual((res["esito"], res["nuovi"]), ("ok", 1))
        self.assertEqual(self.tree(), ["Matematica /Classroom/2026-11-10 Log aritmi 1.pdf"])
        self.assertEqual(self.tree("brain"), ["Materiali di Matematica.md", "Testi/Matematica/2026-11-10 Log aritmi 1 (Matematica).md"])
        self.assertIn("[[2026-11-10 Log aritmi 1 (Matematica)|", open(os.path.join(self.cfg["brain"], "Materiali di Matematica.md")).read())

    def test_unclear_goes_to_unsorted_and_google_doc_is_exported(self):
        d = Drive({"a": ("application/vnd.google-apps.document", "m1", b"uno")})
        self.run_it([ref("a", "MF", conf=("matematica", "fisica"))], d)
        self.assertEqual(self.tree(), ["Da smistare/2026-11-10 Appunti.pdf"])
        self.assertEqual(d.calls[-1], ("a/export", {"mimeType": F.PDF}))

    def test_moved_or_deleted_file_never_comes_back_and_update_is_a_copy(self):
        d, refs = Drive({"a": (F.PDF, "m1", b"uno")}), [ref("a", "M", conf=("matematica",), materia="matematica")]
        self.run_it(refs, d)
        os.remove(os.path.join(self.cfg["scuola"], self.tree()[0]))
        n = len(d.calls)
        self.run_it(refs, d)
        self.assertEqual((self.tree(), len(d.calls)), ([], n))                      # nemmeno una richiesta entro 7 giorni
        self.run_it(refs, d, NOW + dt.timedelta(days=8))
        self.assertEqual(self.tree(), [])                                           # invariato sul Drive
        d.files["a"] = (F.PDF, "m2", b"due")
        self.run_it(refs, d, NOW + dt.timedelta(days=16))
        self.assertEqual(self.tree(), ["Matematica /Classroom/2026-11-10 Appunti (aggiornato 2026-12-20).pdf"])

    def test_never_overwrites(self):
        dest = os.path.join(self.cfg["scuola"], "Matematica ", "Classroom")
        os.makedirs(dest)
        with open(os.path.join(dest, "2026-11-10 Appunti.pdf"), "w") as f:
            f.write("mio")
        self.run_it([ref("a", "M", conf=("matematica",), materia="matematica")], Drive({"a": (F.PDF, "m1", b"uno")}))
        self.assertEqual(open(os.path.join(dest, "2026-11-10 Appunti.pdf")).read(), "mio")
        self.assertIn("Matematica /Classroom/2026-11-10 Appunti (2).pdf", self.tree())

    def test_last_year_excluded_subject_not_saved(self):
        self.text = "cicerone virgilio latino versione sallustio"
        d = Drive({"a": (F.PDF, "m1", b"uno")})
        self.run_it([ref("a", "L", "2025-26", ("italiano", "latino"), titolo="Versione latino")], d)
        self.assertEqual((self.tree(), self.tree("brain")), ([], []))

    def test_web_page_is_saved_as_plain_text_and_video_stays(self):
        d = Drive({"a": ("text/html", "m1", b"<style>x{}</style><h1>Campo</h1><script>spia()</script><p>elettrico</p>"),
                   "b": ("video/mp4", "m1", b"v")})
        self.run_it([ref(i, "M", conf=("matematica",), materia="matematica", titolo="IMG_" + i) for i in "ab"], d)
        self.assertEqual(self.tree(), ["Matematica /Classroom/2026-11-10 Lezione · IMG_a.txt"])
        with open(os.path.join(self.cfg["scuola"], self.tree()[0]), encoding="utf-8") as f:
            self.assertEqual(f.read(), "Campo\nelettrico")

    def test_unclear_last_year_and_skipped_by_hand_are_not_saved(self):
        self.cfg["materie"] = {"b": "salta"}
        d = Drive({"a": (F.PDF, "m1", b"uno"), "b": (F.PDF, "m1", b"due")})
        self.run_it([ref("a", "L", "2025-26", ("storia", "filosofia")), ref("b", "M", conf=("matematica",), materia="matematica")], d)
        self.assertEqual((self.tree(), [c[0] for c in d.calls]), ([], ["a", "a"]))

    def test_unexpected_type_stays_on_drive(self):
        d = Drive({"a": ("application/x-sh", "m1", b"uno")})

        def renamed(provider, path, params):
            return d(provider, path, params).replace(b"x.pdf", b"x.command")
        self.assertEqual(self.run_it([ref("a", "M", conf=("matematica",), materia="matematica")], renamed)["non_scaricabili"], 1)
        self.assertEqual(self.tree(), [])

    def test_file_text_is_inert_in_the_note(self):
        self.text = "```\n![x](https://esempio.it/spia.png) [[Persona]]\n```"
        self.run_it([ref("a", "M", conf=("matematica",), materia="matematica")], Drive({"a": (F.PDF, "m1", b"uno")}))
        with open(os.path.join(self.cfg["brain"], self.tree("brain")[1]), encoding="utf-8") as f:
            self.assertTrue(f.read().endswith("````text\n%s\n````\n" % self.text))

    def test_missing_file_recorded_network_stops(self):
        refs = [ref("a", "M", conf=("matematica",), materia="matematica")]
        self.assertEqual(self.run_it(refs, Drive({}))["non_scaricabili"], 1)

        def down(*a):
            raise F.Stop("rete")
        self.state = {"file": {}}
        res = self.run_it(refs, down)
        self.assertEqual((res["esito"], res["motivo"], self.state["file"]), ("errore", "rete", {}))

    def test_one_bad_file_is_skipped_and_retried_next_day_three_stop(self):
        d, bad = Drive({k: (F.PDF, "m1", k.encode()) for k in "abcdef"}), {"a"}

        def get(provider, path, params):
            if path[0] in bad:
                raise F.Stop("server")
            return d(provider, path, params)
        refs = [ref(k, "M", conf=("matematica",), materia="matematica", titolo=k) for k in "abcdef"]
        res = self.run_it(refs[:2], get)
        self.assertEqual((res["esito"], res["nuovi"], res["da_riprovare"], res["da_fare"]), ("ok", 1, 1, 0))
        bad.clear()
        self.assertEqual(self.run_it(refs[:2], get)["nuovi"], 0)
        self.assertEqual(self.run_it(refs[:2], get, NOW + dt.timedelta(days=1))["nuovi"], 1)
        self.assertEqual(self.state["file"]["a"]["esito"], "scaricato")
        bad.update("cdef")
        res = self.run_it(refs, get, NOW + dt.timedelta(days=1))
        self.assertEqual((res["esito"], res["motivo"], res["da_fare"]), ("errore", "server", 2))

    def test_passing_errors_are_retried(self):
        waits, answers = [], [OSError(), OSError(), b"ok"]

        def opener(req, timeout):
            a = answers.pop(0)
            if isinstance(a, Exception):
                raise a
            return io.BytesIO(a)
        self.assertEqual(F.drive_get(lambda: "t", "a", {}, opener, waits.append), b"ok")
        self.assertEqual(waits, [3, 15])
        answers[:] = [OSError()] * 3
        with self.assertRaises(F.Stop):
            F.drive_get(lambda: "t", "a", {}, opener, waits.append)

    def test_same_name_other_extension_keeps_both_notes(self):
        d = Drive({"a": ("image/jpeg", "m1", b"uno"), "b": ("image/png", "m1", b"due")})

        def named(provider, path, params):
            return d(provider, path, params).replace(b"x.pdf", b"x.jpg" if path[0] == "a" else b"x.png")
        self.run_it([ref(k, "M", conf=("matematica",), materia="matematica") for k in "ab"], named)
        self.assertEqual(self.tree(), ["Matematica /Classroom/2026-11-10 Appunti (2).png", "Matematica /Classroom/2026-11-10 Appunti.jpg"])
        self.assertEqual(len(self.tree("brain")), 3)

    def test_now_page(self):
        p = F.now_page([("2026-12-01", "verifica", "fisica", "passata"), ("2026-12-21", "verifica", None, "Rocce [[x]] | <b>"),
                        ("2026-12-09", "verifica", "matematica", "Test"), ("2026-12-10", "evento", "motorie", "Uscita")],
                       [("2026-12-0%d" % i, "fisica", "Gas %d" % i) for i in range(1, 8)] + [("2026-12-07", "fisica", "Gas 7"), ("2026-12-02", "religione", "no")],
                       [], "04/12 alle 19:00", NOW)
        self.assertNotIn("passata", p)
        self.assertLess(p.index("| mer 9/12 | [[Matematica]] | Test |"), p.index("| lun 21/12 | da verificare | Rocce x b |"))
        self.assertLess(p.index("Altro in agenda"), p.index("Uscita"))
        self.assertEqual((p.count("- "), p.count("Gas 7"), p.count("Gas 2"), p.count("religione")), (5, 1, 0, 0))

    def test_recording_once(self):
        d = os.path.join(self.cfg["scuola"], "Fisica", "Registrazioni")
        os.makedirs(d)
        p = os.path.join(d, "Onde.m4a")
        with open(p, "wb") as f:
            f.write(b"x" * 10)
        os.utime(p, (NOW.timestamp() - 3600,) * 2)
        self.assertEqual([self.run_it([], Drive({}))["registrazioni"] for _ in range(2)], [1, 0])
        self.assertEqual(self.tree("brain")[-1], "Testi/Fisica/2026-12-04 Onde (Fisica).md")

    def test_off_without_configuration(self):
        self.assertIsNone(F.job_step(self.cfg["brain"]))

    def test_second_attempt_after_permission_error(self):
        with open(os.path.join(self.cfg["brain"], F.CONFIG), "w") as f:
            json.dump(dict(self.cfg, python_testo="x"), f)
        for fails, esito in ((1, "ok"), (2, "errore")):
            effects = [PermissionError()] * fails + [{"esito": "ok"}]
            with mock.patch.object(F, "run", side_effect=effects), mock.patch.object(F, "write_now_page"), \
                 mock.patch.object(F.time, "sleep"), mock.patch("registry.Registry.from_snapshot"), \
                 mock.patch("school_materials_catalog.collect", return_value=[]):
                res = F.job_step(self.cfg["brain"], "x")
            self.assertEqual(res["esito"], esito)
        self.assertEqual(res["dettaglio"], "PermissionError")
        self.assertIn("job_step:", res["dove"])


if __name__ == "__main__":
    unittest.main()
