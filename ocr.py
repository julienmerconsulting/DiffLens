"""
DiffLens - Couche 1 : Texte (OCR)
Extraction via PaddleOCR (API predict), comparaison par proximite de position.
"""
import os
import tempfile
import cv2

_ocr = None
_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr_config.yaml")

def _get_ocr():
    global _ocr
    if _ocr is None:
        from paddleocr import PaddleOCR
        if os.path.exists(_config_path):
            _ocr = PaddleOCR(paddlex_config=_config_path)
        else:
            _ocr = PaddleOCR()
    return _ocr

def _extract_blocks(image):
    """Extraire les blocs de texte : [(texte, x, y, w, h)]."""
    # Si c'est un array numpy (cv2), sauvegarder en temp pour predict()
    if hasattr(image, 'shape'):
        tmp = os.path.join(tempfile.gettempdir(), "_difflens_ocr_tmp.png")
        cv2.imwrite(tmp, image)
        image_path = tmp
    else:
        image_path = image

    results = _get_ocr().predict(image_path)
    blocks = []
    if not results or len(results) == 0:
        return blocks

    result_data = results[0].json
    if 'res' not in result_data:
        return blocks

    res = result_data['res']
    rec_texts = res.get('rec_texts', [])
    rec_scores = res.get('rec_scores', [])
    rec_polys = res.get('rec_polys', [])

    for i, text in enumerate(rec_texts):
        if i >= len(rec_scores) or i >= len(rec_polys):
            continue
        if float(rec_scores[i]) < 0.5:
            continue
        poly = rec_polys[i].tolist() if hasattr(rec_polys[i], 'tolist') else rec_polys[i]
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x, y = int(min(xs)), int(min(ys))
        w, h = int(max(xs)) - x, int(max(ys)) - y
        # Filtrer la zone haute (barre navigateur/favoris)
        if y < 50:
            continue
        # Filtrer le bruit OCR (trop de caracteres speciaux)
        special = sum(1 for c in text if not c.isalnum() and c not in ' .-:/%€$()[]')
        if len(text) > 0 and special / len(text) > 0.5:
            continue
        blocks.append((text.strip(), x, y, w, h))

    return blocks

def _match_blocks(before, after, tol):
    """Matcher les blocs par proximite (Manhattan distance)."""
    matched, used = [], set()
    for b in before:
        cx, cy = b[1]+b[3]//2, b[2]+b[4]//2
        best, best_d = None, float("inf")
        for j, a in enumerate(after):
            if j in used: continue
            d = abs(cx-(a[1]+a[3]//2)) + abs(cy-(a[2]+a[4]//2))
            if d < best_d and d <= tol*2: best, best_d = j, d
        if best is not None:
            used.add(best)
            matched.append((b, after[best]))
        else:
            matched.append((b, None))
    for j, a in enumerate(after):
        if j not in used: matched.append((None, a))
    return matched

def extract_text_changes(img_before, img_after, tolerance=20):
    """Comparer les textes OCR entre deux images."""
    matches = _match_blocks(_extract_blocks(img_before), _extract_blocks(img_after), tolerance)
    changes = []
    for bef, aft in matches:
        if bef and aft:
            if bef[0] != aft[0]:
                changes.append({"type":"TEXT_CHANGED","position":[bef[1],bef[2]],"before":bef[0],"after":aft[0],"severity":"warning"})
        elif bef:
            changes.append({"type":"TEXT_DISAPPEARED","position":[bef[1],bef[2]],"before":bef[0],"after":None,"severity":"critical"})
        elif aft:
            sev = "critical" if any(k in aft[0].lower() for k in ["error","erreur","fail","echec"]) else "info"
            changes.append({"type":"TEXT_APPEARED","position":[aft[1],aft[2]],"before":None,"after":aft[0],"severity":sev})
    return changes