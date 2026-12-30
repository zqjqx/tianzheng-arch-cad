# tianzheng-arch-cad

面向 **AutoCAD / 天正建筑 T3（兼容 T20 天正建筑 V7.0 规范）** 的 AI Agent Skill：包含纯净空母版、实测校准原生块库、确定性符号与三态楼梯生成器、图层标准化脚本、质检与黑底渲染脚本，以及从 T20 V7.0 官方文档和 103 张去重 2D 纯净 T3 施工图中蒸馏出的完整规范手册。

> 全目录使用**相对路径**，无硬编码盘符，支持跨电脑同步与直接挂载到 Antigravity / Claude Code / Codex / Cursor 等支持 `SKILL.md` 的 Agent 客户端。

---

## 目录结构

```text
tianzheng-arch-cad/
├── SKILL.md                                  # Skill 主入口与 5 步标准出图工作流
├── README.md                                 # 本说明文档
├── .gitignore
├── resources/
│   ├── t3_template.dxf                       # 空模型空间母版（图层/字体/_TCH_ARCH&&100/16 个基础块）
│   ├── t3_extra_blocks.dxf                   # 47 个实测原生天正块库（ezdxf.audit 0 错误）
│   └── t3_samples/
│       ├── t3_ref.dwg                        # 天正 T3 构件参考图（DWG）
│       ├── t3_ref.dxf                        # 天正 T3 构件参考图（DXF）
│       └── images/                           # 8 张视觉对照图鉴（含 31 个新增块对照表）
│           ├── 01_stair.png
│           ├── 02_elevator.png
│           ├── 03_axis_dim.png
│           ├── 04_balcony_roof_apron_step.png
│           ├── 05_symbols.png
│           ├── 06_doors_windows.png
│           ├── 07_1f_plan.png
│           └── 08_extra_blocks_sheet.png
├── scripts/
│   ├── t3_symbols.py                         # 1:1 实测符号与三态楼梯精确生成器
│   ├── normalize_layers.py                   # 杂乱/中文/连字符图层一键洗为英文大写 + 下划线
│   └── verify_and_render.py                  # 几何/穿墙/残留层质检 + 黑底配色渲染器
└── references/
    ├── t3-component-spec.md                  # 实测尺寸、门窗块偏移与坐标索引手册
    ├── t3-extra-blocks.md                    # 31 个拓展原生块的名称、外观与频次索引
    ├── t20-official-standards.md             # T20 V7.0 官方纸面比例、文字样式、编号前缀、118 图层表
    └── t20-drawing-logic-encyclopedia.md     # T20 V7.0 13 大模块、100+ 项命令绘图逻辑百科
```

---

## 核心能力与已校准精度

### 1. 精确符号与三态楼梯（`scripts/t3_symbols.py`）

- `add_elevation_mark`：标高符号（已用天正导出的 T3 标高样本逐点校死到 `0.0000 mm` 误差；`±` 自动转为 AutoCAD 控制码 `%%p`，引线长度按 `L = 1.2 * W_txt + 480` 自适应，文字偏移 `tx = 0.2 * W_txt, ty = 405.0`，`width = 0.706`）
- `add_lead_note`：引出标注（`DIM_LEAD`，起点实心圆点 `cw=40` + 水平引线 + 上下双排文字）
- `add_index_symbol`：索引符号（`DIM_IDEN`，参考圆 `d=1574` + 引线 + `r=500` 索引圆）
- `add_detail_symbol`：详图符号（`DIM_IDEN`，粗圆 `cw=50, d=1400` + 大号编号 + 比例）
- `add_section_mark`：剖切符号（`DIM_SYMB`，粗 L 形折线 `cw=50`，主笔 `1000` / 方向笔 `600`）
- `add_north_arrow`：指北针（`DIM_SYMB`，`r=1200` + `300→0` 渐变指针 + `北`）
- `add_view_title`：图名标注（`PUB_TEXT` + `DIM_SYMB` 粗下划线 `cw=70` + 比例）
- `add_slope_arrow`：坡度箭头（`DIM_SYMB`，`1000` 细线 + 单侧 `300×40` 实心三角 `HATCH`）
- `add_t3_stair`：标准双跑三态楼梯（`first` / `mid` / `top`；`270` 踏步、`100` 梯井、`60` 扶手双线、`30°` 双斜折断线 + Z 形尖牙、`0→80` 细长实心尖箭头）

### 2. 原生块库（`resources/t3_extra_blocks.dxf`）

包含 `47` 个纯净原生天正命名块（`ezdxf.audit()` 零报错）：

- 柱与符号：`_FZH`、`_FZHK`、`_YZH`、`_YZHK`、`_AXISO`、`_DIMX`、`_ARROW`
- 电梯：`DIANTIXIN`（完整轿厢 + X 线 + 对重 + 左右导轨）及 `$DORLIB2D$00000127`
- 门窗：单/双扇平开、详图门、三扇/双扇推拉门、防火卷帘、标准四线窗、高窗、幕墙、梯形凸窗、卫生隔断门 `$TCHSYS$APDOOR2D`
- 剖面/立面窗：`$TCHSYS$SWIN`、`$EWDLib$00000002`、`$EWDLib$00000508`、`$EWDLib$00000607`
- 全套卫生洁具：台上盆、洗脸盆、座便器、蹲便器、地漏、挂壁洗脸盆、浴缸、淋浴盘

![T20 天正 V7.0 实测原生块图鉴](resources/t3_samples/images/08_extra_blocks_sheet.png)

### 3. 图层清洗与黑底质检渲染

```powershell
# 图层标准化（统一映射为英文大写 + 下划线，修正 ACI 颜色/线型/线宽）
python -X utf8 scripts/normalize_layers.py --in draft.dxf --out out.dxf

# 几何/穿墙/残留层质检
python -X utf8 scripts/verify_and_render.py --dxf out.dxf --audit-only

# 黑底天正配色渲染（支持 LWPOLYLINE 变宽/bulge、SOLID、HATCH、MTEXT 及 %%p/%%d/%%c 解码）
python -X utf8 scripts/verify_and_render.py --dxf out.dxf --out-dir preview_png
```

---

## 环境依赖

- Python 3.10+（运行建议加 `-X utf8`）
- `ezdxf`、`matplotlib`
- 可选（用于 DWG ↔ DXF 转换与无头校验）：`ODAFileConverter.exe`、AutoCAD `accoreconsole.exe`

```bash
pip install ezdxf matplotlib
```

---

## 安装与使用

将本仓库克隆到你的 Agent Skills 目录即可（以 Antigravity 为例）：

```bash
git clone https://github.com/zqjqx/tianzheng-arch-cad.git ~/.gemini/config/skills/tianzheng-arch-cad
```

之后直接对 Agent 提出需求，例如：
- “按天正 T3 画 1F 平面图，补全门窗、洁具、三态楼梯、电梯、600 散水、标高、剖切、指北针、图名”
- “把这份 DXF 的图层洗成天正规范并出黑底预览图”

---

## 已知边界与待补样本

- 桌面 AutoCAD / 天正交互环境下的 `.ctb` 打印线宽与 SHX 字体字宽需在出图前人工复核一眼。
- 以下少数构件在官方单体施工图样本中较少出现，暂缺 0.000 mm 级 T3 实测样本：坐标标注 `DIM_COOR`、修订云线 `DIM_MODI`、做法分层圆点、总图风玫瑰及停车位线。后续补充 T3 样本后可按同一流程扩展进 `scripts/t3_symbols.py`。
