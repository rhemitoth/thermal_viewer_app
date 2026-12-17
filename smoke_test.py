"""Quick check run by the build: makes a fake thermal TIFF, processes it, opens/closes the window."""
import os, tempfile
import numpy as np
from PIL import Image
import thermal_viewer as tv

d = tempfile.mkdtemp(); out = os.path.join(d, "out"); inp = os.path.join(d, "in")
os.makedirs(inp)
Image.fromarray((np.random.rand(240, 320) * 3000 + 15000).astype("uint16")).save(
    os.path.join(inp, "a.tiff"), compression="tiff_lzw")
for fmt in ("png", "tiff", "jpeg"):
    ok, failed = tv.run_batch(inp, out, fmt, False, print, lambda i, n: None, lambda: False)
    assert (ok, failed) == (1, 0), (fmt, ok, failed)
app = tv.App(); app.update(); app.destroy()
print("SMOKE TEST OK")
