import subprocess, os, sys, time, re, json, glob

def sh(cmd):
    print("+ " + cmd, flush=True)
    r = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    out = (r.stdout or "") + (r.stderr or "")
    print(out[-4000:], flush=True)
    return r.returncode, out

print("=== DIAG: scene inventory + baseline stills ===", flush=True)
rc, out = sh("nvidia-smi --query-gpu=driver_version --format=csv,noheader")
drv = out.strip().split(".")[0]
sh("apt-get update -qq")
sh(f"apt-get install -y libnvidia-gl-{drv} mesa-utils libgl1 libegl1 libxi6 libxrender1 libxkbcommon0 libsm6 libxext6")
sh("eglinfo -B -p surfaceless | grep -i -E 'vendor|renderer' | head -4")

os.chdir("/kaggle/working")
VER="5.3.1"; D="Blender5.3"; F=f"blender-{VER}-linux-x64.tar.xz"
if not os.path.exists(f"blender-{VER}-linux-x64/blender"):
    for BASE in [f"https://download.blender.org/release/{D}", "https://ftp.nluug.nl/pub/graphics/blender/release/"+D]:
        rc,_ = sh(f"wget -q '{BASE}/{F}' -O {F} && wget -q '{BASE}/blender-{VER}.sha256' -O sums.sha256 && grep '{F}' sums.sha256 | sha256sum -c -")
        if rc==0: break
    sh(f"tar -xf {F} -C /kaggle/working")

sh("find /kaggle/input -maxdepth 4 | head -40")
INP = glob.glob("/kaggle/input/**/scene.blend", recursive=True)
print("DATASET BLEND:", INP, flush=True)
src = INP[0]
sh(f"cp '{src}' /kaggle/working/scene.blend; ls -la /kaggle/working/scene.blend")

DIAG = r'''
import bpy, json
from mathutils import Vector
sc = bpy.context.scene
print("FRAMES", sc.frame_start, sc.frame_end, "FPS", sc.render.fps)
print("CAMERA", sc.camera.name if sc.camera else None)
inv = {}
for o in bpy.data.objects:
    key = o.name.split("_")[0] if "_" in o.name else o.name[:6]
    inv.setdefault(o.type, []).append(o.name)
for t, names in sorted(inv.items()):
    print("TYPE", t, len(names))
print("--- LIGHTS ---")
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        print("LIGHT", o.name, o.data.type, round(o.data.energy,2), tuple(round(c,1) for c in o.location), "hide_render", o.hide_render)
print("--- LANTERN OBJECTS ---")
for o in bpy.data.objects:
    if "Lant" in o.name or "lant" in o.name:
        print("LANT", o.name, o.type, tuple(round(c,2) for c in o.dimensions) if hasattr(o,'dimensions') else '', "parent", o.parent.name if o.parent else None)
print("--- SNOWMAN ---")
for o in bpy.data.objects:
    if "nowman" in o.name or "Snowman" in o.name:
        print("SNOW", o.name, o.type, tuple(round(c,1) for c in o.location), "hide_render", o.hide_render)
print("--- END BODY MATERIALS ---")
b = bpy.data.objects.get("Character_Body")
if b:
    for i, m in enumerate(b.data.materials):
        print("MAT", i, m.name if m else None)
    print("END body loc", tuple(round(c,2) for c in b.location), "dims", tuple(round(c,2) for c in b.dimensions))
print("--- FLEX PROPS ---")
for o in bpy.data.objects:
    if any(k in o.name for k in ("Fringe","Chain","Pendant","fringe","chain","pendant")):
        print("PROP", o.name, o.type, tuple(round(c,2) for c in o.location), "hide", o.hide_render)
print("--- V8 HOUSES ---")
for o in bpy.data.objects:
    if o.name.startswith("V8_House"):
        print("HOUSE", o.name, tuple(round(c,1) for c in o.location))
print("--- PANE MATERIALS ---")
for m in bpy.data.materials:
    if "Pane" in m.name and m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type=='BSDF_PRINCIPLED':
                print("PANE", m.name, "emission", tuple(round(c,2) for c in nd.inputs["Emission Color"].default_value), "str", round(nd.inputs["Emission Strength"].default_value,2), "base", tuple(round(c,2) for c in nd.inputs["Base Color"].default_value))
print("--- WORLD ---")
w = sc.world
if w and w.use_nodes:
    bg = w.node_tree.nodes.get("Background")
    if bg: print("WORLD BG", tuple(round(c,3) for c in bg.inputs["Color"].default_value), bg.inputs["Strength"].default_value)
print("EXPOSURE", sc.view_settings.exposure, sc.view_settings.view_transform)
print("EEVEE samples", sc.eevee.taa_render_samples)

print("--- LANT HOLD HIERARCHY ---")
for i in range(6):
    h = bpy.data.objects.get(f"V7_LantHold_{i}")
    if h:
        print("HOLD", i, h.type, "parent", h.parent.name if h.parent else None, "pbone", h.parent_bone, "scale", tuple(round(s,2) for s in h.scale))
        for ch in h.children_recursive:
            print("  CHILD", ch.name, ch.type, tuple(round(c,2) for c in ch.dimensions), "mats", [m.name if m else None for m in (ch.data.materials if hasattr(ch.data,'materials') else [])])
print("--- END RIG BONES ---")
r = bpy.data.objects.get("Character_Rig")
if r:
    print("BONES", [b.name for b in r.pose.bones])
    print("RIG scale", tuple(round(s,3) for s in r.scale), "loc", tuple(round(c,2) for c in r.location))
print("--- END HEAD DETAIL ---")
b = bpy.data.objects.get("Character_Body")
if b:
    from collections import Counter
    cnt = Counter(p.material_index for p in b.data.polygons)
    print("POLYS PER SLOT", dict(cnt))
    for i, m in enumerate(b.data.materials):
        if m and m.use_nodes:
            imgs = [nd.image.name + "|" + (nd.image.filepath or "PACKED") for nd in m.node_tree.nodes if nd.type=='TEX_IMAGE']
            print("SLOTIMG", i, m.name, imgs)
print("--- FESTOON/GARLAND ---")
for o in bpy.data.objects:
    if any(k in o.name for k in ("Garland","Festoon","Fairy","Bulb","String")):
        print("FEST", o.name, o.type, "hide_render", o.hide_render)
print("--- CLOCK ---")
for o in bpy.data.objects:
    if any(k in o.name for k in ("Clock","Hand","Minute","Hour","Dial")):
        print("CLOCK", o.name, o.type, tuple(round(c,1) for c in o.location), "has_anim", bool(o.animation_data and o.animation_data.action))
print("--- CAM ACTION ---")
cam = bpy.data.objects.get("V8_S01Cam")
if cam and cam.animation_data and cam.animation_data.action:
    print("CAMFCURVES", [(fc.data_path, len(fc.keyframe_points)) for fc in cam.animation_data.action.fcurves][:8])
print("--- SNOW GROUND/STREET ---")
for o in bpy.data.objects:
    if any(k in o.name for k in ("Cobble","Street","Road","Ground","Terrace","Snow")) and o.type=='MESH':
        print("GND", o.name, tuple(round(c,1) for c in o.location), tuple(round(c,1) for c in o.dimensions))

'''
open("/kaggle/working/diag_inner.py","w").write(DIAG)
BL = "/kaggle/working/blender-5.3.1-linux-x64/blender"
ENV = "env -u DISPLAY EGL_PLATFORM=surfaceless __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json "
sh(f"{ENV} {BL} -b /kaggle/working/scene.blend -noaudio --python /kaggle/working/diag_inner.py 2>&1 | grep -v -E '^(Fra:|Blender quit|Read blend)' | tail -120")

REND = r'''
import bpy, sys
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = 540; sc.render.resolution_y = 960; sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = 32
argv = sys.argv[sys.argv.index("--")+1:]
for f in [int(x) for x in argv]:
    sc.frame_set(f)
    sc.render.filepath = f"/kaggle/working/diag_out/base_f{f:03d}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", f, flush=True)
'''
open("/kaggle/working/rend_inner.py","w").write(REND)
sh("mkdir -p /kaggle/working/diag_out")
t0=time.time()
sh(f"{ENV} {BL} -b /kaggle/working/scene.blend -noaudio --python /kaggle/working/rend_inner.py -- 35 60 100 2>&1 | tail -6")
print("DIAG RENDER WALL", round(time.time()-t0,1), flush=True)
print("DIAG_DONE", flush=True)
