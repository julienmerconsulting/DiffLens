"""
DiffLens - Couche 2 : Structure (OpenCV) + Couche 5 : Shapes (Hu moments)
"""
import cv2

def _extract_contours(image, min_area=200):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5,5), 0), 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [c for c in contours if cv2.contourArea(c) >= min_area]

def _iou(b1, b2):
    xa, ya = max(b1[0],b2[0]), max(b1[1],b2[1])
    xb, yb = min(b1[0]+b1[2],b2[0]+b2[2]), min(b1[1]+b1[3],b2[1]+b2[3])
    inter = max(0,xb-xa)*max(0,yb-ya)
    union = b1[2]*b1[3]+b2[2]*b2[3]-inter
    return inter/union if union > 0 else 0

def _match(contours_b, contours_a, tol):
    bb = [cv2.boundingRect(c) for c in contours_b]
    ba = [cv2.boundingRect(c) for c in contours_a]
    matched, used = [], set()
    for i, b in enumerate(bb):
        best_j, best_s = None, 0.1
        for j, a in enumerate(ba):
            if j in used: continue
            s = _iou(b, a)
            if s < 0.1:
                if abs(b[0]+b[2]//2-a[0]-a[2]//2) < tol*3 and abs(b[1]+b[3]//2-a[1]-a[3]//2) < tol*3:
                    s = 0.15
            if s > best_s: best_j, best_s = j, s
        if best_j is not None: used.add(best_j)
        matched.append((i, best_j))
    for j in range(len(ba)):
        if j not in used: matched.append((None, j))
    return matched, bb, ba

def detect_structure_changes(img_before, img_after, tolerance=20, shapes_only=False):
    cb, ca = _extract_contours(img_before), _extract_contours(img_after)
    matched, bb, ba = _match(cb, ca, tolerance)
    changes = []
    for ib, ia in matched:
        if shapes_only:
            if ib is not None and ia is not None:
                score = cv2.matchShapes(cb[ib], ca[ia], cv2.CONTOURS_MATCH_I2, 0)
                if score > 0.3:
                    changes.append({"type":"SHAPE_DEFORMED","position":[bb[ib][0],bb[ib][1]],"size":[bb[ib][2],bb[ib][3]],"match_score":round(score,4),"severity":"warning" if score<0.6 else "critical"})
            elif ib is not None:
                changes.append({"type":"SHAPE_DISAPPEARED","position":[bb[ib][0],bb[ib][1]],"size":[bb[ib][2],bb[ib][3]],"match_score":0,"severity":"critical"})
            elif ia is not None:
                changes.append({"type":"SHAPE_APPEARED","position":[ba[ia][0],ba[ia][1]],"size":[ba[ia][2],ba[ia][3]],"match_score":0,"severity":"info"})
        else:
            if ib is not None and ia is not None:
                dx, dy = abs(bb[ib][0]-ba[ia][0]), abs(bb[ib][1]-ba[ia][1])
                dw, dh = abs(bb[ib][2]-ba[ia][2]), abs(bb[ib][3]-ba[ia][3])
                if dx > tolerance or dy > tolerance:
                    changes.append({"type":"ELEMENT_MOVED","position":[ba[ia][0],ba[ia][1]],"size":[ba[ia][2],ba[ia][3]],"delta":[ba[ia][0]-bb[ib][0],ba[ia][1]-bb[ib][1]],"severity":"warning" if dx+dy>tolerance*2 else "info"})
                elif dw > tolerance or dh > tolerance:
                    changes.append({"type":"ELEMENT_RESIZED","position":[ba[ia][0],ba[ia][1]],"size":[ba[ia][2],ba[ia][3]],"previous_size":[bb[ib][2],bb[ib][3]],"severity":"warning"})
            elif ib is not None:
                changes.append({"type":"ELEMENT_DISAPPEARED","position":[bb[ib][0],bb[ib][1]],"size":[bb[ib][2],bb[ib][3]],"severity":"critical"})
            elif ia is not None:
                changes.append({"type":"ELEMENT_APPEARED","position":[ba[ia][0],ba[ia][1]],"size":[ba[ia][2],ba[ia][3]],"severity":"info"})
    return changes
