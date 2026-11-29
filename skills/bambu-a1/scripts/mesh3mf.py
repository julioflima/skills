"""Shared helpers to read meshes out of a Bambu Studio 3MF (zip) without extra deps."""
import re
import zipfile

import numpy as np

VERTEX_RE = re.compile(rb'<vertex x="([-\d.eE+]+)" y="([-\d.eE+]+)" z="([-\d.eE+]+)"\s*/>')
TRI_RE = re.compile(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"')


def mesh_files(zf: zipfile.ZipFile):
    """Object model files that actually hold a <mesh>."""
    out = []
    for name in zf.namelist():
        if name.startswith("3D/") and name.endswith(".model"):
            if b"<mesh>" in zf.read(name):
                out.append(name)
    return sorted(out)


def parse_mesh(data: bytes):
    verts = np.array([[float(a), float(b), float(c)] for a, b, c in VERTEX_RE.findall(data)])
    tris = np.array([[int(a), int(b), int(c)] for a, b, c in TRI_RE.findall(data)], dtype=np.int64)
    return verts, tris


def load_all(path):
    """Return a list of (file_name, verts, tris) for every mesh in the 3MF."""
    with zipfile.ZipFile(path) as zf:
        return [(n, *parse_mesh(zf.read(n))) for n in mesh_files(zf)]


def volume(verts, tris):
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def flat_faces(verts, tris, tol=1e-4):
    """Area of horizontal faces grouped by z, split into up-facing and down-facing."""
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    flat = (np.abs(a[:, 2] - b[:, 2]) < tol) & (np.abs(a[:, 2] - c[:, 2]) < tol)
    n = np.cross(b - a, c - a)
    up, down = {}, {}
    for i in np.nonzero(flat)[0]:
        z = round(float(a[i, 2]), 3)
        area = abs(n[i, 2]) / 2
        bucket = up if n[i, 2] > 0 else down
        bucket[z] = bucket.get(z, 0.0) + area
    return up, down
