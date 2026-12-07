"""Trace a TCN loop by its colour code on the 600 dpi page render."""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
from skimage.morphology import skeletonize, disk, dilation
Image.MAX_IMAGE_PIXELS = None
RGB = tuple(int(sys.argv[1][i:i+2], 16) for i in (0, 2, 4)); name = sys.argv[2]; TOL = 60
im = np.asarray(Image.open('hi-1.png').convert('RGB')).astype(int)
mask = (np.abs(im - np.array(RGB)).sum(2) <= TOL)
print('pixels of #%02X%02X%02X:' % RGB, int(mask.sum()))
mask = dilation(mask, disk(7))                                  # bridge gaps where other loops overpaint it
lab, n = ndimage.label(mask); sizes = ndimage.sum(mask, lab, range(1, n + 1))
keep = 1 + int(np.argmax(sizes)); ring = lab == keep
print('connected pieces:', n, '| kept largest:', int(sizes.max()), 'px; next largest:', int(sorted(sizes)[-2]) if n > 1 else 0)
ring = ndimage.binary_fill_holes(ring) ^ ndimage.binary_erosion(ndimage.binary_fill_holes(ring), iterations=0) if False else ring
sk = skeletonize(ring)
ys, xs = np.nonzero(sk); pix = set(zip(ys.tolist(), xs.tolist()))
nb = lambda p: [(p[0]+a, p[1]+b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (p[0]+a, p[1]+b) in pix]
# prune spurs: repeatedly drop end pixels
for _ in range(60):
    ends = [p for p in pix if len(nb(p)) <= 1]
    if not ends: break
    pix -= set(ends)
# walk the ring
start = min(pix); path = [start]; prev = None; cur = start; seen = {start}
while True:
    nx = [q for q in nb(cur) if q not in seen]
    if not nx: break
    nx.sort(key=lambda q: abs(q[0]-cur[0]) + abs(q[1]-cur[1]))
    prev, cur = cur, nx[0]; path.append(cur); seen.add(cur)
print('skeleton px', len(pix), '| walked', len(path), '| closes:', max(abs(path[-1][0]-start[0]), abs(path[-1][1]-start[1])) <= 2)
json.dump([[int(x), int(y)] for y, x in path], open(f'{name}_colourtrace_px.json', 'w'))
