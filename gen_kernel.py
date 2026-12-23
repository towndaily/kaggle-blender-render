import json, sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
inner = open(os.path.join(HERE, 'render9_inner.py')).read()
wrapper = r'''
import subprocess, os, time, glob, json

def sh(cmd, tail=3000):
    print("+ " + cmd, flush=True)
    r = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    out = (r.stdout or "") + (r.stderr or "")
    print(out[-tail:], flush=True)
    return r.returncode, out

print("=== Blender render kernel ===", flush=True)
rc, out = sh("nvidia-smi --query-gpu=driver_version --format=csv,noheader")
drv = out.strip().split(".")[0]
sh("apt-get update -qq")
sh(f"apt-get install -y libnvidia-gl-{drv} mesa-utils libgl1 libegl1 libxi6 libxrender1 libxkbcommon0 libsm6 libxext6")
rc, o = sh("eglinfo -B -p surfaceless | grep -i -E 'vendor|renderer' | head -4")
os.chdir("/kaggle/working")
VER="5.3.1"; D="Blender5.3"; F=f"blender-{VER}-linux-x64.tar.xz"
if not os.path.exists(f"blender-{VER}-linux-x64/blender"):
    for BASE in [f"https://download.blender.org/release/{D}", "https://ftp.nluug.nl/pub/graphics/blender/release/"+D]:
        rc,_ = sh(f"wget -q '{BASE}/{F}' -O {F} && wget -q '{BASE}/blender-{VER}.sha256' -O sums.sha256 && grep '{F}' sums.sha256 | sha256sum -c -")
        if rc==0: break
    sh(f"tar -xf {F} -C /kaggle/working")
BL = "/kaggle/working/blender-5.3.1-linux-x64/blender"
ENV = "env -u DISPLAY EGL_PLATFORM=surfaceless __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json "
cands = glob.glob("/kaggle/input/*/scene.blend")
print("scene candidates:", cands, flush=True)
sh(f"cp '{cands[0]}' /kaggle/working/scene.blend")
INNER = __INNER_JSON__
open("/kaggle/working/render9_inner.py", "w").write(INNER)
t0 = time.time()
rc, out = sh(f"{ENV} {BL} -b /kaggle/working/scene.blend -noaudio --python /kaggle/working/render9_inner.py 2>&1 | grep -E 'V9:|VERIFY9|STILL|RENDER9_DONE|GPU_RENDERER|Error|Traceback' | tail -40", tail=6000)
print("RENDER WALL", round(time.time()-t0, 1), flush=True)
sh("ls -la /kaggle/working/stills9/")
print("RENDER9_KERNEL_DONE", flush=True)
'''
wrapper = wrapper.replace('__INNER_JSON__', json.dumps(inner))
open(os.path.join(HERE, 'render9.py'), 'w').write(wrapper)
meta = {"id": "YOUR_KAGGLE_USERNAME/blender-render", "title": "blender-render", "code_file": "render9.py",
        "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True,
        "enable_tpu": False, "enable_internet": True,
        "dataset_sources": ["YOUR_KAGGLE_USERNAME/your-scene-dataset"], "competition_sources": [], "kernel_sources": []}
open(os.path.join(HERE, 'kernel-metadata.json'), 'w').write(json.dumps(meta, indent=2))
print("render9 kernel assembled")
