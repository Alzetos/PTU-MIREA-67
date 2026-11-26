from pathlib import Path
import math
import struct

ROOT = Path(__file__).resolve().parent.parent
STL = ROOT / "Ведущий диск с пальцем.stl"
OBJ = ROOT / "Ведущий диск с пальцем.obj"
SCAD = ROOT / "Ведущий диск с пальцем.scad"

# Dimensions, mm
CRANK_RADIUS = 173.21
HUB_RADIUS = 50.0
ARM_HALF_WIDTH = 15.0
BASE_THICKNESS = 10.0
PIN_RADIUS = 6.0
PIN_LENGTH = 22.0
SEGMENTS = 96


def outline():
    """Outer contour of a Ø100 hub joined to a 30-mm arm with an R15 end."""
    alpha = math.asin(ARM_HALF_WIDTH / HUB_RADIUS)
    pts = []
    # Upper half of the rounded arm end: rightmost -> upper tangent.
    for i in range(SEGMENTS // 4 + 1):
        a = 2 * math.pi * i / SEGMENTS
        pts.append((CRANK_RADIUS + ARM_HALF_WIDTH * math.cos(a),
                    ARM_HALF_WIDTH * math.sin(a)))
    # Straight upper arm edge then the exposed hub arc, counter-clockwise.
    pts.append((math.sqrt(HUB_RADIUS**2 - ARM_HALF_WIDTH**2), ARM_HALF_WIDTH))
    hub_steps = SEGMENTS - 2 * round(alpha / (2 * math.pi) * SEGMENTS)
    for i in range(hub_steps + 1):
        a = alpha + (2 * math.pi - 2 * alpha) * i / hub_steps
        pts.append((HUB_RADIUS * math.cos(a), HUB_RADIUS * math.sin(a)))
    pts.append((CRANK_RADIUS, -ARM_HALF_WIDTH))
    # Lower half of rounded end: lower tangent -> rightmost.
    for i in range(SEGMENTS // 4 + 1):
        a = -math.pi / 2 + (math.pi / 2) * i / (SEGMENTS // 4)
        pts.append((CRANK_RADIUS + ARM_HALF_WIDTH * math.cos(a),
                    ARM_HALF_WIDTH * math.sin(a)))
    # Remove adjacent duplicates.
    clean = []
    for p in pts:
        if not clean or math.dist(p, clean[-1]) > 1e-7:
            clean.append(p)
    return clean


vertices = []
faces = []


def add_vertex(x, y, z):
    vertices.append((float(x), float(y), float(z)))
    return len(vertices) - 1


def add_extruded_polygon(poly, z0, z1):
    n = len(poly)
    bottom = [add_vertex(x, y, z0) for x, y in poly]
    top = [add_vertex(x, y, z1) for x, y in poly]
    cb = add_vertex(0, 0, z0)
    ct = add_vertex(0, 0, z1)
    for i in range(n):
        j = (i + 1) % n
        faces.append((cb, bottom[j], bottom[i]))
        faces.append((ct, top[i], top[j]))
        faces.append((bottom[i], bottom[j], top[j]))
        faces.append((bottom[i], top[j], top[i]))


def add_cylinder(cx, cy, radius, z0, z1, segments=96):
    b = []
    t = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        b.append(add_vertex(cx + radius * math.cos(a), cy + radius * math.sin(a), z0))
        t.append(add_vertex(cx + radius * math.cos(a), cy + radius * math.sin(a), z1))
    cb = add_vertex(cx, cy, z0)
    ct = add_vertex(cx, cy, z1)
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((cb, b[j], b[i]))
        faces.append((ct, t[i], t[j]))
        faces.append((b[i], b[j], t[j]))
        faces.append((b[i], t[j], t[i]))


add_extruded_polygon(outline(), 0.0, BASE_THICKNESS)
add_cylinder(CRANK_RADIUS, 0.0, PIN_RADIUS,
             BASE_THICKNESS, BASE_THICKNESS + PIN_LENGTH, SEGMENTS)


def normal(a, b, c):
    ux, uy, uz = (b[i] - a[i] for i in range(3))
    vx, vy, vz = (c[i] - a[i] for i in range(3))
    nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
    length = math.sqrt(nx*nx + ny*ny + nz*nz)
    return (0.0, 0.0, 0.0) if length == 0 else (nx/length, ny/length, nz/length)


with STL.open("wb") as f:
    header = "Driver crank: a=200 r=173.21 pin=12x22 base=10".encode("ascii")[:80]
    f.write(header.ljust(80, b"\0"))
    f.write(struct.pack("<I", len(faces)))
    for ia, ib, ic in faces:
        a, b, c = vertices[ia], vertices[ib], vertices[ic]
        f.write(struct.pack("<12fH", *normal(a, b, c), *a, *b, *c, 0))

with OBJ.open("w", encoding="utf-8") as f:
    f.write("# Ведущий диск-кривошип с пальцем\n")
    f.write("# a=200 mm, r=173.21 mm, pin Ø12x22 mm, base thickness 10 mm\n")
    for x, y, z in vertices:
        f.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
    for a, b, c in faces:
        f.write(f"f {a+1} {b+1} {c+1}\n")

SCAD.write_text(
    """// Ведущий диск-кривошип с пальцем, размеры в мм
$fn = 128;
r = 173.21;
base_h = 10;
pin_d = 12;
pin_h = 22;

union() {
  linear_extrude(height=base_h)
    union() {
      circle(d=100);
      hull() {
        circle(d=30);
        translate([r,0]) circle(d=30);
      }
    }
  translate([r,0,base_h]) cylinder(d=pin_d,h=pin_h);
}
""",
    encoding="utf-8",
)

print(f"STL: {STL}")
print(f"OBJ: {OBJ}")
print(f"SCAD: {SCAD}")
print(f"vertices={len(vertices)} triangles={len(faces)}")
