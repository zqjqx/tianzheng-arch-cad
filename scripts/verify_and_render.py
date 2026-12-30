# -*- coding: utf-8 -*-
"""
天正 T3 风格建筑 DXF 质检与黑底配色渲染脚本
已修正支持：LWPOLYLINE const_width / start_width / end_width / bulge、SOLID、HATCH、DIMENSION(MTEXT)、TEXT width_factor。

用法:
  python -X utf8 verify_and_render.py --dxf <path.dxf> [--out-dir <png_dir>] [--audit-only]
"""
import argparse
import math
import os
from collections import Counter
import ezdxf


ACI = {
    1: "#ff3333",
    2: "#ffff33",
    3: "#33ff33",
    4: "#33ffff",
    5: "#3366ff",
    6: "#ff33ff",
    7: "#ffffff",
    8: "#787878",
    9: "#b8b8b8",
    21: "#ff9966",
}


def resolve_color(e, doc, parent_col=None):
    c = e.dxf.get("color", 256)
    if c == 0 and parent_col:
        return parent_col
    if c == 256 or c == 0:
        if e.dxf.layer == "0" and parent_col:
            return parent_col
        lay = doc.layers.get(e.dxf.layer) if e.dxf.layer in doc.layers else None
        c = lay.color if lay else 7
    return ACI.get(abs(c), "#d0d0d0")


def xform_pt(px, py, ins_x, ins_y, sx, sy, rot_deg):
    x1, y1 = px * sx, py * sy
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    return (ins_x + x1 * ca - y1 * sa, ins_y + x1 * sa + y1 * ca)


def bulge_arc_pts(p1, p2, bulge, n=24):
    if abs(bulge) < 1e-6:
        return [p1, p2]
    theta = 4.0 * math.atan(bulge)
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    d = math.hypot(dx, dy)
    if d < 1e-9:
        return [p1]
    radius = d / (2.0 * abs(math.sin(theta / 2.0)))
    ux, uy = -dy / d, dx / d
    sgn = math.copysign(1.0, bulge)
    h = radius * math.cos(theta / 2.0)
    mx, my = (p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0
    cx, cy = mx + sgn * h * ux, my + sgn * h * uy
    a1 = math.atan2(p1[1] - cy, p1[0] - cx)
    return [
        (cx + radius * math.cos(a1 + theta * k / n), cy + radius * math.sin(a1 + theta * k / n))
        for k in range(n + 1)
    ]


def detect_sheets(doc):
    """依据 T_BORDER / T-BORDER 矩形自动识别每张图幅范围；若无图框则返回全图包络"""
    msp = doc.modelspace()
    borders = []
    for e in msp.query("LWPOLYLINE"):
        if e.dxf.layer in ("T_BORDER", "T-BORDER"):
            pts = list(e.get_points())
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                borders.append((min(xs), min(ys), max(xs), max(ys)))
    if not borders:
        xs, ys = [], []
        for e in msp:
            t = e.dxftype()
            if t == "LINE":
                xs.extend([e.dxf.start.x, e.dxf.end.x])
                ys.extend([e.dxf.start.y, e.dxf.end.y])
            elif t == "LWPOLYLINE":
                for p in e.get_points():
                    xs.append(p[0])
                    ys.append(p[1])
            elif t == "CIRCLE":
                r = e.dxf.radius
                xs.extend([e.dxf.center.x - r, e.dxf.center.x + r])
                ys.extend([e.dxf.center.y - r, e.dxf.center.y + r])
            elif t == "TEXT":
                xs.append(e.dxf.insert.x)
                ys.append(e.dxf.insert.y)
        if not xs:
            return []
        return [("SHEET_1", (min(xs), min(ys), max(xs), max(ys)))]

    borders.sort(key=lambda b: (-round(b[1] / 10000.0), b[0]))
    sheets = []
    for idx, b in enumerate(borders):
        title = f"Sheet_{idx + 1}"
        for e in msp.query("TEXT"):
            if e.dxf.layer in ("T_TITLE", "T-TITLE"):
                p = e.dxf.insert
                if b[0] <= p.x <= b[2] and b[1] <= p.y <= b[3] and "图号" in e.dxf.text:
                    title = e.dxf.text.replace("图号", "").strip()
                    break
        sheets.append((title, b))
    return sheets


def audit_dxf(doc):
    msp = doc.modelspace()
    layers = Counter(e.dxf.layer for e in msp)
    stray = {k: layers[k] for k in ("0", "123", "A-WALL") if layers.get(k, 0) > 0}
    non_upper = {k: v for k, v in layers.items() if k not in ("0", "Defpoints") and ("-" in k or k != k.upper())}
    sheets = detect_sheets(doc)

    total_crossings = 0
    sheet_reports = []
    for name, (bx0, by0, bx1, by1) in sheets:
        wall_lines = []
        for e in msp.query("LINE"):
            if e.dxf.layer == "WALL" and bx0 <= e.dxf.start.x <= bx1 and by0 <= e.dxf.start.y <= by1:
                wall_lines.append((e.dxf.start.x, e.dxf.start.y, e.dxf.end.x, e.dxf.end.y))

        win_ins = []
        crossings = []
        for e in msp.query("INSERT"):
            if e.dxf.layer == "WINDOW" and bx0 <= e.dxf.insert.x <= bx1 and by0 <= e.dxf.insert.y <= by1:
                win_ins.append(e)
                if e.dxf.name == "$DORLIB2D$00000127":
                    continue
                rot = round(e.dxf.rotation % 360)
                w = abs(e.dxf.xscale)
                cx, cy = e.dxf.insert.x, e.dxf.insert.y
                margin = max(w * 0.12, 80.0)
                half = w / 2.0 - margin
                if half <= 20:
                    continue
                if rot in (0, 180):
                    ox0, ox1, oy0, oy1 = cx - half, cx + half, cy - 60.0, cy + 60.0
                else:
                    ox0, ox1, oy0, oy1 = cx - 60.0, cx + 60.0, cy - half, cy + half
                for x1, y1, x2, y2 in wall_lines:
                    lx0, lx1 = min(x1, x2), max(x1, x2)
                    ly0, ly1 = min(y1, y2), max(y1, y2)
                    if rot in (0, 180) and abs(y1 - y2) < 1.0 and oy0 <= y1 <= oy1:
                        if min(lx1, ox1) - max(lx0, ox0) > 5.0:
                            crossings.append((e.dxf.name, round(cx, 0), round(cy, 0), round(w, 0)))
                    elif rot in (90, 270) and abs(x1 - x2) < 1.0 and ox0 <= x1 <= ox1:
                        if min(ly1, oy1) - max(ly0, oy0) > 5.0:
                            crossings.append((e.dxf.name, round(cx, 0), round(cy, 0), round(w, 0)))
        total_crossings += len(crossings)
        sheet_reports.append((name, len(wall_lines), len(win_ins), crossings))

    return {
        "total_entities": len(msp),
        "layers": dict(sorted(layers.items())),
        "stray_layers": stray,
        "non_upper_layers": non_upper,
        "total_crossings": total_crossings,
        "sheets": sheet_reports,
    }


def _decode_acad_text(s):
    return (
        str(s)
        .replace("%%p", "±")
        .replace("%%P", "±")
        .replace("%%d", "°")
        .replace("%%D", "°")
        .replace("%%c", "Ø")
        .replace("%%C", "Ø")
    )


def _draw_thick_seg(ax, p1, p2, w1, w2, col, MpPolygon):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    d = math.hypot(dx, dy)
    if d < 1e-9:
        return
    nx, ny = -dy / d, dx / d
    poly = [
        (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2),
        (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2),
        (p2[0] - nx * w2 / 2, p2[1] - ny * w2 / 2),
        (p2[0] + nx * w2 / 2, p2[1] + ny * w2 / 2),
    ]
    ax.add_patch(MpPolygon(poly, closed=True, facecolor=col, edgecolor=col, lw=0.2))


def render_sheets(doc, out_dir, bbox=None, title_override=None, out_name=None):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle as MpCircle, Polygon as MpPolygon

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    os.makedirs(out_dir, exist_ok=True)

    def draw_ent(ax, e, xr, yr, fig_h_pt, lw_scale=0.95, parent_col=None, xform=None):
        t = e.dxftype()
        col = resolve_color(e, doc, parent_col)
        view_h = max(1.0, yr[1] - yr[0])

        def xf(p):
            return (p[0], p[1]) if xform is None else xform_pt(p[0], p[1], *xform)

        if t == "LINE":
            p1, p2 = xf((e.dxf.start.x, e.dxf.start.y)), xf((e.dxf.end.x, e.dxf.end.y))
            if max(p1[0], p2[0]) < xr[0] or min(p1[0], p2[0]) > xr[1] or max(p1[1], p2[1]) < yr[0] or min(p1[1], p2[1]) > yr[1]:
                return
            ls = "--" if e.dxf.layer in ("A_VOID", "A_PROJ", "A-VOID", "A-PROJ") else ("-." if e.dxf.layer == "DOTE" else "-")
            lw = 0.45 * lw_scale if e.dxf.layer in ("DOTE", "A_FURN", "A_SHELF", "A_FIXT", "A-FURN", "A-SHELF", "A-FIXT") else 0.85 * lw_scale
            alpha = 0.65 if e.dxf.layer in ("A_FURN", "A_SHELF", "A_FIXT", "A-FURN", "A-SHELF", "A-FIXT") else 1.0
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=col, lw=lw, ls=ls, alpha=alpha)
        elif t == "LWPOLYLINE":
            raw = list(e.get_points("xyseb"))
            if not raw:
                return
            cw = float(e.dxf.get("const_width", 0.0) or 0.0)
            sc = abs(xform[2]) if xform else 1.0
            n = len(raw)
            segs = n if e.closed else n - 1
            ls = "--" if e.dxf.layer in ("A_VOID", "A_PROJ", "A-VOID", "A-PROJ") else "-"
            lw = 0.45 * lw_scale if e.dxf.layer in ("A_FURN", "A_SHELF", "A_FIXT", "A-FURN", "A-SHELF", "A-FIXT") else 0.85 * lw_scale
            alpha = 0.65 if e.dxf.layer in ("A_FURN", "A_SHELF", "A_FIXT", "A-FURN", "A-SHELF", "A-FIXT") else 1.0
            for i in range(segs):
                x1, y1, sw, ew, b = raw[i]
                x2, y2, _, _, _ = raw[(i + 1) % n]
                w1 = (float(sw) if float(sw) > 0 else cw) * sc
                w2 = (float(ew) if float(ew) > 0 else cw) * sc
                p1, p2 = xf((float(x1), float(y1))), xf((float(x2), float(y2)))
                pad = max(w1, w2, 200.0)
                if max(p1[0], p2[0]) < xr[0] - pad or min(p1[0], p2[0]) > xr[1] + pad or max(p1[1], p2[1]) < yr[0] - pad or min(p1[1], p2[1]) > yr[1] + pad:
                    continue
                if abs(b) > 1e-5:
                    pts = bulge_arc_pts(p1, p2, float(b), 24)
                    if w1 > 1.0 or w2 > 1.0:
                        for k in range(len(pts) - 1):
                            t1 = w1 + (w2 - w1) * k / (len(pts) - 1)
                            t2 = w1 + (w2 - w1) * (k + 1) / (len(pts) - 1)
                            _draw_thick_seg(ax, pts[k], pts[k + 1], t1, t2, col, MpPolygon)
                    else:
                        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=col, lw=lw, ls=ls, alpha=alpha)
                else:
                    if w1 > 1.0 or w2 > 1.0:
                        _draw_thick_seg(ax, p1, p2, w1, w2, col, MpPolygon)
                    else:
                        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=col, lw=lw, ls=ls, alpha=alpha)
        elif t == "CIRCLE":
            cx, cy = xf((e.dxf.center.x, e.dxf.center.y))
            r = e.dxf.radius * (abs(xform[2]) if xform else 1.0)
            if xr[0] - r <= cx <= xr[1] + r and yr[0] - r <= cy <= yr[1] + r:
                ax.add_patch(MpCircle((cx, cy), r, fill=False, edgecolor=col, lw=0.8 * lw_scale))
        elif t == "ARC":
            cx0, cy0, r0 = e.dxf.center.x, e.dxf.center.y, e.dxf.radius
            a1, a2 = e.dxf.start_angle, e.dxf.end_angle
            span = (a2 - a1) % 360.0 or 360.0
            pts = [
                xf((cx0 + r0 * math.cos(math.radians(a1 + span * k / 24.0)),
                    cy0 + r0 * math.sin(math.radians(a1 + span * k / 24.0))))
                for k in range(25)
            ]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            if max(xs) < xr[0] or min(xs) > xr[1] or max(ys) < yr[0] or min(ys) > yr[1]:
                return
            ax.plot(xs, ys, color=col, lw=0.8 * lw_scale)
        elif t == "SOLID":
            vs = [xf((e.dxf.get(k).x, e.dxf.get(k).y)) for k in ("vtx0", "vtx1", "vtx3", "vtx2")]
            xs = [p[0] for p in vs]
            ys = [p[1] for p in vs]
            if not (max(xs) < xr[0] or min(xs) > xr[1] or max(ys) < yr[0] or min(ys) > yr[1]):
                ax.add_patch(MpPolygon(vs, closed=True, facecolor=col, edgecolor="none"))
        elif t == "HATCH":
            for path in e.paths:
                if hasattr(path, "vertices") and len(path.vertices) >= 3:
                    pts = [xf((v[0], v[1])) for v in path.vertices]
                    xs = [p[0] for p in pts]
                    ys = [p[1] for p in pts]
                    if max(xs) < xr[0] or min(xs) > xr[1] or max(ys) < yr[0] or min(ys) > yr[1]:
                        continue
                    ax.add_patch(MpPolygon(pts, closed=True, facecolor=col, edgecolor="none", alpha=0.85))
        elif t == "TEXT":
            halign = int(e.dxf.get("halign", 0) or 0)
            valign = int(e.dxf.get("valign", 0) or 0)
            use_align = (halign != 0 or valign != 0) and e.dxf.hasattr("align_point")
            raw_pt = e.dxf.align_point if use_align else e.dxf.insert
            p = xf((raw_pt.x, raw_pt.y))
            if xr[0] <= p[0] <= xr[1] and yr[0] <= p[1] <= yr[1]:
                wfac = float(e.dxf.get("width", 1.0) or 1.0)
                fs = max(4.0, min(28.0, (e.dxf.height / view_h) * fig_h_pt * 0.88 * min(1.0, math.sqrt(max(wfac, 0.3)))))
                ha = "left" if halign == 0 else ("center" if halign in (1, 4) else "right")
                va = "bottom" if valign in (0, 1) else ("center" if valign == 2 else "top")
                ax.text(p[0], p[1], _decode_acad_text(e.dxf.text), color=col, fontsize=fs,
                        rotation=e.dxf.rotation, ha=ha, va=va, clip_on=True)
        elif t == "MTEXT":
            p = xf((e.dxf.insert.x, e.dxf.insert.y))
            if xr[0] <= p[0] <= xr[1] and yr[0] <= p[1] <= yr[1]:
                fs = max(4.0, min(24.0, (e.dxf.char_height / view_h) * fig_h_pt * 0.85))
                rot = e.dxf.get("rotation", 0.0)
                txt = e.plain_text() if hasattr(e, "plain_text") else e.text
                ax.text(p[0], p[1], txt, color=col, fontsize=fs,
                        rotation=rot, ha="center", va="center", clip_on=True)
        elif t == "INSERT":
            p = e.dxf.insert
            if not (xr[0] - 10000 <= p.x <= xr[1] + 10000 and yr[0] - 10000 <= p.y <= yr[1] + 10000):
                return
            if e.dxf.name in doc.blocks:
                blk = doc.blocks.get(e.dxf.name)
                xf_tup = (p.x, p.y, e.dxf.xscale, e.dxf.yscale, e.dxf.rotation)
                for be in blk:
                    if be.dxftype() != "ATTDEF":
                        draw_ent(ax, be, xr, yr, fig_h_pt, lw_scale=lw_scale, parent_col=col, xform=xf_tup)
                for att in e.attribs:
                    ap = att.dxf.insert
                    if att.dxf.text and xr[0] <= ap.x <= xr[1] and yr[0] <= ap.y <= yr[1]:
                        fs = max(4.5, min(22.0, (att.dxf.height / view_h) * fig_h_pt * 0.85))
                        ax.text(ap.x, ap.y, _decode_acad_text(att.dxf.text), color="#ffffff",
                                fontsize=fs, ha="left", va="bottom", clip_on=True)
        elif t == "DIMENSION":
            blk = e.get_geometry_block()
            if blk:
                for be in blk:
                    draw_ent(ax, be, xr, yr, fig_h_pt, lw_scale=lw_scale * 0.9, parent_col=col)

    targets = [(title_override or "VIEW", bbox)] if bbox else detect_sheets(doc)
    rendered = []
    for name, (bx0, by0, bx1, by1) in targets:
        pad_x = (bx1 - bx0) * 0.04
        pad_y = (by1 - by0) * 0.04
        xr = (bx0 - pad_x, bx1 + pad_x)
        yr = (by0 - pad_y, by1 + pad_y)
        aspect = max(0.5, min(3.2, (xr[1] - xr[0]) / max(1.0, yr[1] - yr[0])))
        fig_h = 9.0
        fig_w = max(8.0, min(18.0, fig_h * aspect))
        fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=150)
        fig.patch.set_facecolor("black")
        ax.set_facecolor("black")
        fig_h_pt = fig_h * 72.0
        for e in doc.modelspace():
            draw_ent(ax, e, xr, yr, fig_h_pt, lw_scale=0.95)
        ax.set_xlim(xr)
        ax.set_ylim(yr)
        ax.set_aspect("equal")
        ax.set_title(f"{name} (T3)", color="white", fontsize=11)
        ax.axis("off")
        plt.tight_layout()
        out_png = os.path.join(out_dir, out_name or f"{name}.png")
        plt.savefig(out_png, facecolor="black")
        plt.close(fig)
        rendered.append(out_png)
    return rendered


def main():
    ap = argparse.ArgumentParser(description="Audit and render Tianzheng T3 style DXF plans.")
    ap.add_argument("--dxf", required=True, help="Path to DXF file")
    ap.add_argument("--out-dir", default="", help="Output directory for rendered PNGs")
    ap.add_argument("--audit-only", action="store_true", help="Only run geometric and layer audit")
    args = ap.parse_args()

    doc = ezdxf.readfile(args.dxf)
    res = audit_dxf(doc)
    print(f"Total entities: {res['total_entities']}")
    print(f"Stray layers (0/123/A-WALL): {res['stray_layers']}")
    print(f"Non-uppercase/hyphenated layers: {res['non_upper_layers']}")
    for name, nw, ni, crs in res["sheets"]:
        print(f"  {name:8s}: WALL_lines={nw:4d}, WINDOW_inserts={ni:3d}, interior_wall_crossings={len(crs)}")
        for c in crs[:5]:
            print("    CROSS:", c)

    if not args.audit_only:
        out_dir = args.out_dir or os.path.join(os.path.dirname(os.path.abspath(args.dxf)), "t3_preview_png")
        pngs = render_sheets(doc, out_dir)
        for p in pngs:
            print("Rendered:", p)

    if res["total_crossings"] > 0 or res["stray_layers"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
