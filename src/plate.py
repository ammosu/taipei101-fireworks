"""Read uncompressed full-float scanline EXRs from Blender 5.2, including multipart."""
import struct
import numpy as np


def zstring(f):
    value = bytearray()
    while True:
        c = f.read(1)
        if not c:
            raise EOFError('EXR header')
        if c == b'\0':
            return value.decode()
        value.extend(c)


def header(f):
    attributes = {}
    while key := zstring(f):
        zstring(f)
        attributes[key] = f.read(struct.unpack('<I',f.read(4))[0])
    return attributes


def read(path):
    with open(path, 'rb') as f:
        if f.read(4) != b'\x76\x2f\x31\x01':
            raise ValueError('Invalid EXR')
        multipart = bool(struct.unpack('<I', f.read(4))[0] & 4096)
        parts = [header(f)]
        if multipart:
            while part := header(f):
                parts.append(part)
        data = {}
        for part in parts:
            if part['compression'] != b'\0':
                raise ValueError('Set exr_codec to NONE')
            x, y, x1, y1 = struct.unpack('<4i', part['dataWindow'])
            w, h = x1-x+1, y1-y+1
            channels = []
            ch = part['channels']
            while ch[0]:
                name, ch = ch.split(b'\0',1)
                if struct.unpack('<i', ch[:4])[0] != 2:
                    raise ValueError('Expected full float channels')
                channels.append(name.decode())
                ch = ch[16:]
            offsets = np.fromfile(f, '<u8', h)
            raw = np.memmap(path, 'u1', mode='r')
            # Offset table already follows image scanline order.
            for i,name in enumerate(channels):
                start = offsets.astype('i8') + (12 if multipart else 8) + i*w*4
                data[name.split('.',1)[-1]] = raw[start[:,None] + np.arange(w*4)].view('<f4')
    color = np.stack([data['Combined.'+c] for c in 'RGB'], axis=-1)
    normal = np.stack([data['Normal.'+c] for c in 'XYZ'], axis=-1)
    return color, data['Depth.Z'], normal

