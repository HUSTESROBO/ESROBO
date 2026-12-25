#!/usr/bin/env python3
"""Build a private full-detail sibling of the public DM-Tac reference from local STEP files."""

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


def convert(gm_file, flange_file):
    gm = read_step(gm_file, GM_SHA)
    flange = read_step(flange_file, FLANGE_SHA)
    parts = []
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        shells = TopExp_Explorer(gm, TopAbs_SHELL)
        while shells.More():
            parts.append(mesh(shells.Current(), folder / f"{len(parts)}.stl"))
            shells.Next()
        plate = mesh(flange, folder / "F.stl", 0.025, 0.11)
    # GM contains a copy of the flange. Replace it once by the dedicated model.
    if len(parts) != 85 or not np.allclose(sorted(parts[25].extents), [18.2, 67, 93], atol=0.1):
        raise ValueError("Unexpected GM flange shell or topology")
    parts.pop(25)
    body = trimesh.util.concatenate(parts)
    body.vertices = body.vertices[:, [2, 0, 1]] * [-1, -1, 1] + [-0.75, 3.89265611257, 70.4766176011]
    plate.vertices = plate.vertices[:, [2, 0, 1]] * [-1, -1, 1] + [0, 0, 20]
    if not np.allclose(body.bounds, [[-26.9, -81.178, 25], [26.8, 81.178, 242.069]], atol=0.1):
        raise ValueError("Unexpected GM pose")
    if not np.allclose(plate.bounds, [[-33.5, -46.5, 16.5], [33.5, 46.5, 34.7]], atol=0.1):
        raise ValueError("Unexpected flange pose")
    return body, plate


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("gm", type=Path)
    parser.add_argument("flange", type=Path)
    args = parser.parse_args()
    gm, flange = convert(args.gm, args.flange)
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
