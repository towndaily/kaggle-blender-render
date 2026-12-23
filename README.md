# kaggle-blender-render

Scripts for rendering Blender Eevee scenes on Kaggle's free GPU notebooks
(2× T4). Kaggle gives you a real GPU with EGL support, which is enough to run
Blender headless with Eevee — a practical free render lane for stills and
short clips when your local machine is busy or underpowered.

The scripts download a pinned Blender build inside the notebook, install the
matching NVIDIA GL libraries for the detected driver, stage a `.blend` file
from a Kaggle dataset, and render with a surfaceless EGL context (no display
needed).

## What's included

- **`gen_kernel.py`** — assembles a Kaggle kernel: it embeds
  `render9_inner.py` into the `render9.py` wrapper and writes
  `kernel-metadata.json` (GPU on, internet on, dataset source). Edit the
  `YOUR_KAGGLE_USERNAME` placeholders and the dataset slug before use.
- **`render9.py`** — the notebook-side runner. Detects the GPU/driver,
  installs `libnvidia-gl-<driver>`, downloads and unpacks Blender, copies
  your scene in, runs the inner script inside Blender, and streams the log.
- **`render9_inner.py`** — runs *inside* Blender: sets Eevee render settings
  (1080×1920, 32 TAA samples in the example), renders selected frames to
  PNG, and runs numeric scene-verification checks (light energies at a
  given frame, object visibility, camera-space positions, distances between
  objects). The check section is an example keyed to object names from the
  author's scene — adapt the names and expectations to your own scene.
- **`diag.py`** — diagnostics kernel: inventories a scene (objects by type,
  lights, materials, world settings), prints a structured report, and
  renders a few low-res baseline stills. Handy for inspecting an unfamiliar
  `.blend` before committing to a full render.

## Requirements

- A Kaggle account (free tier is enough) with the Kaggle CLI configured —
  credentials live in `~/.kaggle/kaggle.json`; never commit that file.
- Your scene uploaded as a Kaggle dataset.
- Internet enabled on the kernel (the scripts download Blender at run time).

## Usage

1. Put your `.blend` in a Kaggle dataset and note its slug.
2. In `gen_kernel.py`, replace `YOUR_KAGGLE_USERNAME` and the dataset slug
   with yours, and rename the scene file reference if yours isn't
   `scene.blend`.
3. Generate and push the kernel:

   ```bash
   python3 gen_kernel.py
   kaggle kernels push -p .
   ```

4. When the run finishes, download the output stills from the kernel's
   output tab or with `kaggle kernels output`.

## Notes

- Eevee needs the surfaceless EGL setup used here
  (`EGL_PLATFORM=surfaceless` plus the NVIDIA EGL vendor JSON); a plain
  headless launch falls back to slow software rendering or fails.
- Free GPU time is quota-limited per week — render stills first, verify,
  then spend quota on full sequences.

## License

MIT — see [LICENSE](LICENSE).
