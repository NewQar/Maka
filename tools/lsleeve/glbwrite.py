import json, struct, numpy as np
from glbtool import load, CT, NC
def save(path, js, bin_):
    j = json.dumps(js, separators=(',', ':')).encode(); j += b' ' * ((4 - len(j) % 4) % 4)
    b = bytes(bin_); b += b'\0' * ((4 - len(b) % 4) % 4)
    js_len = 12 + 8 + len(j) + 8 + len(b)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, js_len)); f.write(struct.pack('<II', len(j), 0x4E4F534A)); f.write(j)
        f.write(struct.pack('<II', len(b), 0x004E4942)); f.write(b)
def set_positions(js, bin_, acc_i, V):
    a = js['accessors'][acc_i]; bv = js['bufferViews'][a['bufferView']]
    assert a['componentType'] == 5126 and a['type'] == 'VEC3' and not bv.get('byteStride') in (None, 0, 12) is False
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0); stride = bv.get('byteStride', 12) or 12
    arr = np.frombuffer(bin_, np.uint8)  # view
    buf = bytearray(bin_)
    V32 = V.astype(np.float32)
    if stride == 12: buf[start:start + 12 * len(V)] = V32.tobytes()
    else:
        for i in range(len(V)): buf[start + i * stride: start + i * stride + 12] = V32[i].tobytes()
    a['min'] = V32.min(0).tolist(); a['max'] = V32.max(0).tolist()
    return bytes(buf)
