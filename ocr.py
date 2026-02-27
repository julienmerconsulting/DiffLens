"""
DiffLens - Couche 1 : Texte (OCR)
Extraction via PaddleOCR, comparaison par proximite de position.
"""
_ocr = None

def _get_ocr():
    global _ocr
    if _ocr is None:
        from paddleocr import PaddleOCR
        _ocr = PaddleOCR(use_angle_cls=True, lang="fr", show_log=False)
    return _ocr

def _extract_blocks(image):
    """Extraire les blocs de texte : [(texte, x, y, w, h)]."""
    results = _get_ocr().ocr(image, cls=True)
    blocks = []
    if not results or not results[0]: return blocks
    for line in results[0]:
        box, (text, conf) = line[0], line[1]
        if conf < 0.5: continue
        xs, ys = [p[0] for p in box], [p[1] for p in box]
        x, y = int(min(xs)), int(min(ys))
        blocks.append((text.strip(), x, y, int(max(xs))-x, int(max(ys))-y))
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
