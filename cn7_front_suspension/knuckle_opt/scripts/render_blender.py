# -*- coding: utf-8 -*-
"""STL 의 사실적 렌더(Blender Cycles, 각도 기준 부드러운 음영) — 형상마다·시점마다 PNG 한 장.
사용: blender -b -P render_blender.py -- <out_prefix> <view: out|in|both> <a.stl> [b.stl ...]
  → <out_prefix>_<stl 이름>_<view>.png (1200×1000). 좌표는 차량 설계 좌표(mm) 그대로 읽어 0.001 배(m)로 줄이고, 모든 형상에 같은 카메라를 쓴다
  (첫 형상의 중심·크기 기준 — 형상끼리 위치가 같아야 비교된다). 부드러운 음영은 30° 넘는 모서리만 날카롭게 남긴다.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
prefix, view, files = argv[0], argv[1], argv[2:]
VIEWS = {'out': Vector((-0.55, -1.0, 0.45)), 'in': Vector((0.55, 1.0, 0.35))}
views = list(VIEWS) if view == 'both' else [view]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1200, 1000
sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.80, 0.82, 0.85, 1.0)
bg.inputs[1].default_value = 0.25

mat = bpy.data.materials.new('cast_iron')
mat.use_nodes = True
bsdf = mat.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (0.30, 0.32, 0.35, 1.0)
bsdf.inputs['Metallic'].default_value = 0.35
bsdf.inputs['Roughness'].default_value = 0.45

objs = []
for f in files:
    bpy.ops.wm.stl_import(filepath=f)
    ob = bpy.context.selected_objects[0]
    ob.scale = (0.001, 0.001, 0.001)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    try:
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30.0))
    except Exception:
        ob.data.use_auto_smooth = True
        ob.data.auto_smooth_angle = math.radians(30.0)
    ob.hide_render = True
    objs.append(ob)

bpy.context.view_layer.update()
o0 = objs[0]
pts = [o0.matrix_world @ Vector(c) for c in o0.bound_box]
ctr = sum(pts, Vector()) / 8.0
size = max((max(p[i] for p in pts) - min(p[i] for p in pts)) for i in range(3))

cam_data = bpy.data.cameras.new('cam')
cam_data.lens = 85
cam = bpy.data.objects.new('cam', cam_data)
sc.collection.objects.link(cam)
sc.camera = cam


def light(name, kind, loc, energy, size_=1.0):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    if kind == 'AREA':
        ld.size = size_
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = (ctr - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(lo)
    return lo


for name in views:
    d = VIEWS[name].normalized()
    dist = size * 3.2
    cam.location = ctr + d * dist
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for lo in [o for o in sc.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(lo)
    up = Vector((0, 0, 1))
    side = d.cross(up).normalized()
    light('key', 'AREA', ctr + (d + side * 0.8 + up * 0.9).normalized() * dist, 250.0 * size * size, size * 1.2)
    light('fill', 'AREA', ctr + (d - side * 1.0 + up * 0.2).normalized() * dist, 70.0 * size * size, size * 1.5)
    light('rim', 'AREA', ctr + (-d + up * 0.8).normalized() * dist, 150.0 * size * size, size)
    for ob, f in zip(objs, files):
        for o2 in objs:
            o2.hide_render = o2 is not ob
        sc.render.filepath = '%s_%s_%s.png' % (prefix, os.path.splitext(os.path.basename(f))[0], name)
        bpy.ops.render.render(write_still=True)
        print('wrote', sc.render.filepath, flush=True)
