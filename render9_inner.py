# render9_inner.py — stills + numeric scene verification (runs inside Blender, scene open)
import bpy, math, os
from mathutils import Vector

sc = bpy.context.scene
OUT = "/kaggle/working/stills9"
os.makedirs(OUT, exist_ok=True)
print("V9: camera", sc.camera.name if sc.camera else None, "frames", sc.frame_start, sc.frame_end, flush=True)

# ---------------- verify9 numeric checks ----------------
def cam_view(cam, pt):
    from bpy_extras.object_utils import world_to_camera_view
    return world_to_camera_view(sc, cam, pt)

cam = sc.camera
res = {}
# blackout audit at f120
sc.frame_set(120); bpy.context.view_layer.update()
warm = 0.0
for o in bpy.data.objects:
    if o.type == 'LIGHT' and (o.name.startswith("V9_LantLight") or o.name.startswith("V9_DoorGlow")):
        warm += o.data.energy
res["warm_light_energy_f120 (want 0)"] = round(warm, 3)
pane = bpy.data.materials.get("V9_PaneWarm")
if pane:
    s = next(n for n in pane.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs["Emission Strength"]
    res["pane_emission_f120 (want 0)"] = round(s.default_value, 3)
# villagers gone at f120 / monster visible
rig = bpy.data.objects.get("Character_Rig")
res["END_rig_hide_render_f120 (want True)"] = rig.hide_render if rig else "MISSING"
mo = bpy.data.objects.get("V9_SnowMonster")
res["monster_hide_render_f120 (want False)"] = mo.hide_render if mo else "MISSING"
sn = bpy.data.objects.get("V9_SnowNormal")
res["normal_snowman_hide_render_f120 (want True)"] = sn.hide_render if sn else "MISSING"
# monster framing at f130
sc.frame_set(130); bpy.context.view_layer.update()
head = bpy.data.objects.get("V9_MO_HeadG")
if head and cam:
    v = cam_view(cam, head.matrix_world.translation)
    res["monster_head_cam_xy_f130 (want 0.2-0.8)"] = (round(v.x, 2), round(v.y, 2), round(v.z, 1))
    right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
    res["camera_roll_f130 (want ~0)"] = round(right.z, 4)
# Flex Kid faces camera at f100 + lantern at his hand
sc.frame_set(100); bpy.context.view_layer.update()
body = bpy.data.objects.get("Character_Body")
if body and cam:
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    slot = next((i for i, m in enumerate(body.data.materials) if m and "Face" in m.name), None)
    if slot is not None:
        n = Vector((0, 0, 0)); c = 0
        mw = ev.matrix_world
        for p in me.polygons:
            if p.material_index == slot:
                n += mw.to_3x3() @ p.normal; c += 1
        if c and n.length > 1e-6:
            n.normalize()
            to_cam = (cam.matrix_world.translation - mw.translation); to_cam.normalize()
            res["flex_face_dot_camera_f100 (want >0.5)"] = round(n.dot(to_cam), 3)
    ev.to_mesh_clear()
lant = bpy.data.objects.get("V9_Lantern_4")
rigs = bpy.data.objects.get("Character_Rig")
if lant and rigs:
    pb = rigs.pose.bones["Arm.L"]
    hand = rigs.matrix_world @ (pb.matrix @ Vector((0, pb.length, 0)))
    res["flex_lantern_hand_dist_f100 (want <0.4)"] = round((lant.matrix_world.translation - hand).length, 3)
# lantern lit at f58 (greeter R2) — light energy > 0 and core emission > 0
sc.frame_set(58); bpy.context.view_layer.update()
l2 = bpy.data.objects.get("V9_LantLight_2")
res["LantLight_2_energy_f58 (want >0)"] = round(l2.data.energy, 2) if l2 else "MISSING"
for k, v in res.items():
    print("VERIFY9:", k, "=", v, flush=True)

# ---------------- stills ----------------
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 32
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
for f in (30, 58, 100, 107, 130):
    sc.frame_set(f)
    sc.render.filepath = f"{OUT}/i9_f{f:03d}.png"
    bpy.ops.render.render(write_still=True)
    print("STILL", f, flush=True)
print("RENDER9_DONE", flush=True)
