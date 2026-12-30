# -*- coding: utf-8 -*-
"""
将任意建筑 CAD (DXF) 中的图层名按天正 T3 规范（英文大写 + 下划线 _）重命名，
并同步修正各图层的标准 ACI 颜色、线型与线宽。

用法:
  python -X utf8 normalize_layers.py --in <input.dxf> --out <output.dxf>
"""
import argparse
import re
import ezdxf

# 标准天正 T3 图层定义 (图层名, ACI颜色, 线型, 线宽)
T3_LAYER_SPECS = {
    "DOTE":        (1, "Continuous", -3),
    "AXIS":        (3, "Continuous", -3),
    "AXIS_TEXT":   (7, "Continuous", -3),
    "WALL":        (9, "Continuous", -3),
    "COLUMN":      (9, "Continuous", -3),
    "PUB_HATCH":   (8, "Continuous", -3),
    "STAIR":       (2, "Continuous", -3),
    "EVTR":        (2, "Continuous", -3),
    "WINDOW":      (4, "Continuous", -3),
    "WINDOW_TEXT": (7, "Continuous", -3),
    "BALCONY":     (6, "Continuous", -3),
    "GROUND":      (2, "Continuous", -3),
    "ROOF":        (4, "Continuous", -3),
    "DIM_SYMB":    (3, "Continuous", -3),
    "DIM_ELEV":    (3, "Continuous", -3),
    "DIM_IDEN":    (3, "Continuous", -3),
    "DIM_LEAD":    (3, "Continuous", -3),
    "PUB_DIM":     (3, "Continuous", -3),
    "PUB_TEXT":    (7, "Continuous", -3),
    "A_ROOM":      (7, "Continuous", 18),
    "A_TEXT":      (7, "Continuous", 18),
    "A_VOID":      (8, "GB_DASHED",  18),
    "A_PROJ":      (8, "GB_DASHED",  18),
    "A_RESCUE":    (1, "Continuous", 35),
    "A_FIXT":      (8, "Continuous", 18),
    "A_FURN":      (8, "Continuous", 18),
    "A_SHELF":     (8, "Continuous", 18),
    "S_GREEN":     (3, "Continuous", 15),
    "T_BORDER":    (7, "Continuous", 70),
    "T_TITLE":     (7, "Continuous", 35),
    "A_INDEX":     (5, "Continuous", 30),
}

# 常见 AI / AutoCAD / 中文图层 -> 天正 T3 标准英文大写_图层映射
LAYER_RENAME_MAP = {
    "A-AXIS": "DOTE",
    "A_AXIS": "DOTE",
    "AXIS_LINE": "DOTE",
    "轴线": "DOTE",
    "A-AXIS-TEXT": "AXIS",
    "A_AXIS_TEXT": "AXIS",
    "A-DIM": "AXIS",
    "A_DIM": "AXIS",
    "轴号": "AXIS",
    "A-WALL": "WALL",
    "A_WALL": "WALL",
    "A-WALL-FIRE": "WALL",
    "A_WALL_FIRE": "WALL",
    "WALL-CL-120": "WALL",
    "WALL-CL-200": "WALL",
    "WALL-CL-240": "WALL",
    "WALL-CL-240-FIRE": "WALL",
    "PUB_WALL": "WALL",
    "墙": "WALL",
    "墙体": "WALL",
    "A-WALL-HATCH": "PUB_HATCH",
    "A_WALL_HATCH": "PUB_HATCH",
    "A-COLUMN": "COLUMN",
    "A_COLUMN": "COLUMN",
    "ANNO-COL": "COLUMN",
    "柱": "COLUMN",
    "柱子": "COLUMN",
    "A-STAIR": "STAIR",
    "A_STAIR": "STAIR",
    "ANNO-STAIR": "STAIR",
    "楼梯": "STAIR",
    "A-ELEV": "EVTR",
    "A_ELEV": "EVTR",
    "ANNO-ELEV": "EVTR",
    "电梯": "EVTR",
    "A-DOOR": "WINDOW",
    "A_DOOR": "WINDOW",
    "A-WINDOW": "WINDOW",
    "A_WINDOW": "WINDOW",
    "ANNO-OPEN": "WINDOW",
    "门窗": "WINDOW",
    "门": "WINDOW",
    "窗": "WINDOW",
    "A-ANNO-TAG": "WINDOW_TEXT",
    "A_ANNO_TAG": "WINDOW_TEXT",
    "ANNO-OPEN-TAG": "WINDOW_TEXT",
    "门窗编号": "WINDOW_TEXT",
    "A-ANNO-WINDIM": "PUB_DIM",
    "A-ANNO-DOORDIM": "PUB_DIM",
    "A-ANNO-OFFSET": "PUB_DIM",
    "A-ANNO-ROOMDIM": "PUB_DIM",
    "A-LEVEL": "DIM_ELEV",
    "A_LEVEL": "DIM_ELEV",
    "标高": "DIM_ELEV",
    "A-BALCONY": "BALCONY",
    "阳台": "BALCONY",
    "露台": "BALCONY",
    "A-GROUND": "GROUND",
    "散水": "GROUND",
    "A-ROOF": "ROOF",
    "A_ROOF": "ROOF",
    "屋顶": "ROOF",
    "A-ROOM": "A_ROOM",
    "房间": "A_ROOM",
    "A-TEXT": "A_TEXT",
    "文字": "A_TEXT",
    "A-VOID": "A_VOID",
    "A-PROJ": "A_PROJ",
    "A-RESCUE": "A_RESCUE",
    "A-FIXT": "A_FIXT",
    "洁具": "A_FIXT",
    "A-FURN": "A_FURN",
    "REF-FURN": "A_FURN",
    "家具": "A_FURN",
    "A-SHELF": "A_SHELF",
    "书架": "A_SHELF",
    "S-GREEN": "S_GREEN",
    "T-BORDER": "T_BORDER",
    "图框": "T_BORDER",
    "T-TITLE": "T_TITLE",
    "标题栏": "T_TITLE",
    "A-INDEX": "A_INDEX",
}


def map_layer_name(name: str) -> str:
    if name in ("0", "Defpoints"):
        return name
    upper = name.strip().upper()
    if name.strip() in LAYER_RENAME_MAP:
        return LAYER_RENAME_MAP[name.strip()]
    if upper in LAYER_RENAME_MAP:
        return LAYER_RENAME_MAP[upper]
    if upper in T3_LAYER_SPECS:
        return upper
    # 兜底：将连字符/空格转换为下划线并全大写
    norm = re.sub(r"[-\s]+", "_", upper)
    norm = re.sub(r"_+", "_", norm).strip("_")
    return norm or name


def normalize_dxf_layers(doc):
    # 1. 确保所有目标标准图层已建立且样式正确
    for lname, (col, lt, lw) in T3_LAYER_SPECS.items():
        lt_use = lt if lt in doc.linetypes else "Continuous"
        if lname not in doc.layers:
            doc.layers.add(lname, color=col, linetype=lt_use)
        lay = doc.layers.get(lname)
        lay.color = col
        lay.dxf.linetype = lt_use
        lay.dxf.lineweight = lw

    # 2. 重映射模型空间与块定义中的所有实体图层
    renamed = {}
    for container in [doc.modelspace(), *[b for b in doc.blocks if not b.name.startswith("*Model") and not b.name.startswith("*Paper")]]:
        for e in container:
            old_lay = e.dxf.layer
            new_lay = map_layer_name(old_lay)
            if new_lay != old_lay:
                if new_lay not in doc.layers:
                    doc.layers.add(new_lay)
                e.dxf.layer = new_lay
                renamed[old_lay] = new_lay

    # 3. 清理已无实体的旧图层
    used_layers = {e.dxf.layer for e in doc.modelspace()}
    for b in doc.blocks:
        for e in b:
            used_layers.add(e.dxf.layer)
    for lname in [l.dxf.name for l in doc.layers]:
        if lname not in ("0", "Defpoints") and lname not in T3_LAYER_SPECS and lname not in used_layers:
            try:
                doc.layers.remove(lname)
            except Exception:
                pass
    return renamed


def main():
    ap = argparse.ArgumentParser(description="Normalize DXF layers to Tianzheng T3 uppercase_underscore standard.")
    ap.add_argument("--in", dest="in_dxf", required=True, help="Input DXF path")
    ap.add_argument("--out", dest="out_dxf", required=True, help="Output DXF path")
    args = ap.parse_args()

    doc = ezdxf.readfile(args.in_dxf)
    renamed = normalize_dxf_layers(doc)
    doc.saveas(args.out_dxf)
    print(f"Normalized layers ({len(renamed)} mappings):", renamed)
    print(f"Saved: {args.out_dxf}")


if __name__ == "__main__":
    main()
