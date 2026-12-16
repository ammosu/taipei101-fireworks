"""Approximate the light bounced from the many tiny street emitters.

This is a world-space irradiance field, independent of camera and frame.
Build it from the street mesh itself. No external texture files are needed.
The projection fades vertically so the tops of the buildings stay dark.
"""
import numpy as np

from city_geometry import LIGHT
from city_skin import _packed


def _box_blur(pixels, radius):
    """Linear-time two-pass blur with a zero border rather than wrapped edges."""
    out = pixels
    for axis in (0, 1):
        pad = [(0, 0)]*3
        pad[axis] = (radius+1, radius)
        wide = np.pad(out, pad)
        total = wide.cumsum(axis=axis, dtype=np.float64)
        total = np.swapaxes(total, 0, axis)
        w = 2*radius+1
        out = np.swapaxes((total[w:]-total[:-w])/w, axis, 0)
    return out.astype('f')


class Bounce:
    width = 2592.
    resolution = 648

    def __init__(self):
        n = self.resolution
        self.points = np.zeros((n, n, 3), np.float32)

    def collect(self, batch):
        kinds = np.frombuffer(batch.mat, np.int32)
        pick = kinds == LIGHT
        faces = np.frombuffer(batch.xyz, np.float32).reshape(-1, 4, 3)[pick]
        rgb = np.frombuffer(batch.rgb, np.float32).reshape(-1, 3)[pick]
        if not len(faces):
            return
        p = faces.mean(axis=1)
        n = self.resolution
        x, y = ((p[:, :2]/self.width+.5)*n).astype(np.int32).T
        mask = (x >= 0) & (y >= 0) & (x < n) & (y < n) & (p[:, 2] < 84.)
        # Tonal weight of a luminous surface and its height above the road.
        area = np.linalg.norm(np.cross(faces[:, 1]-faces[:, 0],
                                       faces[:, 3]-faces[:, 0]), axis=1)
        power = np.clip(area, .018, 112.)**.64 * np.exp(-p[:, 2]/32.)
        np.add.at(self.points, (y[mask], x[mask]), rgb[mask]*power[mask, None])

    def pixels(self):
        local = _box_blur(_box_blur(self.points, 1), 1)
        street = _box_blur(_box_blur(local, 3), 3)
        hood = _box_blur(_box_blur(street, 9), 9)
        light = .021*local + .014*street + .0048*hood
        cutoff = np.clip((1.-np.abs(np.linspace(-1., 1., self.resolution)))*5.5, 0., 1.)
        edge = np.outer(cutoff, cutoff).astype('f')
        return light*edge[:, :, None]/(1.+light/.29)

    def apply(self, materials):
        tex = _packed('Pavement light field', self.pixels())
        for mat, amount in zip(materials, (.83, .43, .38, .61, .46, 0., .25, 0.)):
            if amount:
                self._project(mat, tex, amount)

    def _project(self, mat, texture, intensity):
        nodes, add_link = mat.node_tree.nodes, mat.node_tree.links.new
        shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        prev = shader.inputs['Emission Color'].links[0].from_socket

        def node(kind, x, y, operation=None):
            item = nodes.new('ShaderNode'+kind)
            item.location = (x, y)
            if operation:
                item.operation = operation
            return item

        coords = node('NewGeometry', -1340, -1020)
        uv = node('VectorMath', -1060, -1010, 'MULTIPLY_ADD')
        uv.inputs[1].default_value = (1./self.width, 1./self.width, 0.)
        uv.inputs[2].default_value = (.5, .5, 0.)
        add_link(coords.outputs['Position'], uv.inputs[0])
        sample = node('TexImage', -800, -995)
        sample.image, sample.extension = texture, 'CLIP'
        add_link(uv.outputs[0], sample.inputs['Vector'])
        xyz = node('SeparateXYZ', -1060, -1270)
        add_link(coords.outputs['Position'], xyz.inputs[0])
        height = node('MapRange', -800, -1310)
        height.clamp = True
        height.inputs['From Min'].default_value = 3.
        height.inputs['From Max'].default_value = 91.
        height.inputs['To Min'].default_value = intensity
        height.inputs['To Max'].default_value = 0.
        add_link(xyz.outputs['Z'], height.inputs['Value'])
        lit = node('VectorMath', -425, -978, 'SCALE')
        add_link(sample.outputs[0], lit.inputs[0])
        add_link(height.outputs[0], lit.inputs['Scale'])
        strength = shader.inputs['Emission Strength']
        base = node('VectorMath', -123, -731, 'SCALE')
        base.inputs['Scale'].default_value = strength.default_value
        add_link(prev, base.inputs[0])
        strength.default_value = 1.
        combined = node('VectorMath', 64, -933, 'ADD')
        add_link(base.outputs[0], combined.inputs[0])
        add_link(lit.outputs[0], combined.inputs[1])
        add_link(combined.outputs[0], shader.inputs['Emission Color'])
