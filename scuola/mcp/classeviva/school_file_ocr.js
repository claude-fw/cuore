// Riconoscimento del testo con Vision di macOS (locale, gratis). Uso: osascript -l JavaScript school_file_ocr.js <file> [pagine da 0]
// -> JSON: un testo per ogni pagina chiesta (PDF) oppure uno solo (immagine).
ObjC.import('Vision'); ObjC.import('Foundation'); ObjC.import('AppKit'); ObjC.import('Quartz');
function read(data) {
  const r = $.VNRecognizeTextRequest.alloc.init;
  r.recognitionLevel = 0; r.usesLanguageCorrection = true; r.recognitionLanguages = $(['it-IT', 'en-US']);
  $.VNImageRequestHandler.alloc.initWithDataOptions(data, $({})).performRequestsError($([r]), null);
  const out = [], res = r.results;
  for (let i = 0; i < res.count; i++) out.push(ObjC.unwrap(res.objectAtIndex(i).topCandidates(1).objectAtIndex(0).string));
  return out.join('\n');
}
function run(argv) {
  const url = $.NSURL.fileURLWithPath(argv[0]);
  if (!/\.pdf$/i.test(argv[0])) return JSON.stringify([read($.NSData.dataWithContentsOfURL(url))]);
  const doc = $.PDFDocument.alloc.initWithURL(url);
  return JSON.stringify(argv.slice(1).map(n => {
    const page = doc.pageAtIndex(Number(n)), b = page.boundsForBox(0).size, k = 2400 / Math.max(b.width, b.height);
    return read(page.thumbnailOfSizeForBox($.NSMakeSize(b.width * k, b.height * k), 0).TIFFRepresentation);
  }));
}
