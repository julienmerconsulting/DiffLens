"""
DiffLens - Couche 3 : Couleur (Histogrammes HSV)
Decoupe en grille, comparaison d'histogrammes par zone.
"""
import cv2, numpy as np

_HUE_MAP = [(15,"rouge"),(35,"orange"),(75,"jaune"),(95,"vert"),(130,"cyan"),(170,"bleu"),(180,"rouge")]

def _hue_name(h):
    for t, n in _HUE_MAP:
        if h <= t: return n
    return "rouge"

def _describe_shift(zone_b, zone_a):
    hb, ha = cv2.cvtColor(zone_b, cv2.COLOR_BGR2HSV), cv2.cvtColor(zone_a, cv2.COLOR_BGR2HSV)
    if np.mean(hb[:,:,1]) > 50 and np.mean(ha[:,:,1]) < 30:
        return "Zone desaturee (passage vers gris)"
    nb, na = _hue_name(np.mean(hb[:,:,0])), _hue_name(np.mean(ha[:,:,0]))
    return f"Zone passee de tonalite {nb} a {na}" if nb != na else "Changement de couleur significatif"

def detect_color_changes(img_before, img_after, grid_size=8, threshold=0.7):
    h, w = img_before.shape[:2]
    ch, cw = h//grid_size, w//grid_size
    hsv_b, hsv_a = cv2.cvtColor(img_before, cv2.COLOR_BGR2HSV), cv2.cvtColor(img_after, cv2.COLOR_BGR2HSV)
    changes = []
    for r in range(grid_size):
        for c in range(grid_size):
            y1, y2, x1, x2 = r*ch, (r+1)*ch, c*cw, (c+1)*cw
            hb = cv2.calcHist([hsv_b[y1:y2,x1:x2]], [0,1], None, [30,32], [0,180,0,256])
            ha = cv2.calcHist([hsv_a[y1:y2,x1:x2]], [0,1], None, [30,32], [0,180,0,256])
            cv2.normalize(hb, hb); cv2.normalize(ha, ha)
            corr = cv2.compareHist(hb, ha, cv2.HISTCMP_CORREL)
            if corr < threshold:
                # Severity basee sur le score de correlation
                # La couleur seule ne justifie jamais un critical
                # (les vrais criticals viennent du texte et de la structure)
                sev = "warning" if corr < 0.5 else "info"
                changes.append({"type":"COLOR_CHANGED","zone":[r,c],"position":[x1,y1],
                    "correlation":round(corr,4),"description":_describe_shift(img_before[y1:y2,x1:x2],img_after[y1:y2,x1:x2]),
                    "severity":sev})
    return changes
