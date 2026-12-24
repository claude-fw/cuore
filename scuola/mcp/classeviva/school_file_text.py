#!/usr/bin/env python3
"""Testo di un file di scuola, tutto in locale e gratis: PDF, Word, PowerPoint, Excel, immagini, audio.

Non gira con il Python del job: serve l'ambiente `~/.../venv` (pypdf, python-docx, python-pptx, openpyxl,
faster-whisper). Lo lancia school_files.py in un processo a parte, cosi' un file rovinato non ferma il giro.
Uso: school_file_text.py <file>  ->  {"testo": "...", "metodo": "..."} su stdout. Le pagine scansionate e le immagini passano
dal riconoscimento del Mac (school_file_ocr.js); formule e scrittura a mano possono uscire sbagliate."""
import json
import os
import re
import subprocess
import sys

OCR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "school_file_ocr.js")
IMAGES = (".png", ".jpg", ".jpeg", ".heic", ".tiff", ".webp", ".gif")
AUDIO = (".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".mp4", ".mov")
PAGE_MIN = 40               # meno caratteri di cosi' = pagina scansionata o solo immagini


def ocr(path, pages=()):
    r = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", OCR, path] + [str(p) for p in pages],
                       capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError("riconoscimento del testo non riuscito")
    return json.loads(r.stdout)


def pdf(path):
    from pypdf import PdfReader
    # nei PDF di Google Docs pypdf mette ogni parola su una riga, separata da righe con uno spazio: si ricompongono
    pages = [re.sub(r"\s*\n[ \xa0]+\n\s*", " ", p.extract_text() or "").strip() for p in PdfReader(path).pages]
    poor = [i for i, t in enumerate(pages) if len(t) < PAGE_MIN]
    if poor:
        for i, t in zip(poor, ocr(path, poor)):
            pages[i] = t.strip() if len(t.strip()) > len(pages[i]) else pages[i]
    text = "\n\n".join("### Pagina %d\n%s" % (i + 1, t) for i, t in enumerate(pages) if t)
    return text, "testo del PDF" if not poor else "riconoscimento automatico su %d pagine di %d" % (len(poor), len(pages))


def docx(path):
    import docx as D
    d = D.Document(path)
    rows = [" | ".join(c.text.strip() for c in r.cells) for t in d.tables for r in t.rows]
    return "\n".join([p.text for p in d.paragraphs] + rows), "testo di Word"


def pptx(path):
    from pptx import Presentation
    out = []
    for n, s in enumerate(Presentation(path).slides, 1):
        parts = [sh.text_frame.text for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
        parts += [" | ".join(c.text for c in r.cells) for sh in s.shapes if sh.has_table for r in sh.table.rows]
        if s.has_notes_slide and s.notes_slide.notes_text_frame and s.notes_slide.notes_text_frame.text.strip():
            parts.append("Note: " + s.notes_slide.notes_text_frame.text)
        if parts:
            out.append("### Diapositiva %d\n%s" % (n, "\n".join(parts)))
    return "\n\n".join(out), "testo di PowerPoint"


def xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    return "\n\n".join("### %s\n%s" % (ws.title, "\n".join(" | ".join("" if c is None else str(c) for c in r)
                                                          for r in ws.iter_rows(max_row=500, values_only=True) if any(r)))
                       for ws in wb), "testo di Excel"


def audio(path):
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True).transcribe(path, language="it", vad_filter=True)
    return "\n".join("[%02d:%02d] %s" % (s.start // 60, s.start % 60, s.text.strip()) for s in segs), "trascrizione automatica"


def plain(path):
    if path.lower().endswith(".txt"):
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(), "testo del documento"
    # -noload: nessuna risorsa esterna (immagini, pagine) richiamata dal documento; formato imposto, mai indovinato
    r = subprocess.run(["/usr/bin/textutil", "-noload", "-format", os.path.splitext(path)[1][1:].lower(), "-convert", "txt", "-stdout", path],
                       capture_output=True, text=True, timeout=120)
    return r.stdout, "testo del documento"


def extract(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGES:
        return "\n".join(ocr(path)), "riconoscimento automatico"
    if ext in AUDIO:
        return audio(path)
    fn = {".pdf": pdf, ".docx": docx, ".pptx": pptx, ".xlsx": xlsx, ".doc": plain, ".rtf": plain, ".odt": plain, ".txt": plain}.get(ext)
    return fn(path) if fn else ("", "formato senza testo")


if __name__ == "__main__":
    t, m = extract(sys.argv[1])
    json.dump({"testo": t.strip(), "metodo": m}, sys.stdout, ensure_ascii=False)
