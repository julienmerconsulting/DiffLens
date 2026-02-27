"""
DiffLens - Couche 4 : Similarite structurelle (SSIM)
Alignement d'images, SSIM global et par zone, heatmap.
"""
import cv2, numpy as np
from skimage.metrics import structural_similarity as ssim

def align_images(img_before, img_after):
    """Aligner les deux images (resize ou ORB+homography si ratio > 1.1)."""
    h1, w1 = img_before.shape[:2]
    h2, w2 = img_after.shape[:2]
    if (h1, w1) == (h2, w2): return img_before, img_after
    rh = max(h1,h2)/max(min(h1,h2),1)
    rw = max(w1,w2)/max(min(w1,w2),1)
    if rh > 1.1 or rw > 1.1:
        try:
            g1 = cv2.cvtColor(img_before, cv2.COLOR_BGR2GRAY)
            g2 = cv2.cvtColor(img_after, cv2.COLOR_BGR2GRAY)
            orb = cv2.ORB_create(500)
            kp1, d1 = orb.detectAndCompute(g1, None)
            kp2, d2 = orb.detectAndCompute(g2, None)
            if d1 is not None and d2 is not None and len(kp1) >= 4:
                matches = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, True).match(d1, d2), key=lambda m: m.distance)
                if len(matches) >= 4:
                    p1 = np.float32([kp1[m.queryIdx].pt for m in matches[:50]])
                    p2 = np.float32([kp2[m.trainIdx].pt for m in matches[:50]])
                    M, _ = cv2.findHomography(p2, p1, cv2.RANSAC, 5.0)
                    if M is not None:
                        return img_before, cv2.warpPerspective(img_after, M, (w1, h1))
        except Exception: pass
    return img_before, cv2.resize(img_after, (w1, h1), interpolation=cv2.INTER_AREA)

def compute_ssim_analysis(img_before, img_after, grid_size=8):
    """SSIM global + par zone + heatmap."""
    gb = cv2.cvtColor(img_before, cv2.COLOR_BGR2GRAY)
    ga = cv2.cvtColor(img_after, cv2.COLOR_BGR2GRAY)
    score, diff = ssim(gb, ga, full=True)
    h, w = gb.shape
    ch, cw = h//grid_size, w//grid_size
    zones, changed = [], 0
    for r in range(grid_size):
        for c in range(grid_size):
            y1, y2, x1, x2 = r*ch, (r+1)*ch, c*cw, (c+1)*cw
            zs = ssim(gb[y1:y2,x1:x2], ga[y1:y2,x1:x2]) if gb[y1:y2,x1:x2].size else 1.0
            is_changed = zs < 0.9
            if is_changed: changed += 1
            zones.append({"zone":[r,c],"position":[x1,y1],"ssim":round(zs,4),"stable":not is_changed})
    total = len(zones)
    heatmap = cv2.applyColorMap(((1-diff)*255).astype(np.uint8), cv2.COLORMAP_JET)
    return {"ssim_global":round(score,4),"zones_total":total,"zones_stable":total-changed,
            "zones_changed":changed,"stability_percent":round((total-changed)/max(total,1)*100,2),
            "zones_detail":zones,"heatmap":heatmap}
