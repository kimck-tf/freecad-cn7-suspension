# -*- coding: utf-8 -*-
"""조향 입력(스티어링 휠 각) -> 각 강체 App::Part 의 Placement 갱신, 그리고 조작 패널"""
import FreeCAD as App
import cn7_kinematics as K

DOC_NAME = 'CN7_FrontSuspension'


def _placement(T):
    return App.Placement(App.Matrix(*[float(x) for x in T.flatten()]))


def apply_pose(doc, sw_deg):
    """스티어링 휠 각 sw_deg [deg, 좌회전 +] 자세를 문서에 적용하고 기구학 결과를 돌려준다"""
    p = K.pose(sw_deg)
    for name, T in p['T'].items():
        if name.startswith('Boot_'):
            continue                                   # 비강체: 아래에서 형상을 다시 만든다
        doc.getObject(name).Placement = _placement(T)
    import cn7_build
    for sd in ('RH', 'LH'):
        shape = cn7_build.make_boot(p['side'][sd]['boot_len'])
        doc.getObject('RackBoot_' + sd).Shape = shape if sd == 'RH' else cn7_build.mirror_y(shape)
    c = doc.getObject('Steering_Control')
    c.SteeringWheelAngle = float(sw_deg)
    c.RackTravel = float(p['rack_s'])
    c.SteerAngle_LH = float(p['side']['LH']['steer_deg'])
    c.SteerAngle_RH = float(p['side']['RH']['steer_deg'])
    return p


def show_panel():
    """FreeCAD 화면에 조향 슬라이더 패널을 띄운다"""
    import FreeCADGui as Gui
    from PySide import QtCore, QtGui, QtWidgets

    doc = App.getDocument(DOC_NAME)
    mw = Gui.getMainWindow()
    old = mw.findChild(QtWidgets.QDockWidget, 'CN7SteeringPanel')
    if old:
        old.setParent(None)
        old.deleteLater()

    lock = int(K.SW_LOCK_DEG)
    dock = QtWidgets.QDockWidget('CN7 조향 제어', mw)
    dock.setObjectName('CN7SteeringPanel')
    w = QtWidgets.QWidget()
    lay = QtWidgets.QVBoxLayout(w)
    label = QtWidgets.QLabel()
    label.setTextFormat(QtCore.Qt.PlainText)
    slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
    slider.setRange(-lock, lock)
    slider.setInvertedAppearance(True)            # 왼쪽으로 밀면 좌회전(+)
    row = QtWidgets.QHBoxLayout()
    buttons = {}
    for text in ('좌 끝', '중립', '우 끝', '재생'):
        buttons[text] = QtWidgets.QPushButton(text)
        row.addWidget(buttons[text])
    lay.addWidget(QtWidgets.QLabel('스티어링 휠 각 (좌회전 +)'))
    lay.addWidget(slider)
    lay.addLayout(row)
    lay.addWidget(label)
    lay.addStretch(1)
    dock.setWidget(w)
    mw.addDockWidget(QtCore.Qt.RightDockWidgetArea, dock)

    def update(val):
        p = apply_pose(doc, float(val))
        L, R = p['side']['LH'], p['side']['RH']
        label.setText('스티어링 휠 %+.0f°\n랙 변위 %+.1f mm (우측 +)\n좌륜 %+.2f°   우륜 %+.2f°\n캠버  좌 %+.2f°  우 %+.2f°'
                      % (val, p['rack_s'], L['steer_deg'], R['steer_deg'], L['camber_deg'], R['camber_deg']))

    slider.valueChanged.connect(update)
    buttons['좌 끝'].clicked.connect(lambda: slider.setValue(lock))
    buttons['중립'].clicked.connect(lambda: slider.setValue(0))
    buttons['우 끝'].clicked.connect(lambda: slider.setValue(-lock))

    timer = QtCore.QTimer(dock)
    state = {'dir': 1}

    def tick():
        val = slider.value() + state['dir'] * 12
        if abs(val) >= lock:
            val = state['dir'] * lock
            state['dir'] = -state['dir']
        slider.setValue(val)

    def toggle():
        if timer.isActive():
            timer.stop()
            buttons['재생'].setText('재생')
        else:
            timer.start(40)
            buttons['재생'].setText('정지')

    timer.timeout.connect(tick)
    buttons['재생'].clicked.connect(toggle)
    slider.setValue(int(round(doc.getObject('Steering_Control').SteeringWheelAngle)))
    update(slider.value())
    return dock
