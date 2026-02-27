<p align="center">
  <img src="https://img.shields.io/badge/🔍_DiffLens-Semantic_Visual_Diff-10B981?style=for-the-badge&labelColor=0b1220" alt="DiffLens" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/PaddleOCR-0062B1?style=flat-square&logo=baidu&logoColor=white" />
  <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLite_WAL-003B57?style=flat-square&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/Vanilla_JS-F7DF1E?style=flat-square&logo=javascript&logoColor=black" />
  <img src="https://img.shields.io/badge/~590_lignes-black?style=flat-square" />
  <img src="https://img.shields.io/badge/licence-MIT-green?style=flat-square" />
</p>

<p align="center">
  <strong>Diff visuel sémantique multi-couches.</strong><br/>
  Deux screenshots → rapport structuré des changements en langage humain.<br/>
  Pas de pixel-diff. Du <em>sens-diff</em>.
</p>

---

## 🎯 Pourquoi DiffLens ?

Les outils existants (Applitools, Percy, BackstopJS) font du **pixel-diff** : _"347 pixels ont changé en zone [120,300]"_.

DiffLens fait du **diff sémantique** : _"Le texte 'Sources: 0' est devenu 'Sources: 18'"_ et _"Error rate: 40.0% est apparu"_ en critical.

| | Applitools Eyes | Percy | DiffLens |
|---|---|---|---|
| Approche | Pixel AI (cloud) | Pixel-diff | **Sémantique 5 couches** |
| OCR natif | ❌ | ❌ | **✅ PaddleOCR** |
| Source | Web/Mobile (SDK) | Web (CI/CD) | **Toute image** |
| Infra | Cloud obligatoire | Cloud BrowserStack | **`python main.py`** |
| Prix | 969$/mois | 199$/mois | **0€** |

---

## 🧠 Les 5 couches d'analyse

Chaque comparaison exécute **5 couches indépendantes**. Le rapport agrège les résultats avec un système de sévérité à 3 niveaux.

<table>
<tr>
<td width="60" align="center"><img src="https://img.shields.io/badge/1-OCR-3776AB?style=for-the-badge" /></td>
<td><strong>Texte (PaddleOCR)</strong><br/>Extraction de tous les blocs de texte, matching par proximité de position, détection texte modifié / apparu / disparu.<br/><code>Sources: 0 → Sources: 18</code> · <code>Error rate: 40.0% APPEARED</code></td>
</tr>
<tr>
<td align="center"><img src="https://img.shields.io/badge/2-CV-5C3EE8?style=for-the-badge" /></td>
<td><strong>Structure (OpenCV)</strong><br/>Canny edge detection + bounding box IoU matching. Détecte éléments disparus, apparus, déplacés, redimensionnés.</td>
</tr>
<tr>
<td align="center"><img src="https://img.shields.io/badge/3-HSV-f59e0b?style=for-the-badge" /></td>
<td><strong>Couleur (Histogrammes)</strong><br/>Grille configurable, histogrammes HSV par zone, corrélation. Détecte changements d'état visuels : bouton vert → grisé, fond blanc → rouge.</td>
</tr>
<tr>
<td align="center"><img src="https://img.shields.io/badge/4-SSIM-10B981?style=for-the-badge" /></td>
<td><strong>Similarité structurelle</strong><br/>SSIM global + par zone + heatmap JET colormap. Score 0.0 à 1.0 avec identification zones stables vs instables.</td>
</tr>
<tr>
<td align="center"><img src="https://img.shields.io/badge/5-Hu-ef4444?style=for-the-badge" /></td>
<td><strong>Formes (Hu Moments)</strong><br/>Shape matching par moments de Hu. Détection de déformation pour éléments non-textuels : icônes, pictogrammes, indicateurs.</td>
</tr>
</table>

### Niveaux de sévérité

| Sévérité | Badge | Critère |
|----------|-------|---------|
| Critical | ![critical](https://img.shields.io/badge/-critical-ef4444?style=flat-square) | Texte disparu, élément disparu, message d'erreur apparu |
| Warning | ![warning](https://img.shields.io/badge/-warning-f59e0b?style=flat-square) | Valeur changée, couleur changée, élément déplacé |
| Info | ![info](https://img.shields.io/badge/-info-64748b?style=flat-square) | Drift mineur, variation subtile, nouvel élément |

---

## ⚡ Installation

```bash
git clone https://github.com/julienmerconsulting/difflens
cd difflens
pip install fastapi uvicorn paddleocr opencv-python scikit-image numpy
```

---

## 🚀 Lancement

```bash
python main.py
```

```
 ____  _  __  __ _
|  _ \(_)/ _|/ _| |    ___ _ __  ___
| | | | | |_| |_| |   / _ \ '_ \/ __|
| |_| | |  _|  _| |__|  __/ | | \__ \
|____/|_|_| |_| |_____\___|_| |_|___/

DiffLens running at http://localhost:8001
```

Port **8001** par défaut (cohabite avec LogLens sur 8000).

---

## 📡 API REST

<table>
<thead>
<tr><th>Méthode</th><th>Endpoint</th><th>Description</th></tr>
</thead>
<tbody>
<tr>
<td><img src="https://img.shields.io/badge/POST-green?style=flat-square" /></td>
<td><code>/api/compare</code></td>
<td>Upload 2 images (multipart) → rapport JSON complet 5 couches</td>
</tr>
<tr>
<td><img src="https://img.shields.io/badge/GET-blue?style=flat-square" /></td>
<td><code>/api/history</code></td>
<td>Historique des comparaisons (id, date, score, changements)</td>
</tr>
<tr>
<td><img src="https://img.shields.io/badge/GET-blue?style=flat-square" /></td>
<td><code>/api/report/{id}</code></td>
<td>Rapport détaillé d'une comparaison</td>
</tr>
<tr>
<td><img src="https://img.shields.io/badge/GET-blue?style=flat-square" /></td>
<td><code>/api/report/{id}/heatmap</code></td>
<td>Image PNG de la heatmap SSIM</td>
</tr>
<tr>
<td><img src="https://img.shields.io/badge/GET-blue?style=flat-square" /></td>
<td><code>/api/report/{id}/overlay</code></td>
<td>Image PNG overlay avec annotations colorées</td>
</tr>
<tr>
<td><img src="https://img.shields.io/badge/DELETE-red?style=flat-square" /></td>
<td><code>/api/report/{id}</code></td>
<td>Suppression d'un rapport et de ses images</td>
</tr>
<tr>
<td><img src="https://img.shields.io/badge/GET-blue?style=flat-square" /></td>
<td><code>/api/stats</code></td>
<td>Stats globales : nb comparaisons, SSIM moyen, tendance</td>
</tr>
</tbody>
</table>

<details>
<summary><strong>Exemple curl</strong></summary>

```bash
# Comparer deux screenshots
curl -X POST http://localhost:8001/api/compare \
  -F "image_before=@screenshot_before.png" \
  -F "image_after=@screenshot_after.png" \
  -F "label=SCO-01 mise à jour prix"

# Historique
curl http://localhost:8001/api/history

# Rapport détaillé
curl http://localhost:8001/api/report/cmp_20260227_143022
```

</details>

<details>
<summary><strong>Exemple de réponse JSON</strong></summary>

```json
{
  "id": "cmp_20260227_143022",
  "timestamp": "2026-02-27T14:30:22",
  "label": "SCO-01 avant/après mise à jour prix",
  "summary": {
    "ssim_global": 0.98,
    "total_changes": 3,
    "critical": 1,
    "warning": 2,
    "info": 0,
    "stability_percent": 95.3
  },
  "layers": {
    "text": [
      {
        "type": "TEXT_APPEARED",
        "position": [8, 56],
        "before": null,
        "after": "ERREUR PRIX 14.99€",
        "severity": "critical"
      }
    ],
    "structure": [],
    "color": [],
    "ssim": { "ssim_global": 0.98, "zones_stable": 61, "zones_changed": 3 },
    "shapes": []
  }
}
```

</details>

---

## 🏗️ Architecture

```
DiffLens (~590 lignes)
│
├── main.py          # FastAPI, API REST 7 endpoints, SQLite WAL    160 lignes
├── ocr.py           # PaddleOCR predict, matching par position      98 lignes
├── structure.py     # OpenCV Canny + IoU + Hu moments shapes        64 lignes
├── compare.py       # SSIM global + zones + heatmap + alignement    52 lignes
├── color.py         # Histogrammes HSV, corrélation par zone        41 lignes
├── report.py        # Assemblage JSON + déduplication shapes        35 lignes
└── static/
    └── index.html   # Dashboard dark theme, Chart.js               140 lignes
```

### Filtrage anti-bruit intégré

- **OCR** : ignore la zone navigateur (y < 50px) et les textes bruités (> 50% caractères spéciaux)
- **Couleur** : sévérité plafonnée à warning (les vrais criticals viennent du texte et de la structure)
- **Shapes** : déduplication automatique vs couche Structure (même position ±10px)

---

## 🖥️ Dashboard

Le dashboard web intégré offre une interface complète :

- **Drag & drop** des images Before / After
- **Score SSIM global** coloré (vert > 95%, orange > 80%, rouge < 80%)
- **Compteurs** critical / warning / info
- **Vue côte à côte** Before | After | Heatmap SSIM
- **Tableau des changements** trié par sévérité
- **Historique** avec graphe de tendance (Chart.js)
- **Thème dark** cohérent avec la suite Lens

---

## 🔧 Configuration OCR

DiffLens supporte un fichier `ocr_config.yaml` pour tuner PaddleOCR :

```yaml
SubModules:
  TextDetection:
    box_thresh: 0.6
    limit_side_len: 640
    model_name: PP-OCRv5_mobile_det
    unclip_ratio: 1.5
  TextRecognition:
    model_name: latin_PP-OCRv5_mobile_rec
    score_thresh: 0.5
```

Sans YAML, PaddleOCR utilise les modèles par défaut (server, plus lourds mais plus précis).

---

## 🧪 Cas d'usage testés

| Scénario | SSIM | Changements | Critical |
|----------|------|-------------|----------|
| Notepad vide → texte "ERREUR PRIX 14.99€" | 98.0% | 3 | 1 |
| LogLens dashboard vide → chargé (alertes, donuts, stats) | 73.6% | 96 | 5 |

---

## 📐 Principes de conception

<table>
<tr>
<td align="center" width="25%">
<img src="https://img.shields.io/badge/Zéro_Config-10B981?style=for-the-badge" /><br/>
<sub>Upload 2 images, DiffLens fait le reste</sub>
</td>
<td align="center" width="25%">
<img src="https://img.shields.io/badge/Zéro_Cloud-3776AB?style=for-the-badge" /><br/>
<sub>Tout tourne en local, souveraineté totale</sub>
</td>
<td align="center" width="25%">
<img src="https://img.shields.io/badge/Source_Agnostic-f59e0b?style=for-the-badge" /><br/>
<sub>SCO, VNC, navigateur, mobile, terminal</sub>
</td>
<td align="center" width="25%">
<img src="https://img.shields.io/badge/~590_lignes-ef4444?style=for-the-badge" /><br/>
<sub>7 fichiers, un seul <code>python main.py</code></sub>
</td>
</tr>
</table>

---

## 🔮 Évolutions prévues

- Mode **batch** : comparer un dossier de screenshots avant/après
- Mode **watch** : comparaison automatique à chaque nouveau fichier
- Intégration **CI/CD** : exit code non-zero si critical détecté
- Export **PDF** du rapport
- Intégration dans **QA OPS LAB** comme module Visual Regression

---

## 🌐 Écosystème Lens

| Outil | Port | Fonction |
|-------|------|----------|
| [LogLens](https://github.com/julienmerconsulting/loglens) | 8000 | Monitoring de logs temps réel |
| **DiffLens** | 8001 | Diff visuel sémantique multi-couches |

Même ADN : Python, FastAPI, SQLite WAL, vanilla JS, thème dark, `python main.py`.

---

<p align="center">
  <img src="https://img.shields.io/badge/Made_with-☕_et_du_code_à_23h-0b1220?style=for-the-badge&labelColor=10B981" />
</p>

<p align="center">
  <a href="https://github.com/julienmerconsulting"><img src="https://img.shields.io/badge/GitHub-julienmerconsulting-181717?style=flat-square&logo=github" /></a>
  <a href="https://linkedin.com/in/music2music"><img src="https://img.shields.io/badge/LinkedIn-Julien_Mer-0A66C2?style=flat-square&logo=linkedin" /></a>
</p>

<p align="center"><sub>JMer Consulting — QA OPS LAB — 2026</sub></p>
