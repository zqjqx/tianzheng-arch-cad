# 天正建筑 T3 构件规范与编程参数速查手册

本手册所有几何尺寸与图层均 1:1 实测校准自随包天正 T3 参考图库 [t3_ref.dxf](../resources/t3_samples/t3_ref.dxf)（与用户提供的 `给ai看的天正怎么画.dwg` 完全一致，0 代理实体），确保 Python (`ezdxf`) 生成的纯 CAD 平面图在图层、颜色、块样式、标高/剖切/索引/引出/指北针/图名/坡度箭头、三态楼梯与几何对齐上与天正建筑 T3 严格一致。

> **直接调用精确生成器**：画标高、引出、索引、详图、剖切、指北针、图名、2%坡度箭头、三态楼梯时，**优先直接 `import scripts/t3_symbols.py`**，严禁凭文字描述手写近似几何！

---

## 1. 标准图层、ACI 颜色与线型表

| 构件类别 | 图层名 | ACI 颜色 | 线型 | 线宽 (0.01mm) | 说明 |
| --- | --- | :---: | --- | :---: | --- |
| 轴线 | `DOTE` | 1 (红) | `Continuous` | -3 (默认) | 红线贯穿柱网（超出最外轴线 `1000 mm`） |
| 轴号与轴网标注 | `AXIS` | 3 (绿) | `Continuous` | -3 | 绿延伸线 (`1000→5000 mm`) + `_AXISO` 块 + 两道绿色线性标注 |
| 墙体双线 | `WALL` | 9 (浅灰) | `Continuous` | -3 | 外墙/防火墙 `240`、核心筒/隔声墙 `200`、卫隔 `120` |
| 结构柱框 | `COLUMN` | 9 (浅灰) | `Continuous` | -3 | 常规 `600×600` 方框（或 `_FZHK` 缩放 `600×600`） |
| 柱实体填充 | `PUB_HATCH` | 8 (深灰) | `Continuous` | -3 | 每个柱子配 `SOLID` 8号灰填充 |
| 楼梯 / 室外台阶 | `STAIR` | 2 (黄) | `Continuous` | -3 | 踏步 `270 mm`、梯井 `100 mm`、扶手双线宽 `60 mm`、`30°` 双折断线+Z牙、室外台阶 `300 mm` |
| 电梯轿厢 / 对重 | `EVTR` | 2 (黄) | `Continuous` | -3 | 轿厢矩形 + X 对角线 + 背后对重长条框 |
| 门窗 / 幕墙 / 电梯门 | `WINDOW` | 4 (青) | `Continuous` | -3 | 统一青色块（详见第 2 节块校准表） |
| 门窗编号 | `WINDOW_TEXT` | 7 (白) | `Continuous` | -3 | 若未写入块属性 `ATTRIB(tag='A')`，则洞口旁补标 |
| 阳台 / 露台 / 护栏 | `BALCONY` | 6 (洋红) | `Continuous` | -3 | 双线洋红栏板（间距 `100 mm`，露台/屋顶花园/中庭护栏） |
| 室外散水 | `GROUND` | 2 (黄) | `Continuous` | -3 | **沿 1F 外墙外偏 `600 mm`**（实测值，非 `900 mm`！）+ 阳角 45° 斜缝，台阶处断开 |
| 屋顶 / 屋脊 / 天沟 | `ROOF` | 4 (青) | `Continuous` | -3 | 女儿墙挑檐、分水屋脊、天沟排水线 |
| 楼梯箭头 / 坡度 / 剖切 / 指北针 / 图名下划线 | `DIM_SYMB` | 3 (绿) | `Continuous` | -3 | **注意**：剖切粗 L 角标 (`cw=50`)、指北针 (`r=1200`)、图名粗下划线 (`cw=70`)、楼梯 `0→80` 尖箭头、`2%` 单侧半箭头 `HATCH` 均在本层！ |
| 标高符号 | `DIM_ELEV` | 3 (绿) | `Continuous` | -3 | 空心等腰直角倒三角 (`h=300, 顶宽=600`) + 水平引线 (`1824 mm`) |
| 索引符号 / 详图符号 | `DIM_IDEN` | 3 (绿) | `Continuous` | -3 | **注意**：本层用于索引符号 (`r=500`+引线+参考圆) 和详图粗圆 (`cw=50, d=1400`)，**不是剖切符号**！ |
| 引出标注 | `DIM_LEAD` | 3 (绿) | `Continuous` | -3 | 起点实心圆点 (`cw=40, d=40`) + 水平引线 |
| 门窗分段标注 | `PUB_DIM` | 3 (绿) | `Continuous` | -3 | 四周外墙外皮外移约 `1650 mm` 处门窗/墙垛分段链 |
| 公共标注白字 | `PUB_TEXT` | 7 (白) | `Continuous` | -3 | 标高数字、楼梯 `上`/`下`、索引/详图/剖切号、指北针 `北`、图名 |
| 房间名 / 说明文字 | `A_ROOM` / `A_TEXT` | 7 (白) | `Continuous` | 18 | 房间名用 `_TCH_LABEL`，面积与辅注用 `_TCH_DIM_T3` |
| 挑空 / 投影虚线 | `A_VOID` / `A_PROJ` | 8 (深灰) | `GB_DASHED` | 18 | 中庭对角虚线叉、空调/排烟井虚线叉、退台投影 |
| 消防救援窗 | `A_RESCUE` | 1 (红) | `Continuous` | 35 | 3F/4F 外墙内侧红三角标记 |
| 洁具 / 家具 / 书架 | `A_FIXT` / `A_FURN` / `A_SHELF` | 8 (深灰) | `Continuous` | 18 | 暗灰线退居背景，不抢墙柱门窗主体 |
| 屋顶绿植区 | `S_GREEN` | 3 (绿) | `Continuous` | 15 | 屋顶阅读花园种植床轮廓 |
| 图框 / 标题栏 / 指北 | `T_BORDER` / `T_TITLE` / `A_INDEX` | 7 / 7 / 5 | `Continuous` | 70 / 35 / 30 | A1 1:200 外框 `168200×118800`，内框 `161200×114800` |

> **图层命名铁律**：全部业务图层一律采用**英文大写 + 下划线 `_`**，禁止出现 `-` 连字符或中文图层名。清洗外部图纸运行 [normalize_layers.py](../scripts/normalize_layers.py)。

---

## 2. 原生天正块校准与插入公式 (`t3_template.dxf`)

模板内所有门窗块均为归一化单位尺寸（宽 `1.0`），通过 `xscale`、`yscale` 和 `rotation` 精确控制。注意：实测参考图中 `D-900` / `D-1000` / `D-2000` / `D-3000` / `C1815` / `123` 均写在块属性 `ATTRIB(tag='A', h=297.5)` 中（距墙中心线上方约 `246 mm`）。

| 块名 | 用途 | 原始本地几何特征（实测） | 插入缩放与偏移公式 (`w`=洞宽, `thk`=墙厚) |
| --- | --- | --- | --- |
| `_AXISO` | 轴号圆圈 | 圆 `r=0.5`, 属性 `tag='A'`, `h=0.56` | `xscale=800, yscale=800`, 圆心距最外轴线 `5400 mm`（外缘贴 `5000 mm` 绿引出线） |
| `_FZHK` | 方柱框 | `[-0.5,-0.5]..[0.5,0.5]` | `xscale=600, yscale=600`, 另配 `PUB_HATCH` 实体填充 |
| `$TCHSYS$DOOR2D` | 单扇平开门 (`D-900`) | 铰链在 `(0.475, 0)`, 门扇伸向 `+Y` 至 `0.975`, 弧 `91.5°..180°`（块内 `color=256`，随图层 `0` 可能显白，若需强制青色请显式确认图层色或改 `ByBlock`） | 样板实测：`sx=900, sy=-900, rot=0`（向下开，铰链在右）；<br>水平(`rot=0`): `sx=-w if hg>0 else w`, `sy=w if swing>0 else -w`<br>竖直(`rot=90`): `sx=-w if hg>0 else w`, `sy=-w if swing>0 else w` |
| `$DorLib2D$00000101` | 双扇 45° 平开门 (`D-1000`) | 双铰链在 `(±0.5, +0.06)`, 向 `+Y` 开 45°（`color=256`） | 样板实测：`sx=1000, sy=-1000, rot=0`；需沿开向反方向回拉 `pull = max(0, 0.06*w - thk/2)` |
| `$DorLib2D$00000114` | B1 保留单开门 | 铰链在 `(+0.5, 0)`, 向 `+Y` 开 45°（`color=0 ByBlock`） | `xscale=±w, yscale=±w` |
| `$DorLib2D$00000116` | 简洁双开门 (无偏移) | 双铰链严格在 `(±0.5, 0)`, 向 `+Y` 开 45°（`color=0 ByBlock`） | 无需 `0.06*w` 偏移，直接居中插在墙中心，适合防火门 |
| `$DorLib2D$00000132` | **三扇交错推拉门** (`D-2000`) | 3 扇交错滑扇（`[-0.5,-0.147]`, `[-0.167,0.167]`, `[0.147,0.5]`，`color=0 ByBlock`） | 样板实测：`sx=2000, sy=-240, rot=0`；`xscale=w, yscale=±thk` |
| `$DorLib2D$00000131` | **双扇带箭头推拉门** (`D-3000`) | 2 扇滑扇 + 双向开启箭头（`[-0.5,0.019]`, `[-0.024,0.5]`，`color=0 ByBlock`） | 样板实测：`sx=3000, sy=-240, rot=0`；`xscale=w, yscale=±thk` |
| `$TCHSYS$WIN2D` | 标准四线窗 (`C1815`) | 严格居中 `[-0.5,0.5] × [-0.5,0.5]` + 内线 `y=±0.167`（`color=256`） | 样板实测：`sx=1800, sy=-240, rot=0`；`xscale=w, yscale=thk` |
| `$WINLIB2D$00000006` | 幕墙 / 高窗 (`123`) | 双层玻璃线 `y=±0.15` **+ 两侧端框线 `x=±0.5, y∈[-0.5,0.5]`**（`color=0 ByBlock`） | 样板实测：`sx=1800, sy=240, rot=0`；`xscale=w, yscale=thk` |
| `$DORLIB2D$00000127` | 电梯双推拉门 | 背框线严格在本地 **`y=+0.5`**，两扇滑门位于 **`y∈[0.69, 0.795]`**（`color=0 ByBlock`） | **直接插在井道门洞墙中心线，严禁加 `-thk/2` 偏移！** 实测南向开门：`ins=(门洞中点X, 墙中心Y)`, `xscale=1100, yscale=200, rot=0`（背框自动贴齐井道内皮，门扇自动落在井道内侧）；`W`: `rot=90`; `N`: `rot=180`; `E`: `rot=270` |

> **注**：单开门与双开门若发现 `color=256` 导致白线而非青线，系天正原生块定义继承图层 `0` 所致（非几何错误）。

---

## 3. 实测精确符号与细部规范（全部封装于 [t3_symbols.py](../scripts/t3_symbols.py)）

### 3.1 标高符号 (`add_elevation_mark`, 图层 `DIM_ELEV`)
- **空心等腰直角倒三角**（3 条 `LINE`, `color=256`, 绝不填充）：尖点 `(x, y)`，高度 `300 mm`，顶宽 `600 mm`（两腰 `424.264 mm`）。
- **自适应水平引线（实测校准自「正确的标高.dwg」+「1581.001」）**：
  - 起点 `(x - 300, y + 300)`，总长 `L = 1.2 * W_txt + 480`（右端 `x + 1.2 * W_txt + 180`）
  - 实测：`0.450` → `L=1308, tx=+138`；`%%p0.000` / `-0.450` → `L=1620, tx=+190`；`1581.001` → `L=1824, tx=+224`
- **标高数字**：`PUB_TEXT` 白色、`h=297.5`、`width=0.706`、`_TCH_DIM`（`SIMPLEX` + `GBCBIG`），**`±` 必须写为 AutoCAD 控制码 `%%p`**，插入点 `(x + 0.2 * W_txt, y + 405.0)`（线顶上方 `105 mm`）。

### 3.2 引出标注 (`add_lead_note`, 图层 `DIM_LEAD`)
- 起点：**实心圆点**（闭合 `LWPOLYLINE`, `bulge=1.0`, `cw=40.0`, `d=40`）。
- 水平引线：`2657 mm` + 标注横段 `759 mm`。
- 文字：`PUB_TEXT` 上排 `y=+105`、下排 `y=-402.5`，`h=297.5`、`width=0.71`、`_TCH_DIM`。

### 3.3 索引符号与详图符号 (`add_index_symbol` / `add_detail_symbol`, 图层 `DIM_IDEN`)
- **索引符号**：左侧参考圆（闭合 `LWPOLYLINE`, `bulge=1.0`, `d=1574`, `cw=0`）+ 水平引线 `2608 mm` + 右侧索引小圆 `r=500` + 水平直径线 `1000` + 上下编号 `"1"`(`h=356.9`)/`"-"`(`h=348.0`, `_TCH_LABEL`)。
- **详图符号**：粗绿圆（闭合 `LWPOLYLINE`, `bulge=1.0`, **`cw=50.0`**, `d=1400`）+ 居中大号 `"1"`(`h=1029.4`, `_TCH_LABEL`) + 右下比例 `"1:20"`(`h=297.5`, `width=0.71`, `_TCH_DIM`)。

### 3.4 剖切符号 (`add_section_mark`, 图层 `DIM_SYMB`)
- **必须在 `DIM_SYMB` 图层**，一对粗 L 形 `LWPOLYLINE`（**`const_width=50.0`**），主笔 `1000 mm`、投射短笔 `600 mm`。
- 编号 `"1"`：`PUB_TEXT`, `h=425.0`, `width=0.71`, `_TCH_LABEL`，距短笔端头 `435 mm`。

### 3.5 指北针 (`add_north_arrow`, 图层 `DIM_SYMB`)
- 圆 `r=1200 mm`。
- 渐变三角指针：`LWPOLYLINE` 从 `(cx, cy-1200)` 到 `(cx, cy+1200)`，**`start_width=300.0, end_width=0.0`**。
- `"北"`：`PUB_TEXT`, `h=482.3`, `_TCH_DIM`，居中在 `cy+1450`。

### 3.6 图名标注 (`add_view_title`, 图层 `DIM_SYMB` + `PUB_TEXT`)
- 图名：`h=675.2`, `width=0.78`, `Standard`。
- 下划线：`DIM_SYMB` **`const_width=70.0`**，在文字基线下 `185 mm`。
- 比例（如 `"1:100"`）：`h=500.0`, `width=0.78`, `Standard`，接在下划线右侧。

### 3.7 楼梯三态图例 (`add_t3_stair`, 图层 `STAIR` + `DIM_SYMB`)
- **踏步宽 `270 mm`**（非 `280`！），**梯井净隙 `100 mm`**（非 `160~200`！），**扶手/边梁双线宽 `60 mm`**。
- **折断线**：**`30°`** 倾角（非 `45°`！）双平行斜线（垂直间距 `100 mm` / 竖向 `115.5 mm`），跑中带 **Z 形闪电折返尖牙**！
- **上下箭头 (`DIM_SYMB`)**：变宽 `LWPOLYLINE`（最后一段从尖端回折 `300 mm`，**`start_width=0, end_width=80.0`** 形成细长实心尖箭头）。文字 `"上"`/`"下"`：`PUB_TEXT`, `h=337.6`, `_TCH_DIM`。
- **首层 (`first`)**：仅画左跑起步至 `30°` 单折断线（带 Z 牙），直箭头配 `"上"`。
- **中间层 (`mid`)**：双跑 + `30°` 双平行折断线（带 Z 牙），直箭头 `"上"` + U 形绕平台箭头 `"下"`（指向折断线）。
- **顶层 (`top`)**：完整双跑无折断线，仅 U 形绕平台箭头 `"下"`（指向起步端）。

### 3.8 室外散水、台阶、阳台与屋顶坡度（Cluster #5）
- **散水 (`GROUND`)**：**外偏外墙外皮 `600 mm`**（非 `900 mm`！），阳角加 `45°` 分格短线，室外台阶处完整断开。
- **室外台阶 (`STAIR`)**：级宽 **`300 mm`** 同心外扩 2~3 级（三面同时各扩 `300 mm`）。
- **阳台 (`BALCONY`)**：洋红双平行线，间距 **`100 mm`**。
- **`2%` 坡度箭头 (`add_slope_arrow`, 图层 `DIM_SYMB`)**：`1000 mm` 细线 + **单侧半边实心三角 `HATCH` (`SOLID`, 长 `300 mm ×` 宽 `40 mm`)**，`"2%"` (`h=297.5`, `width=0.71`, `_TCH_DIM`) 平行旋转置于箭头旁。

### 3.9 轴网与标注样式 (`_TCH_ARCH&&100`)
- `DOTE` 红线超出最外轴线 **`1000 mm`**。
- `AXIS` 绿引出线从 **`1000 mm`** 到 **`5000 mm`**（必须显式绘制 `LINE`）。
- **分跨标注**：距最外轴线 **`3500 mm`**（即距红线端头 `2500 mm`）。
- **总长标注**：距最外轴线 **`4300 mm`**（即距红线端头 `3300 mm`）。
- **`_AXISO` 轴圈**：圆心距最外轴线 **`5400 mm`**，`scale=800`（半径 `400 mm`，外缘刚好贴在 `5000 mm`）。
- 标注样式 `_TCH_ARCH&&100` 实测值：`dimtxt=297.5`, `dimasz=100`, `dimexo=300`, `dimexe=250`, `dimtad=1`, `dimgap=126.25`, `dimblk=_ARCHTICK`, `dimtxsty=_TCH_DIM_T3`, `dimdec=0`。
- 调用 `ezdxf` `add_linear_dim(..., override={"dimclrd": 3, "dimclre": 3, "dimclrt": 7})` 时**务必调用 `.render()`，严禁传 `256`**。

---

## 4. 本机 DWG 转换与 AutoCAD 审计命令模板（无硬编码盘符）

```powershell
# 1. 自动探测本机 ODAFileConverter.exe（禁止写死盘符）并隔离目录转换 DWG <-> DXF
$oda = (Get-Command ODAFileConverter.exe -ErrorAction SilentlyContinue).Source
if (-not $oda) { $oda = Get-ChildItem "C:\","D:\","E:\" -Filter "ODAFileConverter.exe" -Recurse -Depth 3 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName }
Start-Process -FilePath $oda -ArgumentList "`"$inDir`" `"$outDir`" ACAD2018 DWG 0 1" -Wait

# 2. 自动探测本机 accoreconsole.exe 并执行无头 AutoCAD _AUDIT（exit code 0 即正常）
$ac = (Get-Command accoreconsole.exe -ErrorAction SilentlyContinue).Source
if (-not $ac) { $ac = Get-ChildItem "C:\","D:\","E:\" -Filter "accoreconsole.exe" -Recurse -Depth 4 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName }
"_AUDIT`r`nY`r`n_QSAVE`r`n_QUIT`r`n" | Set-Content -Path $scr -Encoding ASCII
& $ac /i $dwgTmp /s $scr /l en-US
```

---

## 5. 随包参考图库 ([t3_ref.dxf](../resources/t3_samples/t3_ref.dxf)) 构件坐标索引

| 参考图编号 | 对应截图 | `t3_ref.dxf` 模型空间范围 (`X`, `Y`) | 包含核心参考构件 |
| --- | --- | --- | --- |
| 图1 | [01_stair.png](../resources/t3_samples/images/01_stair.png) | `(688000..760000, 1667000..1676000)` | 4 组楼梯（`270` 踏步、`100` 梯井、`60` 扶手、`30°` 双折断+Z牙、`0→80` 尖箭头） |
| 图2 | [02_elevator.png](../resources/t3_samples/images/02_elevator.png) | `(684000..691000, 1652000..1658000)` | 井道墙、`EVTR` 轿厢+X线+对重框、`$DORLIB2D$00000127` 电梯门（无 `-thk/2` 偏移） |
| 图3 | [03_axis_dim.png](../resources/t3_samples/images/03_axis_dim.png) | `(466000..551000, 1647000..1699000)` | `DOTE` 红轴网、`AXIS` 绿延伸线、`_AXISO` 轴圈、两道 `_TCH_ARCH&&100` 标注 (`3500/4300/5400`) |
| 图4 | [04_balcony_roof_apron_step.png](../resources/t3_samples/images/04_balcony_roof_apron_step.png) | `(579000..594000, 1640000..1652000)` | `BALCONY` 洋红双线(`100`)、`ROOF` 青屋顶、`GROUND` **`600` 散水**、`STAIR` `300` 台阶、`2%` 单侧箭头 |
| 图5 | [05_symbols.png](../resources/t3_samples/images/05_symbols.png) | `(648000..725000, 1575000..1590000)` | `DIM_ELEV` 标高、`DIM_LEAD` 引出、`DIM_IDEN` 索引/详图、`DIM_SYMB` 剖切/指北针/图名 |
| 图6 | [06_doors_windows.png](../resources/t3_samples/images/06_doors_windows.png) | `(520000..634000, 1610000..1616000)` | 4 樘门 (`D-900`/`D-1000`/`D-2000`三扇/`D-3000`双扇箭头) + 2 樘窗 (`C1815`/`123`) + `PUB_DIM` |
| 图7 | [07_1f_plan.png](../resources/t3_samples/images/07_1f_plan.png) | `(601000..771000, 1296000..1416000)` | 1F 完整墙体、柱填充、6 部楼梯、电梯平面参考（轴网原点 `649871.1, 1334676.0`） |
| 补充 B1 | — | `(362000..532000, 1295000..1415000)` | 用户改良版 B1 平面参考（轴网原点 `406155.7, 1333522.7`） |
