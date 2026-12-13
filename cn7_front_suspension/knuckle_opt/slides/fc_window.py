# -*- coding: utf-8 -*-
# 슬라이드용 FreeCAD 창 화면: 상태를 하나씩 만들고 <state>.ready 를 쓴 뒤, 바깥에서 화면을 캡처하고 <state>.go 를 만들면 다음으로 간다.
import os
import traceback
import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui

ROOT = r'C:\_PYTHON\0_CK_Project\20. FreeCad_MCP\cn7_front_suspension'
KO = os.path.join(ROOT, 'knuckle_opt')
OUT = os.path.join(KO, 'slides', 'cap')
LOG = os.path.join(OUT, 'fc_window.log')
log = []
HIDE_OUT = ['Wheel_LH', 'WheelNuts_LH', 'CenterCap_LH', 'Tire_LH', 'BrakeDisc_LH', 'Caliper_LH', 'CaliperCarrier_LH', 'BrakePads_LH',
            'DustShield_LH', 'Hub_LH', 'HubBearing_LH', 'HubBearingBolts_LH']


def flog(s):
    log.append(str(s))
    open(LOG, 'w', encoding='utf-8').write('\n'.join(log))


def select(doc, name):
    Gui.Selection.clearSelection()
    o = doc.getObject(name)
    par = o.getParentGeoFeatureGroup()
    Gui.Selection.addSelection(doc.Name, par.Name, name + '.')
    try:
        for tree in Gui.getMainWindow().findChildren(QtGui.QTreeWidget):
            for it in tree.selectedItems():
                p = it.parent()
                while p is not None:
                    p.setExpanded(True)
                    p = p.parent()
                tree.scrollToItem(it)
    except RuntimeError:
        pass


def s1():
    Gui.getMainWindow().showMaximized()
    d = App.openDocument(os.path.join(ROOT, 'CN7_FrontSuspension.FCStd'), hidden=False)
    v = Gui.ActiveDocument.ActiveView
    v.viewIsometric()
    Gui.SendMsgToActiveView('ViewFit')
    select(d, 'KnuckleCasting_LH')


def s2():
    d = App.openDocument(os.path.join(KO, 'CN7_FrontSuspension_KnuckleOpt_v3_cast8.FCStd'), hidden=False)
    for n in HIDE_OUT:
        o = d.getObject(n)
        if o is not None:
            o.ViewObject.Visibility = False
    v = Gui.ActiveDocument.ActiveView
    v.viewIsometric()
    select(d, 'KnuckleCasting_LH')
    Gui.SendMsgToActiveView('ViewSelection')
    v.zoomOut()


def s3():
    d = App.ActiveDocument
    v = Gui.ActiveDocument.ActiveView
    v.viewRear()
    select(d, 'KnuckleCasting_LH')
    Gui.SendMsgToActiveView('ViewSelection')
    v.zoomOut()


STATES = [('fcw1', s1), ('fcw2', s2), ('fcw3', s3)]


def go(i=0):
    if i >= len(STATES):
        for n in list(App.listDocuments().keys()):
            App.closeDocument(n)
        flog('DONE')
        QtCore.QTimer.singleShot(1000, QtGui.QApplication.quit)
        return
    name, f = STATES[i]
    try:
        f()
    except Exception:
        flog('%s failed\n%s' % (name, traceback.format_exc()))
    QtCore.QTimer.singleShot(3000, lambda: ready(i))


def ready(i):
    name = STATES[i][0]
    open(os.path.join(OUT, name + '.ready'), 'w').write('1')
    flog('ready ' + name)
    wait(i, 0)


def wait(i, n):
    name = STATES[i][0]
    if os.path.exists(os.path.join(OUT, name + '.go')) or n > 600:
        go(i + 1)
    else:
        QtCore.QTimer.singleShot(500, lambda: wait(i, n + 1))


flog('start')
QtCore.QTimer.singleShot(4000, go)
