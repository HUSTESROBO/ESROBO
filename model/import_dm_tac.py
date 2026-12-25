#!/usr/bin/env python3
"""Import the DM-Tac GM assembly and the standard flange, either locally or for a display preview."""

import xml.etree.ElementTree as ET
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer

PACKAGE = Path(__file__).resolve().parent / "esrobo_waist_with_head"
GM_SHA = "4442067a3c542acf743f500fa2a713a122b22df525affec96f4131378a9b4064"
FLANGE_SHA = "d536ad566bd14387d8c5ac6bd4d536170fb7dd44beaab88c291d2d652c5267e3"


def read_step(path, expected):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"{path.name}: unrecognised revision, check axes and shell order before use")
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or not reader.TransferRoots():
        raise ValueError(f"Cannot read {path.name}")
    return reader.OneShape()


def mesh(shape, path, linear=0.04, angular=0.17):
    BRepMesh_IncrementalMesh(shape, linear, False, angular, True).Perform()
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape, str(path)):
        raise ValueError(f"Cannot tessellate {path}")
    return trimesh.load_mesh(path, process=False)


# The source hashes above fix the topology and shell numbering. This selection
# keeps the housing, external links, screw heads, finger carriers and pads.
# It omits the built-in flange (25) and hidden/minor internals. Selection was
# checked by sampling 80 orthographic views of the full assembly.
# fmt: off
DISPLAY_SHELLS = (
    0, 26, 27, 28, 29, 30, 31, 32, 34, 35, 36, 37, 38, 39, 40, 41, 42, 44, 45, 46,
    47, 48, 49, 50, 51, 53, 56, 62, 63, 64, 65, 67, 68, 69, 71, 74, 80, 81, 82, 83,
)
# fmt: on


def display_mesh(shape):
    # 0.1 mm coordinate grid. This derivative is strictly for viewing.
    shape.vertices = np.round(shape.vertices, 1)
    shape.merge_vertices()
    shape.update_faces(shape.nondegenerate_faces() & shape.unique_faces())
    shape.remove_unreferenced_vertices()
    return shape


def convert(gm_file, flange_file, display=False):
    gm = read_step(gm_file, GM_SHA)
    flange = read_step(flange_file, FLANGE_SHA)
    parts = []
    tolerance = (0.16, 0.40) if display else (0.04, 0.17)
    plate_tolerance = (0.12, 0.32) if display else (0.025, 0.11)
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        shells = TopExp_Explorer(gm, TopAbs_SHELL)
        while shells.More():
            parts.append(mesh(shells.Current(), folder / f"{len(parts)}.stl", *tolerance))
            shells.Next()
        plate = mesh(flange, folder / "F.stl", *plate_tolerance)
    # Same envelope, slightly different ear chamfers. Use one standard flange.
    if len(parts) != 85 or not np.allclose(sorted(parts[25].extents), [18.2, 67, 93], atol=0.1):
        raise ValueError("Unexpected GM flange shell or topology")
    selected = DISPLAY_SHELLS if display else [i for i in range(len(parts)) if i != 25]
    body = trimesh.util.concatenate([parts[i] for i in selected])
    body.vertices = body.vertices[:, [2, 0, 1]] * [-1, -1, 1] + [-0.75, 3.89265611257, 70.4766176011]
    plate.vertices = plate.vertices[:, [2, 0, 1]] * [-1, -1, 1] + [0, 0, 20]
    if not np.allclose(body.bounds, [[-26.9, -81.178, 25], [26.8, 81.178, 242.069]], atol=0.1):
        raise ValueError("Unexpected GM pose")
    if not np.allclose(plate.bounds, [[-33.5, -46.5, 16.5], [33.5, 46.5, 34.7]], atol=0.1):
        raise ValueError("Unexpected flange pose")
    if display:
        return display_mesh(body), display_mesh(plate)
    return body, plate


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("gm", type=Path)
    parser.add_argument("flange", type=Path)
    parser.add_argument(
        "--display-out", type=Path, help="export lightweight display meshes to a new directory"
    )
    args = parser.parse_args()
    gm, flange = convert(args.gm, args.flange, display=args.display_out is not None)
    if args.display_out is not None:
        args.display_out.mkdir(parents=True, exist_ok=False)
        for name, shape in (("gm_open.stl", gm), ("F.stl", flange)):
            shape.export(args.display_out / name)
            print(name, len(shape.faces), "triangles", shape.bounds.tolist())
        return
    root = ET.parse(PACKAGE / "urdf/esrobo_dm_tac_v51.urdf")
    root.getroot().set("name", "esrobo_dm_tac_v51_local")
    out = PACKAGE / "meshes/local_dm_tac"
    out.mkdir(exist_ok=True)
    for name, shape in (("gm_open.stl", gm), ("F.stl", flange)):
        shape.export(out / name)
        src = "package://esrobo_waist_with_head/meshes/variants/dm_tac_v51/" + name
        refs = root.findall(f".//mesh[@filename='{src}']")
        if len(refs) != 4:
            raise ValueError(f"Expected visual and collision for both wrists: {src}")
        for ref in refs:
            ref.set("filename", "package://esrobo_waist_with_head/meshes/local_dm_tac/" + name)
    dest = PACKAGE / "urdf/esrobo_dm_tac_v51_local.urdf"
    root.write(dest, encoding="utf-8", xml_declaration=True)
    print(f"Written {dest.name} for local use. Tracked models unchanged.")


if __name__ == "__main__":
    main()
