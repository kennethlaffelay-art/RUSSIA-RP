"""Build texture-independent RenderWare pickup models with DragonFF gtaLib."""
import argparse
import math
from pathlib import Path

from gtaLib import dff as rw


BLUE = (23, 99, 166)
BLUE_EDGE = (16, 69, 122)
ICE = (176, 213, 230)
ICE_EDGE = (101, 149, 175)


class Solid:
    def __init__(self, name):
        self.name = name
        self.geo = rw.Geometry()
        self.geo.export_flags.update(light=False, export_normals=False)
        material = rw.Material()
        material.color = rw.RGBA(255, 255, 255, 255)
        material.surface_properties = rw.GeomSurfPro(1, 0, 0)
        self.geo.materials = [material]
        self.indices = {}

    def face(self, points, color):
        indices = []
        for point in points:
            key = (point, color)
            if key not in self.indices:
                self.indices[key] = len(self.geo.vertices)
                self.geo.vertices.append(rw.Vector(*point))
                self.geo.prelit_colors.append(rw.RGBA(*color, 255))
            indices.append(self.indices[key])
        for j in range(1, len(indices) - 1):
            self.geo.triangles.append(rw.Triangle(indices[j], indices[0], 0, indices[j + 1]))

    def prism(self, outline, depth, color, edge):
        # Input outlines are convex and counter-clockwise in the XZ plane.
        area = sum(x*Z-X*z for (x,z),(X,Z) in zip(outline,outline[1:]+outline[:1]))
        if area < 0:
            outline = list(reversed(outline))
        front = [(x, -depth / 2, z) for x, z in outline]
        back = [(x, depth / 2, z) for x, z in outline]
        self.face(front, color)
        self.face(back[::-1], color)
        for j in range(len(front)):
            k = (j + 1) % len(front)
            self.face([front[j], back[j], back[k], front[k]], edge)

    def write(self, path):
        vertices = self.geo.vertices
        center = tuple((max(a) + min(a)) / 2 for a in zip(*vertices))
        self.geo.bounding_sphere = rw.Sphere(*center, max(math.dist(center, p) for p in vertices) + .001)
        frame = rw.Frame()
        frame.name = self.name
        frame.position = rw.Vector(0, 0, 0)
        frame.rotation_matrix = rw.Matrix(rw.Vector(1,0,0), rw.Vector(0,1,0), rw.Vector(0,0,1))
        atomic = rw.Atomic()
        atomic.flags = 5
        clump = rw.Clump()
        clump.frame_list = [frame]
        clump.geometry_list = [self.geo]
        clump.atomic_list = [atomic]
        model = rw.dff()
        model.clumps = [clump]
        raw = bytes(model.write_memory(0x36003))
        path.write_bytes(raw)


def vehicle_pin():
    mesh = Solid("rrp_veh_pin")
    # The outer boundary drops to a point. The inner ring stays open around the car.
    outer, inner = [], []
    for i in range(40):
        angle = 2 * math.pi * i / 40
        x, z = math.cos(angle), math.sin(angle)
        outer.append((.32*x*(1-.40*max(0,-z)**2), .56 + .32*z - .24*max(0,-z)**5))
        inner.append((.187*x, .56 + .183*z))
    def p(point, y):
        return (point[0], y, point[1])
    for i in range(len(outer)):
        j = (i+1) % len(outer)
        panel = [outer[i], outer[j], inner[j], inner[i]]
        mesh.face([p(q,-.046) for q in panel], BLUE)
        mesh.face([p(q,.046) for q in reversed(panel)], BLUE)
        mesh.face([p(outer[i],-.046),p(outer[i],.046),p(outer[j],.046),p(outer[j],-.046)],BLUE_EDGE)
        mesh.face([p(inner[j],-.046),p(inner[j],.046),p(inner[i],.046),p(inner[i],-.046)],BLUE_EDGE)
    mesh.prism([(-.124,.566),(-.085,.624),(.069,.624),(.118,.566)], .054, ICE, ICE_EDGE)
    mesh.prism([(-.135,.508),(.135,.508),(.135,.554),(.104,.577),(-.103,.577),(-.135,.553)],
               .073, ICE, ICE_EDGE)
    for x in (-.088,.088):
        mesh.prism([(x-.025,.484),(x+.025,.484),(x+.025,.511),(x-.025,.511)],.057,ICE,ICE_EDGE)
    # A recessed, double-faced windshield separates the roof from the hood.
    glass = [(-.080,.577),(.073,.577),(.050,.609),(-.062,.609)]
    for depth in (-.028,.028):
        order = glass if depth < 0 else glass[::-1]
        mesh.face([p(q,depth) for q in order], (35,71,94))
    return mesh


def kiosk_arrow():
    mesh = Solid("rrp_kiosk_arrow")
    mesh.prism([(-.265,.34),(.265,.34),(0,.045)], .085, ICE, ICE_EDGE)
    mesh.prism([(-.131,.34),(.131,.34),(.131,.467),(-.131,.467)], .085, ICE, ICE_EDGE)
    # Two wings form a second, blue chevron over the light-blue arrow shaft.
    for direction in (-1, 1):
        outline = [(0,.44),(direction*.153,.587),(direction*.153,.69),(0,.546)]
        mesh.prism(outline, .095, BLUE, BLUE_EDGE)
    return mesh


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for mesh in (vehicle_pin(),kiosk_arrow()):
        mesh.write(args.out / (mesh.name + ".dff"))
