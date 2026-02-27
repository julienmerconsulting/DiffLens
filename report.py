"""
DiffLens - Assemblage du rapport multi-couches JSON.
"""

def _dedup_shapes(structure_changes, shape_changes, tolerance=10):
    """Supprimer les shapes qui dupliquent un element structure (meme position +-tolerance)."""
    struct_pos = set()
    for c in structure_changes:
        if "position" in c:
            struct_pos.add((c["position"][0], c["position"][1]))
    deduped = []
    for s in shape_changes:
        if "position" not in s:
            deduped.append(s)
            continue
        sx, sy = s["position"][0], s["position"][1]
        if not any(abs(sx - px) < tolerance and abs(sy - py) < tolerance for px, py in struct_pos):
            deduped.append(s)
    return deduped

def build_report(cmp_id, timestamp, label, text, structure, color, ssim_data, shapes):
    """Assembler le rapport final a partir des 5 couches."""
    # Dedupliquer shapes vs structure avant assemblage
    shapes = _dedup_shapes(structure, shapes)
    all_c = text + structure + color + shapes
    count = lambda sev: sum(1 for c in all_c if c.get("severity") == sev)
    ssim_json = {k: v for k, v in ssim_data.items() if k != "heatmap"}
    return {
        "id": cmp_id, "timestamp": timestamp.isoformat(), "label": label,
        "images": {"before": f"/api/images/{cmp_id}/before.png", "after": f"/api/images/{cmp_id}/after.png"},
        "summary": {"ssim_global": ssim_data["ssim_global"], "total_changes": len(all_c),
                     "critical": count("critical"), "warning": count("warning"), "info": count("info"),
                     "stability_percent": ssim_data["stability_percent"]},
        "layers": {"text": text, "structure": structure, "color": color, "ssim": ssim_json, "shapes": shapes}
    }
