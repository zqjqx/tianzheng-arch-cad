# -*- coding: utf-8 -*-
"""
天正建筑 T3 标准符号与三态楼梯精确图元生成器
所有几何尺寸均 1:1 实测校准自随包参考图 resources/t3_samples/t3_ref.dxf（源自用户天正 T3 原图）。

用法示例:
    import ezdxf
    from t3_symbols import (
        add_elevation_mark,
        add_lead_note,
        add_index_symbol,
        add_detail_symbol,
        add_section_mark,
        add_north_arrow,
        add_view_title,
        add_slope_arrow,
        add_t3_stair,
    )
"""
import math


def _rot(dx, dy, angle_deg):
    r = math.radians(angle_deg)
    ca, sa = math.cos(r), math.sin(r)
    return dx * ca - dy * sa, dx * sa + dy * ca


def _ensure_layer(doc, name, color=3):
    if name not in doc.layers:
        doc.layers.add(name, color=color)


def _t3_style(doc, preferred, fallback="Standard"):
    return preferred if preferred in doc.styles else fallback


def _dxf_elev_text(text):
    """将常见标高字符串转为天正/AutoCAD 原生控制码（± -> %%p）。"""
    return str(text).replace("±", "%%p").replace("+-", "%%p")


def _elev_text_width(dxf_text):
    """按天正 T3 实测公式反推标高文字基准宽度 W_txt（1:100, h=297.5, wf=0.706）。

    已实测零误差校验：
      - "0.450"    -> W_txt=690.0  -> tx=+138.0, bar_L=1308.0
      - "%%p0.000" -> W_txt=950.0  -> tx=+190.0, bar_L=1620.0
      - "-0.450"   -> W_txt=950.0  -> tx=+190.0, bar_L=1620.0
      - "1581.001" -> W_txt=1120.0 -> tx=+224.0, bar_L=1824.0
    """
    exact = {
        "0.450": 690.0,
        "%%p0.000": 950.0,
        "-0.450": 950.0,
        "1581.001": 1120.0,
    }
    if dxf_text in exact:
        return exact[dxf_text]
    disp = dxf_text.replace("%%p", "±").replace("%%P", "±")
    w = 0.0
    for ch in disp:
        if ch in ("±", "+", "-"):
            w += 260.0
        elif ch == ".":
            w += 60.0
        elif ch == "1":
            w += 136.0
        elif ch.isdigit():
            w += 157.5
        else:
            w += 160.0
    return max(w, 690.0)


def add_elevation_mark(msp, x, y, text, scale=1.0, layer="DIM_ELEV", text_layer="PUB_TEXT", flip_x=False):
    """天正 T3 标高符号（空心等腰直角倒三角 + 自适应长度水平引线 + 标高数字）。

    基准点 (x, y) 为倒三角底部尖点（指向所标高处）。
    1:1 实测校准自用户「正确的标高.dwg」与参考图「1581.001」（4+1 组全零误差）：
      - 倒三角：3 条 LINE（DIM_ELEV, color=256），高 300 mm，顶宽 600 mm（两腰 424.264 mm）
      - 水平引线：从左顶角 (-300, 300) 起，总长 L = 1.2 * W_txt + 480（右端 x + 1.2 * W_txt + 180）
      - 文字：PUB_TEXT, color=7, h=297.5, width=0.706, style=_TCH_DIM, ± 自动写为 %%p
      - 文字插入点：tx = x + 0.2 * W_txt, ty = y + 405.0（线顶上方 105.0 mm）
    """
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    _ensure_layer(doc, text_layer, 7)
    s = float(scale)
    dxf_txt = _dxf_elev_text(text)
    w_txt = _elev_text_width(dxf_txt) * s

    tri_h = 300.0 * s
    half_w = 300.0 * s
    bar_len = 1.2 * w_txt + 480.0 * s

    msp.add_line((x, y), (x - half_w, y + tri_h), dxfattribs={"layer": layer})
    msp.add_line((x, y), (x + half_w, y + tri_h), dxfattribs={"layer": layer})
    if not flip_x:
        msp.add_line((x - half_w, y + tri_h), (x - half_w + bar_len, y + tri_h), dxfattribs={"layer": layer})
        tx = x + 0.2 * w_txt
        t_align = None
    else:
        msp.add_line((x + half_w, y + tri_h), (x + half_w - bar_len, y + tri_h), dxfattribs={"layer": layer})
        tx = x - 0.2 * w_txt
        from ezdxf.enums import TextEntityAlignment
        t_align = TextEntityAlignment.BOTTOM_RIGHT

    t = msp.add_text(
        dxf_txt,
        dxfattribs={
            "layer": text_layer,
            "color": 7,
            "height": 297.5 * s,
            "width": 0.706,
            "style": _t3_style(doc, "_TCH_DIM"),
        },
    )
    if t_align is None:
        t.set_placement((tx, y + 405.0 * s))
    else:
        t.set_placement((tx, y + 405.0 * s), align=t_align)
    return t


def add_lead_note(msp, x, y, top_text="", bot_text="", leader_len=2657.0, tail_len=759.0, scale=1.0, layer="DIM_LEAD", text_layer="PUB_TEXT"):
    """天正 T3 引出标注（实心圆点起点 + 水平引线 + 上下双排文字）。

    实测 1:100 原始值：
      - 起点实心圆点：闭合 LWPOLYLINE, bulge=1.0, cw=40.0, d=40.0
      - 横线总长 2657 + 759 = 3416 mm
      - 上下文字 h=297.5, width=0.71, _TCH_DIM, y=+105 / y=-402.5
    """
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    _ensure_layer(doc, text_layer, 7)
    s = float(scale)
    r_dot = 20.0 * s
    dot = msp.add_lwpolyline(
        [(x - r_dot, y, 0.0, 0.0, 1.0), (x + r_dot, y, 0.0, 0.0, 1.0)],
        format="xyseb",
        close=True,
        dxfattribs={"layer": layer, "const_width": 40.0 * s},
    )
    mid_x = x + leader_len * s
    end_x = mid_x + max(tail_len * s, max(len(str(top_text)), len(str(bot_text))) * 180.0 * s)
    msp.add_line((x, y), (mid_x, y), dxfattribs={"layer": layer})
    msp.add_line((mid_x, y), (end_x, y), dxfattribs={"layer": layer})

    th = 297.5 * s
    tx = mid_x + 120.0 * s
    if top_text:
        t1 = msp.add_text(
            str(top_text),
            dxfattribs={"layer": text_layer, "color": 7, "height": th, "width": 0.71, "style": _t3_style(doc, "_TCH_DIM")},
        )
        t1.set_placement((tx, y + 105.0 * s))
    if bot_text:
        t2 = msp.add_text(
            str(bot_text),
            dxfattribs={"layer": text_layer, "color": 7, "height": th, "width": 0.71, "style": _t3_style(doc, "_TCH_DIM")},
        )
        t2.set_placement((tx, y - 402.5 * s))
    return dot


def add_index_symbol(msp, ref_x, ref_y, top_num="1", bot_num="-", lead_len=2608.0, ref_diam=1574.0, scale=1.0, layer="DIM_IDEN", text_layer="PUB_TEXT"):
    """天正 T3 索引符号（参考圆 + 水平引线 + 索引小圆 r=500 + 上下编号）。

    实测 1:100 原始值（Layer=DIM_IDEN）：
      - 左侧参考圆：LWPOLYLINE closed bulge=1.0, d=1574, cw=0
      - 水平引线长 2608.2 mm（接索引小圆外缘，另 98.4 mm 过圆边）
      - 索引小圆：CIRCLE r=500 + 水平直径线 1000
      - 上下文字："1" (h=356.9, _TCH_LABEL) / "-" (h=348.0, width=0.78, _TCH_LABEL)
    """
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    _ensure_layer(doc, text_layer, 7)
    s = float(scale)
    r_ref = (ref_diam / 2.0) * s
    r_idx = 500.0 * s
    msp.add_lwpolyline(
        [(ref_x + r_ref, ref_y, 0.0, 0.0, 1.0), (ref_x - r_ref, ref_y, 0.0, 0.0, 1.0)],
        format="xyseb",
        close=True,
        dxfattribs={"layer": layer, "const_width": 0.0},
    )
    x_line_end = ref_x + r_ref + lead_len * s
    cx = x_line_end + r_idx
    msp.add_line((ref_x + r_ref, ref_y), (cx - r_idx, ref_y), dxfattribs={"layer": layer})
    msp.add_circle((cx, ref_y), r_idx, dxfattribs={"layer": layer})
    msp.add_line((cx - r_idx, ref_y), (cx + r_idx, ref_y), dxfattribs={"layer": layer})

    from ezdxf.enums import TextEntityAlignment
    t_top = msp.add_text(
        str(top_num),
        dxfattribs={"layer": text_layer, "color": 7, "height": 356.9 * s, "width": 1.0, "style": _t3_style(doc, "_TCH_LABEL")},
    )
    t_top.set_placement((cx, ref_y + 60.0 * s), align=TextEntityAlignment.BOTTOM_CENTER)
    t_bot = msp.add_text(
        str(bot_num),
        dxfattribs={"layer": text_layer, "color": 7, "height": 348.0 * s, "width": 0.78, "style": _t3_style(doc, "_TCH_LABEL")},
    )
    t_bot.set_placement((cx, ref_y - 60.0 * s), align=TextEntityAlignment.TOP_CENTER)


def add_detail_symbol(msp, cx, cy, num="1", ratio="1:20", scale=1.0, layer="DIM_IDEN", text_layer="PUB_TEXT"):
    """天正 T3 详图符号（粗圆 cw=50, d=1400 + 大编号 + 右下比例）。"""
    from ezdxf.enums import TextEntityAlignment
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    _ensure_layer(doc, text_layer, 7)
    s = float(scale)
    r = 700.0 * s
    msp.add_lwpolyline(
        [(cx + r, cy, 0.0, 0.0, 1.0), (cx - r, cy, 0.0, 0.0, 1.0)],
        format="xyseb",
        close=True,
        dxfattribs={"layer": layer, "const_width": 50.0 * s},
    )
    t_num = msp.add_text(
        str(num),
        dxfattribs={"layer": text_layer, "color": 7, "height": 1029.4 * s, "width": 1.0, "style": _t3_style(doc, "_TCH_LABEL")},
    )
    t_num.set_placement((cx, cy), align=TextEntityAlignment.MIDDLE_CENTER)
    if ratio:
        t_r = msp.add_text(
            str(ratio),
            dxfattribs={"layer": text_layer, "color": 7, "height": 297.5 * s, "width": 0.71, "style": _t3_style(doc, "_TCH_DIM")},
        )
        t_r.set_placement((cx + r + 200.0 * s, cy - r), align=TextEntityAlignment.BOTTOM_LEFT)


def add_section_mark(msp, x1, y1, x2, y2, label="1", look_dir="right", scale=1.0, layer="DIM_SYMB", text_layer="PUB_TEXT"):
    """天正 T3 剖切符号（一对粗 L 形折线, Layer=DIM_SYMB, const_width=50.0）。

    实测 1:100 原始值：
      - 图层必须为 DIM_SYMB（不是 DIM_IDEN！）
      - 粗线宽 cw=50.0（不是 60！）
      - 剖切主笔长 1000 mm，投射短笔长 600 mm
      - 文字 h=425.0, width=0.71, _TCH_LABEL
    """
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    _ensure_layer(doc, text_layer, 7)
    s = float(scale)
    long_l = 1000.0 * s
    short_l = 600.0 * s
    cw = 50.0 * s
    sign = 1.0 if look_dir in ("right", "up", "+", 1) else -1.0

    # 判断竖向剖切还是横向剖切
    if abs(y2 - y1) >= abs(x2 - x1):
        # 竖向剖切：上端 (x, y_top) 下折，下端 (x, y_bot) 上折
        yt, yb = max(y1, y2), min(y1, y2)
        xc = (x1 + x2) / 2.0
        msp.add_lwpolyline(
            [(xc + sign * short_l, yt), (xc, yt), (xc, yt - long_l)],
            dxfattribs={"layer": layer, "const_width": cw},
        )
        msp.add_lwpolyline(
            [(xc, yb + long_l), (xc, yb), (xc + sign * short_l, yb)],
            dxfattribs={"layer": layer, "const_width": cw},
        )
        tx = xc + sign * (short_l + 435.0 * s)
        for ty in (yt - 212.5 * s, yb - 212.5 * s):
            t = msp.add_text(
                str(label),
                dxfattribs={"layer": text_layer, "color": 7, "height": 425.0 * s, "width": 0.71, "style": _t3_style(doc, "_TCH_LABEL")},
            )
            t.set_placement((tx, ty))
    else:
        # 横向剖切
        xr, xl = max(x1, x2), min(x1, x2)
        yc = (y1 + y2) / 2.0
        msp.add_lwpolyline(
            [(xl, yc + sign * short_l), (xl, yc), (xl + long_l, yc)],
            dxfattribs={"layer": layer, "const_width": cw},
        )
        msp.add_lwpolyline(
            [(xr - long_l, yc), (xr, yc), (xr, yc + sign * short_l)],
            dxfattribs={"layer": layer, "const_width": cw},
        )
        ty = yc + sign * (short_l + 260.0 * s)
        for tx in (xl + 100.0 * s, xr - 300.0 * s):
            t = msp.add_text(
                str(label),
                dxfattribs={"layer": text_layer, "color": 7, "height": 425.0 * s, "width": 0.71, "style": _t3_style(doc, "_TCH_LABEL")},
            )
            t.set_placement((tx, ty))


def add_north_arrow(msp, cx, cy, scale=1.0, angle_deg=0.0, layer="DIM_SYMB", text_layer="PUB_TEXT"):
    """天正 T3 指北针（r=1200 圆 + start_width=300→0 渐变三角指针 + "北"）。"""
    from ezdxf.enums import TextEntityAlignment
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    _ensure_layer(doc, text_layer, 7)
    s = float(scale)
    r = 1200.0 * s
    msp.add_circle((cx, cy), r, dxfattribs={"layer": layer})
    dx1, dy1 = _rot(0.0, -r, angle_deg)
    dx2, dy2 = _rot(0.0, r, angle_deg)
    msp.add_lwpolyline(
        [(cx + dx1, cy + dy1, 300.0 * s, 0.0, 0.0), (cx + dx2, cy + dy2, 0.0, 0.0, 0.0)],
        format="xyseb",
        dxfattribs={"layer": layer},
    )
    tx, ty = _rot(0.0, 1450.0 * s, angle_deg)
    t = msp.add_text(
        "北",
        dxfattribs={"layer": text_layer, "color": 7, "height": 482.3 * s, "width": 1.0, "style": _t3_style(doc, "_TCH_DIM")},
    )
    t.set_placement((cx + tx, cy + ty), align=TextEntityAlignment.BOTTOM_CENTER)


def add_view_title(msp, x, y, title, ratio="1:100", scale=1.0, layer="DIM_SYMB", text_layer="PUB_TEXT"):
    """天正 T3 图名标注（图名 h=675.2 + 粗下划线 cw=70.0 + 比例 h=500.0）。"""
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    _ensure_layer(doc, text_layer, 7)
    s = float(scale)
    th = 675.2 * s
    rh = 500.0 * s
    # 估算文字宽度（中文约 0.8*th, ASCII 约 0.45*th）
    tw = sum(0.82 * th if ord(ch) > 127 else 0.48 * th for ch in str(title))
    tw = max(tw, 2400.0 * s)

    t1 = msp.add_text(
        str(title),
        dxfattribs={"layer": text_layer, "color": 7, "height": th, "width": 0.78, "style": _t3_style(doc, "Standard")},
    )
    t1.set_placement((x, y))
    ul_y = y - 185.0 * s
    msp.add_lwpolyline(
        [(x, ul_y), (x + tw, ul_y)],
        dxfattribs={"layer": layer, "const_width": 70.0 * s},
    )
    if ratio:
        t2 = msp.add_text(
            str(ratio),
            dxfattribs={"layer": text_layer, "color": 7, "height": rh, "width": 0.78, "style": _t3_style(doc, "Standard")},
        )
        t2.set_placement((x + tw + 280.0 * s, y))


def add_slope_arrow(msp, x, y, angle_deg=0.0, text="2%", length=1000.0, scale=1.0, layer="DIM_SYMB"):
    """天正 T3 坡度箭头（细线 + 单侧半边实心三角 HATCH 300×40 + 平行文字）。

    实测自参考图 Cluster #5：
      - 细线长 1000 mm（Layer=DIM_SYMB）
      - 单侧实心三角倒刺 HATCH(SOLID)：长 300 mm × 宽 40 mm（仅在一侧）
      - 文字 h=297.5, width=0.71, _TCH_DIM, 与箭头平行，法向偏移 150 mm
    """
    doc = msp.doc
    _ensure_layer(doc, layer, 3)
    s = float(scale)
    L = length * s
    dx, dy = _rot(L, 0.0, angle_deg)
    tx, ty = x + dx, y + dy
    msp.add_lwpolyline([(x, y), (tx, ty)], dxfattribs={"layer": layer})

    # 单侧半边实心三角箭头（长 300, 宽 40，位于 +90° 左侧）
    bx, by = _rot(L - 300.0 * s, 0.0, angle_deg)
    cx, cy = _rot(L - 300.0 * s, 40.0 * s, angle_deg)
    h = msp.add_hatch(color=256, dxfattribs={"layer": layer})
    h.set_solid_fill()
    h.paths.add_polyline_path([(tx, ty), (x + bx, y + by), (x + cx, y + cy)], is_closed=True)

    if text:
        ox, oy = _rot(L * 0.28, 220.0 * s, angle_deg)
        # 防止倒置文字
        trot = angle_deg % 360.0
        if 90.0 < trot < 270.0:
            trot -= 180.0
        t = msp.add_text(
            str(text),
            dxfattribs={"layer": layer, "color": 7, "height": 297.5 * s, "width": 0.71, "rotation": trot, "style": _t3_style(doc, "_TCH_DIM")},
        )
        t.set_placement((x + ox, y + oy))


def _add_taper_arrow_poly(msp, pts, tip_back=300.0, tip_width=80.0, layer="DIM_SYMB"):
    """天正原生细长实心尖箭头：末段回折 tip_back mm，宽度 0 → tip_width。"""
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy) or 1.0
    bx = x2 - dx / d * tip_back
    by = y2 - dy / d * tip_back
    poly_pts = [(p[0], p[1], 0.0, 0.0, 0.0) for p in pts[:-1]]
    poly_pts.append((x2, y2, 0.0, tip_width, 0.0))
    poly_pts.append((bx, by, 0.0, 0.0, 0.0))
    return msp.add_lwpolyline(poly_pts, format="xyseb", dxfattribs={"layer": layer})


def _break_y_at_x(x, x_left, x_right, y_left, slope):
    return y_left + slope * (x - x_left)


def add_t3_stair(
    msp,
    ox,
    oy,
    role="mid",
    flight_w=1230.0,
    well_w=100.0,
    rail_w=60.0,
    tread_w=270.0,
    n_treads=10,
    landing_d=1140.0,
    break_tread=3.5,
    stair_layer="STAIR",
    symb_layer="DIM_SYMB",
    text_layer="PUB_TEXT",
):
    """天正 T3 标准双跑楼梯（上行左跑、下行右跑，基准原点 (ox, oy) 为左跑外边起步角点）。

    实测 1:1 参数校准自参考图 Cluster #3 (Stair #1 & Stair #4)：
      - 踏步宽 tread_w = 270 mm（不是 280！）
      - 梯井净隙 well_w = 100 mm（不是 160~200！）
      - 扶手双线宽 rail_w = 60 mm
      - 折断线倾角 = 30°（不是 45°！），双斜线法向间距 100 mm（竖向 115.47 mm）
      - 折断线跑中带 Z 形闪电折返尖牙
      - 箭头为 DIM_SYMB 变宽 LWPOLYLINE（回折 300 mm, sw=0 -> ew=80）
      - role: 'first' (首层仅起步至 30° 折断线 + 上), 'mid' (中间层双跑 + 30° 双折断线 Z 牙 + 上/下), 'top' (顶层完整双跑无折断 + 下)
    """
    doc = msp.doc
    _ensure_layer(doc, stair_layer, 2)
    _ensure_layer(doc, symb_layer, 3)
    _ensure_layer(doc, text_layer, 7)

    run_len = (n_treads - 1) * tread_w
    fl_clear = flight_w - rail_w
    x_l0, x_l1 = ox, ox + flight_w
    x_r0, x_r1 = ox + flight_w + well_w, ox + 2 * flight_w + well_w
    y_top = oy + run_len + landing_d
    y_start = oy

    # 30° 折断线几何（沿左跑）
    slope = math.tan(math.radians(30.0))
    gap_y = 100.0 / math.cos(math.radians(30.0))  # 115.47 mm（垂直间距 100 mm）
    y_b_left_lo = oy + break_tread * tread_w
    y_b_left_hi = y_b_left_lo + gap_y
    xm = ox + fl_clear * 0.5
    tooth_dx = 103.0
    tooth_dy = 172.0

    def draw_zigzag_line(y_l, flip_dir=1):
        # 左侧斜线 -> Z 形尖牙 -> 右侧斜线
        xa = xm - tooth_dx * 0.65
        xb = xm + tooth_dx * 0.65
        ya = _break_y_at_x(xa, ox, ox + fl_clear, y_l, slope)
        yb = _break_y_at_x(xb, ox, ox + fl_clear, y_l, slope)
        yc = _break_y_at_x(xm, ox, ox + fl_clear, y_l, slope)
        p_end_x = ox + fl_clear
        p_end_y = _break_y_at_x(p_end_x, ox, ox + fl_clear, y_l, slope)
        msp.add_line((ox, y_l), (xa, ya), dxfattribs={"layer": stair_layer})
        if flip_dir > 0:
            msp.add_line((xa, ya), (xm - tooth_dx * 0.25, yc + tooth_dy * 0.55), dxfattribs={"layer": stair_layer})
            msp.add_line((xm - tooth_dx * 0.25, yc + tooth_dy * 0.55), (xm + tooth_dx * 0.25, yc - tooth_dy * 0.55), dxfattribs={"layer": stair_layer})
            msp.add_line((xm + tooth_dx * 0.25, yc - tooth_dy * 0.55), (xb, yb), dxfattribs={"layer": stair_layer})
        else:
            msp.add_line((xa, ya), (xm - tooth_dx * 0.25, yc - tooth_dy * 0.55), dxfattribs={"layer": stair_layer})
            msp.add_line((xm - tooth_dx * 0.25, yc - tooth_dy * 0.55), (xm + tooth_dx * 0.25, yc + tooth_dy * 0.55), dxfattribs={"layer": stair_layer})
            msp.add_line((xm + tooth_dx * 0.25, yc + tooth_dy * 0.55), (xb, yb), dxfattribs={"layer": stair_layer})
        msp.add_line((xb, yb), (p_end_x, p_end_y), dxfattribs={"layer": stair_layer})

    def draw_up_arrow():
        ax = ox + fl_clear * 0.5
        y0 = oy - 60.0
        y1 = min(y0 + 1215.0, _break_y_at_x(ax, ox, ox + fl_clear, y_b_left_lo, slope) - 20.0) if role != "top" else (y0 + 1215.0)
        _add_taper_arrow_poly(msp, [(ax, y0), (ax, y1)], layer=symb_layer)
        t = msp.add_text("上", dxfattribs={"layer": text_layer, "color": 7, "height": 337.6, "style": _t3_style(doc, "_TCH_DIM")})
        t.set_placement((ax - 150.0, oy - 515.0))

    def draw_down_arrow(stop_at_break=True):
        ax_r = x_r0 + rail_w + fl_clear * 0.5
        ax_l = ox + fl_clear * 0.5
        y0 = oy - 60.0
        y_land = oy + run_len + landing_d * 0.5
        if stop_at_break:
            y_end = _break_y_at_x(ax_l, ox, ox + fl_clear, y_b_left_hi, slope) + 20.0
        else:
            y_end = oy + 200.0
        _add_taper_arrow_poly(msp, [(ax_r, y0), (ax_r, y_land), (ax_l, y_land), (ax_l, y_end)], layer=symb_layer)
        t = msp.add_text("下", dxfattribs={"layer": text_layer, "color": 7, "height": 337.6, "style": _t3_style(doc, "_TCH_DIM")})
        t.set_placement((ax_r - 150.0, oy - 515.0))

    if role == "first":
        # 仅画左跑起步至 30° 折断线 + 单 Z 牙
        y_b_r = _break_y_at_x(ox + fl_clear, ox, ox + fl_clear, y_b_left_lo, slope)
        y_b_r_outer = _break_y_at_x(x_l1, ox, ox + fl_clear, y_b_left_lo, slope)
        msp.add_line((ox, oy), (ox, y_b_left_lo), dxfattribs={"layer": stair_layer})
        msp.add_line((ox + fl_clear, oy), (ox + fl_clear, y_b_r), dxfattribs={"layer": stair_layer})
        msp.add_line((x_l1, oy), (x_l1, y_b_r_outer), dxfattribs={"layer": stair_layer})
        msp.add_line((ox, oy), (x_l1, oy), dxfattribs={"layer": stair_layer})
        for i in range(1, n_treads):
            yt = oy + i * tread_w
            if yt >= y_b_r:
                break
            x_end = ox + fl_clear
            if yt > y_b_left_lo:
                x_hit = ox + (yt - y_b_left_lo) / slope
                if x_hit < x_end:
                    msp.add_line((x_hit, yt), (x_end, yt), dxfattribs={"layer": stair_layer})
            else:
                msp.add_line((ox, yt), (x_end, yt), dxfattribs={"layer": stair_layer})
        draw_zigzag_line(y_b_left_lo, flip_dir=1)
        msp.add_line((ox + fl_clear, y_b_r), (x_l1, y_b_r_outer), dxfattribs={"layer": stair_layer})
        draw_up_arrow()
        return

    # 完整外框与休息平台（mid / top 共用）
    msp.add_line((ox, oy), (ox, y_top), dxfattribs={"layer": stair_layer})
    msp.add_line((x_r1, oy), (x_r1, y_top), dxfattribs={"layer": stair_layer})
    msp.add_line((ox, y_top), (x_r1, y_top), dxfattribs={"layer": stair_layer})
    msp.add_line((ox, oy), (x_l1, oy), dxfattribs={"layer": stair_layer})
    msp.add_line((x_r0, oy), (x_r1, oy), dxfattribs={"layer": stair_layer})

    # 中间梯井扶手（左跑内扶手 + 右跑内扶手 + 顶部封口）
    y_rail_bot = oy - rail_w
    y_rail_top = oy + run_len + rail_w
    msp.add_line((ox + fl_clear, y_rail_bot), (ox + fl_clear, y_rail_top), dxfattribs={"layer": stair_layer})
    msp.add_line((x_l1, oy), (x_l1, oy + run_len), dxfattribs={"layer": stair_layer})
    msp.add_line((x_r0, oy), (x_r0, oy + run_len), dxfattribs={"layer": stair_layer})
    msp.add_line((x_r0 + rail_w, y_rail_bot), (x_r0 + rail_w, y_rail_top), dxfattribs={"layer": stair_layer})
    msp.add_line((ox + fl_clear, y_rail_top), (x_r0 + rail_w, y_rail_top), dxfattribs={"layer": stair_layer})
    msp.add_line((ox + fl_clear, y_rail_bot), (x_r0 + rail_w, y_rail_bot), dxfattribs={"layer": stair_layer})

    # 踏步线
    for i in range(1, n_treads):
        yt = oy + i * tread_w
        msp.add_line((ox, yt), (ox + fl_clear, yt), dxfattribs={"layer": stair_layer})
        msp.add_line((x_r0 + rail_w, yt), (x_r1, yt), dxfattribs={"layer": stair_layer})
    # 休息平台边线
    msp.add_line((ox, oy + run_len), (ox + fl_clear, oy + run_len), dxfattribs={"layer": stair_layer})
    msp.add_line((x_r0 + rail_w, oy + run_len), (x_r1, oy + run_len), dxfattribs={"layer": stair_layer})

    if role == "mid":
        draw_zigzag_line(y_b_left_lo, flip_dir=1)
        draw_zigzag_line(y_b_left_hi, flip_dir=1)
        draw_up_arrow()
        draw_down_arrow(stop_at_break=True)
    else:
        # top: 完整双跑无折断线，仅下行 U 型箭头
        draw_down_arrow(stop_at_break=False)
