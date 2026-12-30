---
name: tianzheng-arch-cad
description: >-
  Draft, complete, revise, normalize layers, and audit Chinese architectural CAD floor plans (B1/1F/standard floors/roof)
  in Tianzheng Architecture (天正建筑 T3) style using native AutoCAD entities, uppercase-underscore layers, colors, blocks,
  dimensions, and headless AutoCAD/ODA verification. Use whenever the user mentions 建筑, CAD, 天正,
  建筑平面图, 屋顶平面图, DWG/DXF 建筑绘图, 补门窗, 散水台阶, 图层重命名, or Tianzheng T3 drafting.
---

# Tianzheng Architecture (天正建筑 T3) CAD Drafting & Completion

## 强制启动报到规则 (Mandatory Startup Announcement)

**一旦加载或采用本 Skill，模型必须在回复或行动的第一行先向用户报到一声：**

> **天正临摹全部启动启动启动！！**

不得省略、不得延后，必须在输出任何其他内容之前先喊出这句话，然后再开始执行绘图或检查步骤。

---

## 随包天正参考图库（全相对路径，支持 Syncthing 跨电脑盘符同步）

**严禁硬编码盘符或绝对路径**（如 `C:\...`、`D:\...`、`E:\...`）。所有参考图纸、视觉样张、母版与脚本均位于本 Skill 目录内，一律使用相对路径读取：

- **完整天正 T3 构件参考图（含真实画法样板）**：
  - DXF（`ezdxf` 直接读取）：[t3_ref.dxf](resources/t3_samples/t3_ref.dxf)
  - DWG（AutoCAD / 天正参考）：[t3_ref.dwg](resources/t3_samples/t3_ref.dwg)
- **7 张分项视觉参考截图**（动笔前或复查样式时对照）：
  - 图1 楼梯：[01_stair.png](resources/t3_samples/images/01_stair.png)
  - 图2 电梯：[02_elevator.png](resources/t3_samples/images/02_elevator.png)
  - 图3 轴网与标注：[03_axis_dim.png](resources/t3_samples/images/03_axis_dim.png)
  - 图4 阳台/屋顶/散水/台阶：[04_balcony_roof_apron_step.png](resources/t3_samples/images/04_balcony_roof_apron_step.png)
  - 图5 标高/索引/剖切/指北针/图名：[05_symbols.png](resources/t3_samples/images/05_symbols.png)
  - 图6 门窗与洞口分段标注：[06_doors_windows.png](resources/t3_samples/images/06_doors_windows.png)
  - 图7 1F 平面墙柱梯参考：[07_1f_plan.png](resources/t3_samples/images/07_1f_plan.png)
- **纯净空模型空间母版**：[t3_template.dxf](resources/t3_template.dxf)
- **31 个实测拓展原生块库（洁具/电梯/门窗/剖立面窗/柱）**：[t3_extra_blocks.dxf](resources/t3_extra_blocks.dxf)｜图鉴：[08_extra_blocks_sheet.png](resources/t3_samples/images/08_extra_blocks_sheet.png)｜索引：[t3-extra-blocks.md](references/t3-extra-blocks.md)
- **构件参数与块校准手册**：[t3-component-spec.md](references/t3-component-spec.md)
- **T20 V7.0 官方规范总表**：[t20-official-standards.md](references/t20-official-standards.md)（纸面比例换算、文字样式、门窗编号前缀、118 图层体系、图幅表）
- **T20 V7.0 全功能绘图逻辑百科**：[t20-drawing-logic-encyclopedia.md](references/t20-drawing-logic-encyclopedia.md)（13 大模块、100+ 项命令的几何规则、默认参数、遮挡裁剪与联动逻辑）
- **1:1 实测精确符号与楼梯生成器**：[t3_symbols.py](scripts/t3_symbols.py)（标高、引出、索引、详图、剖切、指北针、图名、`2%` 单侧坡度箭头、三态 `30°` Z牙楼梯）

---

## 天正样式强制门禁（严禁画出非天正“线稿风”）

凡涉及建筑 CAD 绘图或改图，**严禁**用普通矩形/单线/圆弧自行拼凑墙体、门窗或使用 `A-WALL`/`A-DOOR` 等通用图层敷衍出图：
1. **必须基于母版与参考图**：以 [t3_template.dxf](resources/t3_template.dxf) 起手，并对照 [t3_ref.dxf](resources/t3_samples/t3_ref.dxf) 中对应构件 Cluster 的真实几何与相对坐标（见 [t3-component-spec.md](references/t3-component-spec.md) 第 5 节坐标索引）。
2. **防“位置没对齐”硬性规则**：
   - 从 [t3_ref.dxf](resources/t3_samples/t3_ref.dxf) 或多张底图读取几何时，**必须先减去该图幅/样板自身的基准原点**（如 `1轴=0, A轴=0`），归一化到局部坐标后再平移到目标图幅 `(ox, oy)`，严禁直接复用原始模型空间绝对坐标。
   - 插入门窗/电梯/柱/轴圈块时，必须套用 [t3-component-spec.md](references/t3-component-spec.md) 第 2 节实测校准公式（特别是 `$DorLib2D$00000101` 的 `0.06*w` 铰链回拉，**以及 `$DORLIB2D$00000127` 电梯门直接居中墙厚中心线、严禁加 `-thk/2` 偏移**；注意 `$DorLib2D$00000132` 为三扇交错推拉门、`$DorLib2D$00000131` 为双扇带箭头推拉门）。
3. **防“引出线消失”与符号画错硬性规则**：
   - **轴网引出线**：`DOTE` 红线只画到轴网外 `1000 mm`，从 `1000 mm` 到 `_AXISO` 轴圈外缘 `5000 mm` 之间的绿色引出线**必须显式绘制 `AXIS` 图层 `LINE`**（分跨标注距最外轴 `3500`、总长 `4300`、`_AXISO` 圆心 `5400 mm`），不能指望 `DIMENSION` 自动生成。
   - **标注界线与斜杠**：调用 `ezdxf` `add_linear_dim(..., dimstyle="_TCH_ARCH&&100", override={"dimclrd": 3, "dimclre": 3, "dimclrt": 7})` 时，必须明确传入贴近构件边缘的 `p1`/`p2` 界线起点并调用 `.render()`；严禁传 `256`（否则尺寸线和界线变白或丢失）。
   - **标高/引出/索引/详图/剖切/指北针/图名/坡度箭头/三态楼梯**：**必须直接调用 [t3_symbols.py](scripts/t3_symbols.py)** 生成显式 `LINE` / 变宽 `LWPOLYLINE` / `HATCH`，严禁凭文字印象手写近似符号或生成空壳 `LEADER`（注意：剖切在 `DIM_SYMB` `cw=50`，索引/详图在 `DIM_IDEN`，散水 `600 mm`，楼梯踏步 `270`/梯井 `100`/扶手 `60`/`30°` 双折断线+Z牙/`0→80` 尖箭头）。
4. **图层必须全为英文大写 + 下划线 `_`**：
   - 所有业务图层必须符合 [t3-component-spec.md](references/t3-component-spec.md) 第 1 节规范，清洗外部图纸必须运行 [normalize_layers.py](scripts/normalize_layers.py)。

---

## Data-Source Priority & Baseline Protection

1. **Authority order**:
   - User-drawn or modified T3 drawings (`*_t3.dwg`) are authoritative for layout, walls, columns, stairs, and already-placed openings.
   - Latest wireframe floor plans provide missing floor layouts, door/window openings, fixtures, furniture, and room labels.
   - 3D massing previews serve only as exterior envelope, terrace, canopy, and roof-setback cross-checks (never interior partitions).
2. **Tianzheng proxy guard**: If a source `.dwg` shows unrecognized `ACAD_PROXY_ENTITY` objects, stop and ask the user to export/save as **天正 T3 (`_t3.dwg`)** before proceeding.
3. **Never overwrite authoritative files**: Copy the original CAD file to `.cad-checkpoints/<name>.baseline_YYYYMMDD.dwg`, verify SHA-256, and write deliverables to a new filename.

## Standard 5-Step Drafting Workflow

Report concise progress to the user after each major step.

### Step 1: Baseline Snapshot & Isolated DWG ↔ DXF Conversion
- Save a baseline copy in `.cad-checkpoints/` and record its SHA-256 hash.
- 动态探测本机安装的 `ODAFileConverter.exe` 与 `accoreconsole.exe`（严禁写死盘符；用 `Get-Command` 或遍历盘符常见安装目录查找），将目标 `.dwg` 复制到临时隔离目录再转换：
  ```powershell
  $oda = (Get-Command ODAFileConverter.exe -ErrorAction SilentlyContinue).Source
  if (-not $oda) { $oda = Get-ChildItem "C:\","D:\","E:\" -Filter "ODAFileConverter.exe" -Recurse -Depth 3 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName }
  & $oda $inDir $outDir "ACAD2018" "DXF" "0" "1"
  ```
  （若为 GUI 版 `ODAFileConverter.exe`，请用 `Start-Process -FilePath $oda -ArgumentList ... -Wait` 等待转换结束。）

### Step 2: Load T3 Template & Enforce Layer/Block Standards
- Load [t3_template.dxf](resources/t3_template.dxf) as the base document (`$INSUNITS = 4`, modelspace empty, all standard uppercase `_` Tianzheng layers, text styles, `_TCH_ARCH&&100` dimstyle, and 12 core native blocks preserved).
- Inspect [t3_ref.dxf](resources/t3_samples/t3_ref.dxf) whenever exact component geometry or relative offsets are needed.
- Strip legacy reference layers (such as `123` or stray `0`/`A-WALL` helper boxes) when migrating user-drawn sheets.

### Step 3: Build & Complete Floor Plans
- **User-drawn sheets**: Migrate user `WALL`, `COLUMN`/`PUB_HATCH`, `STAIR`, `EVTR`, `WINDOW`, and room texts; pair parallel double wall lines within `100..260 mm` (`WALL`), cut out openings `[c - w/2, c + w/2]` with perpendicular end-cap closure lines, insert matching Tianzheng blocks + `WINDOW_TEXT`, and complete `PUB_HATCH`, elevators, `GROUND` apron (**`600 mm`** + 45° joints), `STAIR` exterior steps (`300 mm` 级宽) + `1:12` ramps, `PUB_DIM`, `DIM_ELEV`, `DIM_IDEN`, `DIM_LEAD`, `DIM_SYMB`, and view title（调用 [t3_symbols.py](scripts/t3_symbols.py)）。
- **From-scratch / wireframe-derived sheets**: Convert hollow shaft polygons (`dx > 300` and `dy > 300`) into `200 mm` four-wall rings; use coordinate-compressed orthogonal grid booleans (`walls - columns - openings - elevator_doors`) to generate clean double-line `WALL` segments; draw stairs by floor role (`first`/`mid`/`top`), elevators, balconies/roof gardens (`BALCONY` + `S_GREEN`), `A_VOID`, `A_RESCUE`, `ROOF` + `2%` slopes, color-8 furniture (`A_FIXT`/`A_FURN`/`A_SHELF`), and A1 `1:200` title blocks.

### Step 4: Layer Normalization, Programmatic Audit, DWG Export & AutoCAD `_AUDIT`
- Run [normalize_layers.py](scripts/normalize_layers.py) and [verify_and_render.py](scripts/verify_and_render.py):
  ```powershell
  python -X utf8 scripts/normalize_layers.py --in "<draft.dxf>" --out "<out.dxf>"
  python -X utf8 scripts/verify_and_render.py --dxf "<out.dxf>" --audit-only
  ```
  Confirm `0` wall lines crossing through opening interiors and `0` stray/hyphenated layers.
- Convert to `ACAD2018` `.dwg` via the detected `ODAFileConverter.exe` in an isolated folder and run headless AutoCAD `_AUDIT Y` via detected `accoreconsole.exe` (exit code `0`).

### Step 5: Render Black-Background T3 Previews & Visually Inspect Every Sheet
- Render full sheets and zoomed critical crops (cores, stairs, main entrances, balconies, roof slopes):
  ```powershell
  python -X utf8 scripts/verify_and_render.py --dxf "<out.dxf>" --out-dir "<png_dir>"
  ```
- Read every generated PNG with `read_file` to verify **引出线完整可见（轴网绿引出线、标注界线、标高/剖切引线）**、**位置精确对齐（门窗居中、铰链贴墙皮、电梯门贴井道壁、无偏位）**、door swing directions, clean wall cuts, and text clearance. Fix any defect, regenerate, and re-inspect before delivery.

## Critical Rules
- Always run Python with `python -X utf8` in Windows PowerShell 5.1, chain commands with `;` + `$LASTEXITCODE`, and never hardcode drive letters.
- Native `accoreconsole.exe` `_AUDIT` and Python black-background renders verify geometry and structure, not interactive `.ctb` plot-style lineweights in GUI AutoCAD/Tianzheng—always report that final desktop `.ctb` print check as pending user confirmation.
