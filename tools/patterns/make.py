# generic, tileable fabric patterns (no brand artwork): pinstripe, seersucker, acid wash, re-dyed, basket weave
import numpy as np, io, base64, json
from PIL import Image, ImageFilter
N = 256; rng = np.random.default_rng(7)
hexrgb = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)
def tile_noise(scale, seed):
    # periodic noise from a filtered random spectrum, so it tiles with no seams; scale = rough blob count across
    r = np.random.default_rng(seed); f = np.fft.fftfreq(N) * N; fx, fy = np.meshgrid(f, f); d = np.sqrt(fx ** 2 + fy ** 2) + 1e-6
    spec = (r.normal(size=(N, N)) + 1j * r.normal(size=(N, N))) * np.exp(-(d / scale) ** 2) / d ** 0.5
    a = np.real(np.fft.ifft2(spec)); a = (a - a.min()) / (a.max() - a.min()); return a
def save(name, rgb):
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB'); im.save(name + '.png', optimize=True); return name
def pinstripe(base, line, every=32, width=2):
    a = np.tile(hexrgb(base), (N, N, 1)); x = np.arange(N)
    m = (x % every) < width; a[:, m] = hexrgb(line) * 0.85 + hexrgb(base) * 0.15
    return a
def seersucker(base):
    a = np.tile(hexrgb(base), (N, N, 1)); x = np.arange(N); band = (x // 16) % 2 == 0
    pucker = tile_noise(4, 3)[:, :, None] * 26 - 13
    a[:, band] = a[:, band] * 1.12 + 10
    a[:, band] += pucker[:, band]
    return a
def mottled(base, light, amt, scale, seed):
    n = tile_noise(scale, seed); n2 = tile_noise(scale * 2, seed + 1)
    t = np.clip((0.6 * n + 0.4 * n2 - 0.35) * amt, 0, 1)[:, :, None]
    return hexrgb(base) * (1 - t) + hexrgb(light) * t
def acid(base, light):
    # cloudy bleached patches with fine grain, like stone/acid washed cotton
    n = 0.65 * tile_noise(7, 11) + 0.25 * tile_noise(22, 12) + 0.10 * tile_noise(80, 13)
    t = np.clip((n - 0.38) / 0.3, 0, 1) ** 1.3
    return hexrgb(base) * (1 - t[:, :, None]) + hexrgb(light) * t[:, :, None]
def weave(base):
    a = np.tile(hexrgb(base), (N, N, 1)); y, x = np.mgrid[0:N, 0:N]; c = 16
    cell = ((x // c) + (y // c)) % 2 == 0
    shade = np.where(cell, np.sin((x % c) / c * np.pi), np.sin((y % c) / c * np.pi))
    return a * (0.75 + 0.5 * shade[:, :, None])
out = {}
out['pin-black'] = save('pin-black', pinstripe('#232325', '#d8d6cf'))
out['pin-white'] = save('pin-white', pinstripe('#ecebe4', '#2b2b2e'))
out['seersucker-green'] = save('seersucker-green', seersucker('#6f7d5c'))
out['acid-wash'] = save('acid-wash', acid('#3d3e41', '#a9aaac'))
out['redyed-teal'] = save('redyed-teal', mottled('#1d3a38', '#2f5753', 1.4, 10, 21))
out['redyed-violet'] = save('redyed-violet', mottled('#33283d', '#4d3d5a', 1.4, 10, 31))
out['weave-black'] = save('weave-black', weave('#1a1a1a'))
import os; print({k: os.path.getsize(v + '.png') for k, v in out.items()})
