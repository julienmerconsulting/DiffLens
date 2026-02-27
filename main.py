"""
DiffLens - Outil de diff visuel semantique multi-couches.
Auteur : JMer Consulting | Licence : MIT
"""
import os, json, sqlite3, threading, shutil
from datetime import datetime
import cv2, numpy as np
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response, RedirectResponse
import uvicorn
from compare import align_images, compute_ssim_analysis
from ocr import extract_text_changes
from structure import detect_structure_changes
from color import detect_color_changes
from report import build_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(BASE_DIR, "difflens.db")
PORT = 8001
DB_LOCK = threading.Lock()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    return conn

def db_exec(sql, params=(), fetch=None):
    """Executer une requete SQLite thread-safe."""
    with DB_LOCK:
        conn = get_db()
        cur = conn.execute(sql, params)
        if fetch == "one": result = cur.fetchone()
        elif fetch == "all": result = cur.fetchall()
        else: result = None
        conn.commit()
        conn.close()
    return result

os.makedirs(DATA_DIR, exist_ok=True)
db_exec("""CREATE TABLE IF NOT EXISTS comparisons (
    id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, label TEXT,
    image_before_path TEXT, image_after_path TEXT, ssim_global REAL,
    total_changes INTEGER, critical_count INTEGER, warning_count INTEGER,
    info_count INTEGER, report_json TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

app = FastAPI(title="DiffLens")
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

@app.get("/")
async def root():
    return RedirectResponse(url="/static/index.html")

@app.post("/api/compare")
async def compare(image_before: UploadFile = File(...), image_after: UploadFile = File(...),
                  label: str = Form(""), tolerance: int = Form(20), grid_size: int = Form(8)):
    now = datetime.now()
    cmp_id = f"cmp_{now.strftime('%Y%m%d_%H%M%S')}"
    cmp_dir = os.path.join(DATA_DIR, cmp_id)
    os.makedirs(cmp_dir, exist_ok=True)
    # Sauvegarder et decoder les images
    paths, imgs = {}, {}
    for name, up in [("before", image_before), ("after", image_after)]:
        raw = await up.read()
        paths[name] = os.path.join(cmp_dir, f"{name}.png")
        with open(paths[name], "wb") as f: f.write(raw)
        imgs[name] = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        if imgs[name] is None:
            raise HTTPException(400, f"Impossible de decoder l'image {name}.")
    # Alignement puis 5 couches d'analyse
    imgs["before"], imgs["after"] = align_images(imgs["before"], imgs["after"])
    ib, ia = imgs["before"], imgs["after"]
    ssim_data = compute_ssim_analysis(ib, ia, grid_size)
    report = build_report(cmp_id, now, label,
        extract_text_changes(ib, ia, tolerance), detect_structure_changes(ib, ia, tolerance),
        detect_color_changes(ib, ia, grid_size), ssim_data,
        detect_structure_changes(ib, ia, tolerance, shapes_only=True))
    if ssim_data.get("heatmap") is not None:
        cv2.imwrite(os.path.join(cmp_dir, "heatmap.png"), ssim_data["heatmap"])
    s = report["summary"]
    db_exec("INSERT INTO comparisons (id,timestamp,label,image_before_path,image_after_path,ssim_global,total_changes,critical_count,warning_count,info_count,report_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (cmp_id, now.isoformat(), label, paths["before"], paths["after"], s["ssim_global"], s["total_changes"], s["critical"], s["warning"], s["info"], json.dumps(report)))
    return report

@app.get("/api/history")
async def history():
    rows = db_exec("SELECT id,timestamp,label,ssim_global,total_changes,critical_count,warning_count,info_count FROM comparisons ORDER BY created_at DESC", fetch="all")
    return [dict(r) for r in rows]

@app.get("/api/report/{cmp_id}")
async def get_report(cmp_id: str):
    row = db_exec("SELECT report_json FROM comparisons WHERE id=?", (cmp_id,), fetch="one")
    if not row: raise HTTPException(404, "Rapport non trouve.")
    return json.loads(row["report_json"])

@app.get("/api/report/{cmp_id}/heatmap")
async def get_heatmap(cmp_id: str):
    p = os.path.join(DATA_DIR, cmp_id, "heatmap.png")
    if not os.path.exists(p): raise HTTPException(404, "Heatmap non trouvee.")
    return FileResponse(p, media_type="image/png")

@app.get("/api/report/{cmp_id}/overlay")
async def get_overlay(cmp_id: str):
    row = db_exec("SELECT report_json,image_after_path FROM comparisons WHERE id=?", (cmp_id,), fetch="one")
    if not row: raise HTTPException(404, "Rapport non trouve.")
    img = cv2.imread(row["image_after_path"])
    if img is None: raise HTTPException(500, "Image introuvable.")
    report = json.loads(row["report_json"])
    overlay = img.copy()
    colors = {"critical": (0,0,255), "warning": (0,165,255), "info": (180,180,180)}
    for c in report["layers"].get("text", []):
        p = c.get("position", [0,0])
        cv2.rectangle(overlay, (p[0]-5, p[1]-15), (p[0]+150, p[1]+5), colors.get(c["severity"], (180,180,180)), 2)
    for c in report["layers"].get("structure", []):
        p, sz = c.get("position", [0,0]), c.get("size", [50,50])
        clr = (0,255,0) if c["type"]=="ELEMENT_APPEARED" else colors.get(c["severity"], (0,0,255))
        cv2.rectangle(overlay, (p[0], p[1]), (p[0]+sz[0], p[1]+sz[1]), clr, 2)
    _, buf = cv2.imencode(".png", overlay)
    return Response(content=buf.tobytes(), media_type="image/png")

@app.get("/api/images/{cmp_id}/{filename}")
async def get_image(cmp_id: str, filename: str):
    if filename not in ("before.png", "after.png"): raise HTTPException(400)
    p = os.path.join(DATA_DIR, cmp_id, filename)
    if not os.path.exists(p): raise HTTPException(404)
    return FileResponse(p, media_type="image/png")

@app.delete("/api/report/{cmp_id}")
async def delete_report(cmp_id: str):
    row = db_exec("SELECT id FROM comparisons WHERE id=?", (cmp_id,), fetch="one")
    if not row: raise HTTPException(404, "Rapport non trouve.")
    db_exec("DELETE FROM comparisons WHERE id=?", (cmp_id,))
    d = os.path.join(DATA_DIR, cmp_id)
    if os.path.exists(d): shutil.rmtree(d)
    return {"status": "deleted", "id": cmp_id}

@app.get("/api/stats")
async def stats():
    row = db_exec("SELECT COUNT(*) as total, AVG(ssim_global) as avg_ssim, AVG(total_changes) as avg_changes FROM comparisons", fetch="one")
    recent = db_exec("SELECT id,timestamp,ssim_global FROM comparisons ORDER BY created_at DESC LIMIT 10", fetch="all")
    return {"total_comparisons": row["total"],
            "average_ssim": round(row["avg_ssim"], 4) if row["avg_ssim"] else None,
            "average_changes": round(row["avg_changes"], 1) if row["avg_changes"] else None,
            "trend": [dict(r) for r in recent]}

BANNER = r"""
 ____  _  __  __ _
|  _ \(_)/ _|/ _| |    ___ _ __  ___
| | | | | |_| |_| |   / _ \ '_ \/ __|
| |_| | |  _|  _| |__|  __/ | | \__ \
|____/|_|_| |_| |_____\___|_| |_|___/

DiffLens running at http://localhost:{}
""".format(PORT)

if __name__ == "__main__":
    print(BANNER)
    uvicorn.run(app, host="0.0.0.0", port=PORT)
