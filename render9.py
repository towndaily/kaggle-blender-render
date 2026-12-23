import os, subprocess as sp, glob, json, sys
def sh(c):
    print("+", c[:110], flush=True)
    r = sp.run(c, shell=True, capture_output=True, text=True)
    for l in (r.stdout + r.stderr).splitlines()[-8:]:
        print(l, flush=True)
    return r
out = sp.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout
print("GPUS:", out, flush=True)
drv = "580"
for tok in sp.run(["nvidia-smi"], capture_output=True, text=True).stdout.split():
    if tok.count(".") >= 1 and tok[0].isdigit() and len(tok) >= 6:
        drv = tok.split(".")[0]; break
sh(f"apt-get update -qq >/dev/null 2>&1; apt-get install -y -qq libnvidia-gl-{drv} mesa-utils >/dev/null 2>&1; eglinfo -B -p surfaceless 2>/dev/null | grep -i renderer | head -2")
sh("wget -q https://download.blender.org/release/Blender5.3/blender-5.3.1-linux-x64.tar.xz -O /kaggle/working/b.tar.xz && tar -xf /kaggle/working/b.tar.xz -C /kaggle/working")
cands = glob.glob("/kaggle/input/**/scene.blend", recursive=True)
print("input candidates:", cands, flush=True)
sh(f"cp '{cands[0]}' /kaggle/working/scene.blend")
INNER = r"""import bpy, math, os
from mathutils import Vector
sc = bpy.context.scene
OUT = "/kaggle/working/stills"
os.makedirs(OUT, exist_ok=True)
def log(*a): print("R9:", *a, flush=True)

sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.resolution_percentage = 100
try:
    sc.render.image_settings.file_format = 'PNG'
except Exception as ex:
    log("file_format set skipped (FFmpeg-locked enum):", ex)
sc.eevee.taa_render_samples = 32
try:
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
except Exception as ex:
    log("view settings", ex)
log("camera:", sc.camera.name if sc.camera else None)

FRAMES = [30, 58, 100, 107, 130]
for f in FRAMES:
    sc.frame_set(f)
    bpy.ops.render.render()
    img = bpy.data.images['Render Result']
    try:
        img.file_format = 'PNG'
    except Exception:
        pass
    img.save_render(f"{OUT}/f{f:03d}.png", scene=sc)
    log("rendered", f)

# ---------------- verify9 numeric checks ----------------
dg = bpy.context.evaluated_depsgraph_get()
def ev(o):
    return o.evaluated_get(dg)

# blackout audit at f120: warm-source lights must be ~0
sc.frame_set(120); bpy.context.view_layer.update()
warm = 0.0; lit_names = []
for o in bpy.data.objects:
    if o.type == 'LIGHT' and any(k in o.name for k in ("Lant", "Win", "Glow", "Dial")):
        e = ev(o).data.energy
        warm += e
        if e > 0.5:
            lit_names.append((o.name, round(e, 1)))
log("VERIFY blackout f120 warm energy sum:", round(warm, 2), "still-lit:", lit_names)

# monster head screen position at f130
sc.frame_set(130); bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
head = bpy.data.objects.get("V9_MO_HeadG")
if head:
    hw = ev(head).matrix_world.translation
    sv = world_to_camera_view(sc, sc.camera, hw)
    log("VERIFY monster head screen xy f130:", round(sv.x, 3), round(sv.y, 3), "depth", round(sv.z, 2))
cam = sc.camera
right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
log("VERIFY camera right-vector z (roll) f130:", round(right.z, 3))

# main character face vs camera at f100
sc.frame_set(100); bpy.context.view_layer.update()
body = bpy.data.objects.get("Character_Body")
def face_normal_world(b):
    evb = b.evaluated_get(dg)
    me = evb.to_mesh()
    slot = None
    for i, m in enumerate(b.data.materials):
        if m and "Face" in m.name:
            slot = i
    if slot is None:
        evb.to_mesh_clear(); return None
    mw = evb.matrix_world
    n = Vector((0, 0, 0)); cnt = 0
    for p in me.polygons:
        if p.material_index == slot:
            n += mw.to_3x3() @ p.normal; cnt += 1
    evb.to_mesh_clear()
    return n.normalized() if cnt and n.length > 1e-6 else None
if body:
    fn = face_normal_world(body)
    bw = ev(body).matrix_world.translation
    to_cam = (cam.matrix_world.translation - bw).normalized()
    log("VERIFY flex face dot cam f100:", round(fn.dot(to_cam), 3) if fn else None)

# lantern-to-hand distance at f100 (END lantern idx 4)
rig = bpy.data.objects.get("Character_Rig")
lant = bpy.data.objects.get("V9_Lantern_4")
if rig and lant:
    pb = rig.pose.bones["Arm.L"]
    hand_m = ev(rig).matrix_world @ pb.matrix
    hand_pos = hand_m @ Vector((0, pb.length, 0))
    lp = ev(lant).matrix_world.translation
    log("VERIFY lantern4-hand distance f100:", round((lp - hand_pos).length, 3))

# lantern lit at f58 (R1 lantern idx 0 light energy)
sc.frame_set(58); bpy.context.view_layer.update()
l0 = bpy.data.objects.get("V9_Lantern_0")
if l0:
    for ch in l0.children_recursive:
        if ch.type == 'LIGHT':
            log("VERIFY lantern0 light energy f58:", round(ev(ch).data.energy, 1))
log("RENDER9 DONE")
"""
open("/kaggle/working/inner.py", "w").write(INNER)
print("inner staged:", len(INNER), flush=True)
ENV = "env -u DISPLAY EGL_PLATFORM=surfaceless __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json"
cmd = f"{ENV} /kaggle/working/blender-5.3.1-linux-x64/blender -b /kaggle/working/scene.blend -noaudio --python /kaggle/working/inner.py"
print("+", cmd[:130], flush=True)
p = sp.Popen(cmd, shell=True, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, bufsize=1)
for line in p.stdout:
    print(line, end="", flush=True)
p.wait()
print("BLENDER RC:", p.returncode, flush=True)
sh("ls -la /kaggle/working/*.blend; rm -rf /kaggle/working/blender-5.3.1-linux-x64 /kaggle/working/b.tar.xz")
print("RENDER9_DONE", flush=True)
