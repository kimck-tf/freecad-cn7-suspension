# -*- coding: utf-8 -*-
# 슬라이드용 FreeCAD 화면: 별도 FreeCAD 창(별도 user.cfg)에서 조립 모델을 열어 창 전체와 3D 뷰를 저장한다. 저장(문서)은 하지 않는다.
import os
import traceback
import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui
from pivy import coin

ROOT = r'C:\_PYTHON\0_CK_Project\20. FreeCad_MCP\cn7_front_suspension'
KO = os.path.join(ROOT, 'knuckle_opt')
OUT = os.path.join(KO, 'slides', 'cap')
LOG = os.path.join(OUT, 'fc_capture.log')
log = []

HIDE_OUT = ['Wheel_LH', 'WheelNuts_LH', 'CenterCap_LH', 'Tire_LH', 'BrakeDisc_LH', 'Caliper_LH', 'CaliperCarrier_LH', 'BrakePads_LH',
            'DustShield_LH', 'Hub_LH', 'HubBearing_LH', 'HubBearingBolts_LH']


def flog(s):
    log.append(str(s))
    open(LOG, 'w', encoding='utf-8').write('\n'.join(log))


def mw():
    return Gui.getMainWindow()


def grab_window(name):
    QtGui.QApplication.processEvents()
    mw().grab().save(os.path.join(OUT, name + '.png'))
    flog('window ' + name)


def save_view(name, w=2400, h=1500):
    Gui.ActiveDocument.ActiveView.saveImage(os.path.join(OUT, name + '.png'), w, h, 'Current')
    flog('view ' + name)


def set_vis(doc, names, vis):
    for n in names:
        o = doc.getObject(n)
        if o is not None and o.ViewObject is not None:
            o.ViewObject.Visibility = vis


def look(target, direction, height, up=(0, 0, 1)):
    v = Gui.ActiveDocument.ActiveView
    v.setCameraType('Orthographic')
    cam = v.getCameraNode()
    d = App.Vector(*direction)
    d.normalize()
    pos = target - d * 3000.0
    cam.position.setValue(pos.x, pos.y, pos.z)
    cam.pointAt(coin.SbVec3f(target.x, target.y, target.z), coin.SbVec3f(*up))
    cam.height.setValue(height)
    cam.nearDistance.setValue(10.0)
    cam.farDistance.setValue(8000.0)


def knuckle_center(doc):
    o = doc.getObject('KnuckleCasting_LH')
    return o.getGlobalPlacement().multVec(o.Shape.BoundBox.Center) if hasattr(o, 'getGlobalPlacement') else o.Shape.BoundBox.Center


def expand_select(doc, objname):
    Gui.Selection.clearSelection()
    o = doc.getObject(objname)
    try:
        par = o.getParentGeoFeatureGroup()
        Gui.Selection.addSelection(doc.Name, par.Name if par else objname, (objname + '.') if par else '')
    except Exception:
        Gui.Selection.addSelection(o)
    for tree in mw().findChildren(QtGui.QTreeWidget):
        for it in tree.selectedItems():
            p = it.parent()
            while p is not None:
                p.setExpanded(True)
                p = p.parent()
            tree.scrollToItem(it)


STEPS = []


def step(f):
    STEPS.append(f)
    return f


st = {}


@step
def s_setup():
    m = mw()
    m.showMaximized()
    flog('screen ' + str(QtGui.QApplication.primaryScreen().availableGeometry()))


@step
def s_open_original():
    st['doc0'] = App.openDocument(os.path.join(ROOT, 'CN7_FrontSuspension.FCStd'), hidden=False)
    Gui.SendMsgToActiveView('ViewFit')


@step
def s_overview():
    v = Gui.ActiveDocument.ActiveView
    v.viewIsometric()
    v.setCameraType('Perspective')
    Gui.SendMsgToActiveView('ViewFit')


@step
def s_overview_shot():
    expand_select(st['doc0'], 'KnuckleCasting_LH')


@step
def s_overview_shot2():
    grab_window('fc_window_assembly')
    Gui.Selection.clearSelection()
    save_view('fc_view_assembly_iso')


@step
def s_open_v3():
    st['doc3'] = App.openDocument(os.path.join(KO, 'CN7_FrontSuspension_KnuckleOpt_v3_cast8.FCStd'), hidden=False)


@step
def s_v3_view():
    d = st['doc3']
    set_vis(d, HIDE_OUT, False)
    st['c'] = knuckle_center(d)
    flog('knuckle center ' + str(st['c']))
    look(st['c'], (0.55, -1.0, -0.35), 520)        # 차 안쪽·앞·위에서 LH 너클을 본다


@step
def s_v3_shots():
    d = st['doc3']
    expand_select(d, 'KnuckleCasting_LH')
    grab_window('fc_window_cast8_inboard')
    Gui.Selection.clearSelection()
    save_view('fc_view_cast8_inboard')
    look(st['c'], (0.45, 1.0, -0.3), 520)          # 바깥쪽(휠 쪽)에서


@step
def s_v3_out():
    save_view('fc_view_cast8_outboard')
    d = st['doc3']
    set_vis(d, ['KnuckleCasting_LH'], False)
    set_vis(d, ['KnuckleCasting_LH_Original'], True)


@step
def s_orig_out():
    save_view('fc_view_original_outboard')
    look(st['c'], (0.55, -1.0, -0.35), 520)


@step
def s_orig_in():
    save_view('fc_view_original_inboard')


@step
def s_open_v2():
    st['doc2'] = App.openDocument(os.path.join(KO, 'CN7_FrontSuspension_KnuckleOpt_v2.FCStd'), hidden=False)


@step
def s_v2_view():
    d = st['doc2']
    set_vis(d, HIDE_OUT, False)
    look(knuckle_center(d), (0.55, -1.0, -0.35), 520)


@step
def s_v2_shots():
    d = st['doc2']
    expand_select(d, 'KnuckleCasting_LH')
    grab_window('fc_window_simp_inboard')
    Gui.Selection.clearSelection()
    save_view('fc_view_simp_inboard')
    look(knuckle_center(d), (0.45, 1.0, -0.3), 520)


@step
def s_v2_out():
    save_view('fc_view_simp_outboard')


@step
def s_close():
    for n in list(App.listDocuments().keys()):
        App.closeDocument(n)
    flog('DONE')
    QtCore.QTimer.singleShot(1500, QtGui.QApplication.quit)


def run(i=0):
    if i >= len(STEPS):
        return
    try:
        STEPS[i]()
    except Exception:
        flog('step %d %s failed:\n%s' % (i, STEPS[i].__name__, traceback.format_exc()))
    QtCore.QTimer.singleShot(2500, lambda: run(i + 1))


if not os.path.isdir(OUT):
    os.makedirs(OUT)
flog('start')
QtCore.QTimer.singleShot(4000, run)
