# -*- coding: utf-8 -*-
"""뷰 설정과 이미지 저장 도우미 (FreeCAD GUI 안에서 실행)"""
import math
import numpy as np
import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin

DOC_NAME = 'CN7_FrontSuspension'
WHEEL_OBJS = ['Wheel', 'Tire', 'WheelNuts', 'CenterCap']


def view():
    return Gui.getDocument(DOC_NAME).ActiveView


def show_wheels(flag, sides=('RH', 'LH')):
    doc = App.getDocument(DOC_NAME)
    for n in WHEEL_OBJS:
        for s in sides:
            doc.getObject('%s_%s' % (n, s)).ViewObject.Visibility = flag


def set_camera(direction, target, height, up=(0, 0, 1), persp=False):
    """direction: 카메라가 바라보는 방향. target: 화면 중심점. height: 화면 세로에 담을 길이[mm]"""
    v = view()
    v.setCameraType('Perspective' if persp else 'Orthographic')
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    u = np.asarray(up, float)
    u = u - (u @ d) * d
    u /= np.linalg.norm(u)
    r = np.cross(d, u)
    rot = App.Rotation(App.Matrix(r[0], u[0], -d[0], 0, r[1], u[1], -d[1], 0, r[2], u[2], -d[2], 0, 0, 0, 0, 1))
    cam = v.getCameraNode()
    cam.orientation.setValue(coin.SbRotation(*rot.Q))    # 카메라 노드에 직접 설정(뷰 전환 애니메이션 회피)
    t = np.asarray(target, float)
    if persp:
        dist = height / (2 * math.tan(cam.heightAngle.getValue() / 2))
    else:
        dist = 6000.0
        cam.height.setValue(float(height))
    pos = t - d * dist
    cam.position.setValue(float(pos[0]), float(pos[1]), float(pos[2]))
    cam.focalDistance.setValue(float(dist))
    cam.nearDistance.setValue(float(max(1.0, dist - 4000.0)))
    cam.farDistance.setValue(float(dist + 4000.0))


def save(path, size=(1600, 1000)):
    Gui.updateGui()
    view().saveImage(path, size[0], size[1], 'White')
    return path
