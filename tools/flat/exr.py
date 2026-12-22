import OpenEXR,numpy as np
def read(p):
    c=OpenEXR.File(p,separate_channels=True).channels(); return np.dstack([c[k].pixels.astype(np.float32) for k in 'BGRA'])
