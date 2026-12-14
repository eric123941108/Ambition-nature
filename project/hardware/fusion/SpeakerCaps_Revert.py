# Ambient Nature — 喇叭固定蓋改回圓形蓋（含組裝間隙）
# 用法：在 Fusion 打開「amb nature」，工具 → 增益集 → 腳本和增益集 → 建立新腳本，
#       把這份內容貼進去執行。
# 會做的事：
#   1. 刪掉四個角落固定塊
#   2. 喇叭立柱加長回到喇叭背面外 4.5 mm
#   3. 建立四個圓形固定蓋（墊圈 Ø12 + 套筒 Ø8），中心孔 Ø5.3，跟 Ø5 立柱留 0.15 mm 間隙
#   4. 重新輸出 02_背蓋.stl 和 04_喇叭固定蓋_1–4.stl 到桌面的 AmbientNature_列印件，
#      並刪掉舊的角落固定塊 STL

import adsk.core, adsk.fusion, os, glob

PTS = [(x, y) for x in (-45.4, 45.4) for y in (-18.05, 18.05)]   # 喇叭四角孔位 (mm)
PIN_TOP = -37.7          # 立柱頂端 z (mm)
CAP_BOTTOM = -42.2       # 喇叭背面 z，固定蓋從這裡往外
CAP_HOLE_D = 5.3         # 立柱 Ø5.0 + 0.15 mm × 2 間隙


def VI(v):
    return adsk.core.ValueInput.createByReal(v)


def run(_context: str):
    app = adsk.core.Application.get()
    ui = app.userInterface
    d = adsk.fusion.Design.cast(app.activeProduct)
    root = d.rootComponent
    feats = root.features
    log = []

    # 1. 刪掉角落固定塊
    for f in [f for f in feats.extrudeFeatures if f.name.startswith('角落固定塊')]:
        f.deleteMe()
    for s in [s for s in root.sketches if s.name.startswith('角落固定塊')]:
        s.deleteMe()
    log.append('已刪除角落固定塊')

    # 2. 立柱加長
    pin = [f for f in feats.extrudeFeatures if f.name.startswith('喇叭立柱')][0]
    adsk.fusion.DistanceExtentDefinition.cast(pin.extentOne).distance.expression = '%.1f mm' % (PIN_TOP + 63.5)
    log.append('立柱頂端改到 z = %.1f mm' % PIN_TOP)

    # 3. 固定蓋
    POS = adsk.fusion.ExtentDirections.PositiveExtentDirection
    NEG = adsk.fusion.ExtentDirections.NegativeExtentDirection

    def plane(z, name):
        pi = root.constructionPlanes.createInput()
        pi.setByOffset(root.xYConstructionPlane, VI(z / 10))
        p = root.constructionPlanes.add(pi)
        p.name = name
        p.isLightBulbOn = False
        return p

    def circles(pl, r, name):
        sk = root.sketches.add(pl)
        sk.name = name
        for x, y in PTS:
            sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(x / 10, y / 10, 0), r / 10)
        oc = adsk.core.ObjectCollection.create()
        for p in sk.profiles:
            oc.add(p)
        sk.isVisible = False
        return oc

    def ext(prof, dist, op, direction, name, bodies=None):
        ei = feats.extrudeFeatures.createInput(prof, op)
        ei.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI(dist / 10)), direction)
        if bodies:
            ei.participantBodies = bodies
        f = feats.extrudeFeatures.add(ei)
        f.name = name
        return f

    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
    f = ext(circles(plane(CAP_BOTTOM, '固定蓋墊圈面'), 6.0, '固定蓋墊圈'), 2.0, NEW, POS, '固定蓋墊圈')
    caps = [f.bodies.item(i) for i in range(f.bodies.count)]
    ext(circles(plane(CAP_BOTTOM + 2.0, '固定蓋套筒面'), 4.0, '固定蓋套筒'), 3.0, JOIN, POS, '固定蓋套筒', caps)
    ext(circles(plane(CAP_BOTTOM + 5.0, '固定蓋孔面'), CAP_HOLE_D / 2, '固定蓋孔'), 5.0, CUT, NEG, '固定蓋孔', caps)
    for i, b in enumerate(caps):
        b.name = '喇叭固定蓋 %d' % (i + 1)
    log.append('建立 %d 個固定蓋，孔徑 %.1f mm' % (len(caps), CAP_HOLE_D))

    d.computeAll()
    for i in range(d.timeline.count):
        it = d.timeline.item(i)
        if it.healthState != 0 and 'Group' not in it.name:
            log.append('警告：%s' % it.name)

    # 4. 輸出 STL
    out = os.path.expanduser('~/Desktop/AmbientNature_列印件')
    os.makedirs(out, exist_ok=True)
    for old in glob.glob(os.path.join(out, '04_喇叭角落固定塊_*.stl')):
        os.remove(old)
    em = d.exportManager
    targets = [('背蓋', '02_背蓋')] + [('喇叭固定蓋 %d' % i, '04_喇叭固定蓋_%d' % i) for i in range(1, 5)]
    for bn, fn in targets:
        b = root.bRepBodies.itemByName(bn)
        opt = em.createSTLExportOptions(b, os.path.join(out, fn + '.stl'))
        opt.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        em.execute(opt)
    log.append('已輸出 STL 到 %s' % out)

    msg = '\n'.join(log)
    print(msg)
    ui.messageBox(msg, '喇叭固定蓋更新完成')
