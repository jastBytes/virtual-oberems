# Repairs two flaws of the sky photo in game/sky.webp (run once after pack.py): a cloud bank that ends in a straight vertical cut, and a glaring dot inside another cloud
import sys
import cv2, numpy as np
from PIL import Image
P = sys.argv[1] if len(sys.argv) > 1 else 'game/sky.webp'
A = np.asarray(Image.open(P).convert('RGB')).astype(np.float32)
# the bank gets its own left end, mirrored, in place of the cut
x0, x1, y0, y1, low = 435, 550, 444, 497, 5
new = A[y0 - low:y1 - low, 762 - np.arange(x0, x1)]
X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
k = np.clip((X - x0) / 40, 0, 1) * np.clip((x1 - X) / 15, 0, 1) * np.clip((Y - y0) / 8, 0, 1) * np.clip((y1 - Y) / 8, 0, 1)
A[y0:y1, x0:x1] += (new - A[y0:y1, x0:x1]) * k[..., None]
# the dot
B = A.clip(0, 255).astype(np.uint8); m = np.zeros(B.shape[:2], np.uint8); cv2.circle(m, (1319, 373), 15, 255, -1)
s = np.s_[340:406, 1286:1352]; q = B[s].copy(); q[:] = cv2.inpaint(q, m[s], 9, cv2.INPAINT_TELEA); w = cv2.GaussianBlur(m[s].astype(np.float32) / 255, (0, 0), 2)[..., None]
B[s] = (B[s] * (1 - w) + q * w).astype(np.uint8)
Image.fromarray(B).save(P, quality=88, method=5)
