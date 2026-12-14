# Ambient Nature 外殼 — Fusion 360 腳本
# 用法：Fusion → 工具 → 增益集 → 腳本和增益集 → 建立新腳本，把這份內容貼進去執行
# 會開一個新設計，建出：外殼、背蓋、擴散板（參考）、LED 面板（參考）、旋鈕（參考）
# 尺寸都在下面的常數，單位 mm，改完重跑即可
# 座標：X = 寬、Y = 高（上為 +Y）、Z = 深（正面在 Z=0，往 -Z 是背面）

import adsk.core, adsk.fusion, math

# ── 尺寸（mm）──────────────────────────────
OUT_W, OUT_H = 176.0, 96.0     # 外殼外寬、外高
DEPTH = 70.0                   # 總深度（含背蓋）
COVER_T = 2.5                  # 背蓋厚
WALL = 2.5                     # 殼壁厚
R_SIDE = 10.0                  # 四個側邊圓角
R_FRONT = 3.0                  # 正面外緣圓角
R_BACK = 1.5                   # 背蓋外緣圓角

PANEL_W, PANEL_H, PANEL_T = 160.0, 80.0, 14.0   # P2.5 64x32 面板（請用你的 SLDPRT 核對厚度）
LIP_T = 1.0                    # 正面擋邊厚度
WIN_W, WIN_H = 158.0, 78.0     # 正面開窗（每邊壓住面板 1 mm）
DIFF_T = 3.0                   # 擴散板（霧面壓克力）厚
POCKET_W, POCKET_H = 161.0, 81.0

# KY-040 旋鈕：M7 螺牙長 6.8 mm，開孔 7.2 mm，從殼內往上穿、上面鎖螺帽
KNOB_X, KNOB_Z = -50.0, -44.0  # 旋鈕位置（X 左右，Z 深度）
KNOB_HOLE_D = 7.2
KNOB_REF_D, KNOB_REF_H = 16.0, 14.0

# 左側控制器扣合凹槽
SLOT_H, SLOT_D, SLOT_DEPTH = 44.0, 24.0, 1.5
SLOT_Z = -36.0

# 背蓋開孔
DC_D, DC_POS = 8.0, (55.0, -24.0)        # DC 電源座
SW_D, SW_POS = 20.0, (55.0, 12.0)        # 圓形船型開關
GRILLE_C, GRILLE_R, GRILLE_HOLE, GRILLE_PITCH = (-35.0, 0.0), 17.0, 3.0, 5.0  # 喇叭出音孔

# 背蓋螺絲（M3 自攻）
BOSS_OD, BOSS_ID, BOSS_L = 7.0, 2.6, 10.0
BOSS_POS = [(sx * 81.5, sy * 41.5) for sx in (-1, 1) for sy in (-1, 1)]
SCREW_HOLE_D = 3.4
# ──────────────────────────────────────────


def cm(v):
    return v / 10.0


def VI(v):
    return adsk.core.ValueInput.createByReal(v)


def P(x, y, z=0.0):
    return adsk.core.Point3D.create(x, y, z)


def run(_context: str):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    comp = design.rootComponent
    feats = comp.features
    planes = comp.constructionPlanes
    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    POS = adsk.fusion.ExtentDirections.PositiveExtentDirection
    NEG = adsk.fusion.ExtentDirections.NegativeExtentDirection

    def offset_plane(base, off_mm, name):
        pi = planes.createInput()
        pi.setByOffset(base, VI(cm(off_mm)))
        pl = planes.add(pi)
        pl.name = name
        pl.isLightBulbOn = False
        return pl

    def sketch_on(plane, name):
        sk = comp.sketches.add(plane)
        sk.name = name
        return sk

    def rect(sk, cx, cy, w, h):
        sk.sketchCurves.sketchLines.addTwoPointRectangle(
            P(cm(cx - w / 2), cm(cy - h / 2)), P(cm(cx + w / 2), cm(cy + h / 2)))

    def circle(sk, cx, cy, d):
        sk.sketchCurves.sketchCircles.addByCenterRadius(P(cm(cx), cm(cy)), cm(d / 2))

    def extrude(profiles, dist_mm, op, direction, bodies=None, name=None):
        ei = feats.extrudeFeatures.createInput(profiles, op)
        ei.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI(cm(dist_mm))), direction)
        if bodies:
            ei.participantBodies = bodies
        f = feats.extrudeFeatures.add(ei)
        if name:
            f.name = name
        return f

    def all_profiles(sk):
        oc = adsk.core.ObjectCollection.create()
        for p in sk.profiles:
            oc.add(p)
        return oc

    def edges_along_z(body):
        oc = adsk.core.ObjectCollection.create()
        for e in body.edges:
            g = e.geometry
            if isinstance(g, adsk.core.Line3D):
                a, b = g.startPoint, g.endPoint
                if abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) < 1e-6:
                    oc.add(e)
        return oc

    def face_at_z(body, z_cm):
        for f in body.faces:
            if isinstance(f.geometry, adsk.core.Plane) and abs(f.geometry.normal.z) > 0.99 \
                    and abs(f.pointOnFace.z - z_cm) < 1e-4:
                return f
        raise RuntimeError('找不到 z=%.2f 的平面' % z_cm)

    def fillet(edges, r_mm, name):
        fi = feats.filletFeatures.createInput()
        fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, VI(cm(r_mm)), True)
        f = feats.filletFeatures.add(fi)
        f.name = name
        return f

    def face_edges(face):
        oc = adsk.core.ObjectCollection.create()
        for e in face.edges:
            oc.add(e)
        return oc

    shell_d = DEPTH - COVER_T
    z_back = -shell_d                       # 外殼背面 / 背蓋前面

    # 1. 外殼實體
    sk = sketch_on(comp.xYConstructionPlane, '外殼輪廓')
    rect(sk, 0, 0, OUT_W, OUT_H)
    shell_body = extrude(sk.profiles.item(0), shell_d, NEW, NEG, name='外殼').bodies.item(0)
    shell_body.name = '外殼'
    fillet(edges_along_z(shell_body), R_SIDE, '側邊圓角')
    fillet(face_edges(face_at_z(shell_body, 0.0)), R_FRONT, '正面圓角')

    # 2. 薄殼（開背面）
    rm = adsk.core.ObjectCollection.create()
    rm.add(face_at_z(shell_body, cm(z_back)))
    si = feats.shellFeatures.createInput(rm, False)
    si.insideThickness = VI(cm(WALL))
    feats.shellFeatures.add(si).name = '薄殼'

    # 3. 正面開窗 + 擴散板凹槽
    sk = sketch_on(comp.xYConstructionPlane, '正面開窗')
    rect(sk, 0, 0, WIN_W, WIN_H)
    extrude(sk.profiles.item(0), WALL + 0.5, CUT, NEG, [shell_body], '開窗')

    pl = offset_plane(comp.xYConstructionPlane, -LIP_T, '擴散板面')
    sk = sketch_on(pl, '擴散板凹槽')
    rect(sk, 0, 0, POCKET_W, POCKET_H)
    extrude(sk.profiles.item(0), WALL - LIP_T + 0.2, CUT, NEG, [shell_body], '擴散板凹槽')

    # 4. 頂面旋鈕孔 + 旋鈕參考
    top = offset_plane(comp.xZConstructionPlane, OUT_H / 2, '頂面')
    up = POS if top.geometry.normal.y > 0 else NEG
    down = NEG if up == POS else POS
    sk = sketch_on(top, '旋鈕孔')
    c = sk.modelToSketchSpace(P(cm(KNOB_X), cm(OUT_H / 2), cm(KNOB_Z)))
    sk.sketchCurves.sketchCircles.addByCenterRadius(c, cm(KNOB_HOLE_D / 2))
    extrude(sk.profiles.item(0), WALL + 1.0, CUT, down, [shell_body], '旋鈕孔')

    sk = sketch_on(top, '旋鈕參考')
    sk.sketchCurves.sketchCircles.addByCenterRadius(c, cm(KNOB_REF_D / 2))
    knob = extrude(sk.profiles.item(0), KNOB_REF_H, NEW, up, name='旋鈕參考').bodies.item(0)
    knob.name = '旋鈕（參考）'

    # 5. 左側控制器凹槽
    left = offset_plane(comp.yZConstructionPlane, -OUT_W / 2, '左側面')
    inward = POS if left.geometry.normal.x > 0 else NEG
    sk = sketch_on(left, '控制器凹槽')
    a = sk.modelToSketchSpace(P(cm(-OUT_W / 2), cm(-SLOT_H / 2), cm(SLOT_Z - SLOT_D / 2)))
    b = sk.modelToSketchSpace(P(cm(-OUT_W / 2), cm(SLOT_H / 2), cm(SLOT_Z + SLOT_D / 2)))
    sk.sketchCurves.sketchLines.addTwoPointRectangle(a, b)
    extrude(sk.profiles.item(0), SLOT_DEPTH, CUT, inward, [shell_body], '控制器凹槽')

    # 6. 背蓋
    bp = offset_plane(comp.xYConstructionPlane, z_back, '背蓋面')
    sk = sketch_on(bp, '背蓋輪廓')
    rect(sk, 0, 0, OUT_W, OUT_H)
    cover = extrude(sk.profiles.item(0), COVER_T, NEW, NEG, name='背蓋').bodies.item(0)
    cover.name = '背蓋'
    fillet(edges_along_z(cover), R_SIDE, '背蓋側邊圓角')
    fillet(face_edges(face_at_z(cover, cm(z_back - COVER_T))), R_BACK, '背蓋外緣圓角')

    # 7. 螺絲柱（長在外殼上）
    sk = sketch_on(bp, '螺絲柱')
    for x, y in BOSS_POS:
        circle(sk, x, y, BOSS_OD)
        circle(sk, x, y, BOSS_ID)
    rings = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        if p.profileLoops.count == 2:
            rings.add(p)
    extrude(rings, BOSS_L, JOIN, POS, [shell_body], '螺絲柱')

    # 8. 背蓋開孔：螺絲孔、DC、開關、喇叭孔
    sk = sketch_on(bp, '背蓋開孔')
    for x, y in BOSS_POS:
        circle(sk, x, y, SCREW_HOLE_D)
    circle(sk, DC_POS[0], DC_POS[1], DC_D)
    circle(sk, SW_POS[0], SW_POS[1], SW_D)
    gx, gy = GRILLE_C
    rows = int(GRILLE_R // (GRILLE_PITCH * 0.866)) + 1
    for j in range(-rows, rows + 1):
        yy = j * GRILLE_PITCH * 0.866
        off = GRILLE_PITCH / 2 if j % 2 else 0.0
        for i in range(-rows - 1, rows + 2):
            xx = i * GRILLE_PITCH + off
            if math.hypot(xx, yy) <= GRILLE_R:
                circle(sk, gx + xx, gy + yy, GRILLE_HOLE)
    extrude(all_profiles(sk), COVER_T + 0.5, CUT, NEG, [cover], '背蓋開孔')

    # 9. 參考件：擴散板、LED 面板
    sk = sketch_on(pl, '擴散板參考')
    rect(sk, 0, 0, POCKET_W - 0.4, POCKET_H - 0.4)
    diff = extrude(sk.profiles.item(0), DIFF_T, NEW, NEG, name='擴散板').bodies.item(0)
    diff.name = '擴散板（參考）'

    pp = offset_plane(comp.xYConstructionPlane, -(LIP_T + DIFF_T), '面板面')
    sk = sketch_on(pp, 'LED面板參考')
    rect(sk, 0, 0, PANEL_W, PANEL_H)
    panel = extrude(sk.profiles.item(0), PANEL_T, NEW, NEG, name='LED面板').bodies.item(0)
    panel.name = 'LED 面板（參考）'

    for skt in comp.sketches:
        skt.isVisible = False
    app.activeViewport.fit()
    print('完成：外殼 %.0f x %.0f x %.0f mm' % (OUT_W, OUT_H, DEPTH))
