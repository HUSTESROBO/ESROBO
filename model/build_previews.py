"""Create the three GitHub preview STLs from the left wrist at URDF joint zero.

Optional: numpy, scipy, trimesh and fast-simplification. These are decimated
visual aids only. They are never inputs to the robot or fabrication models.
"""

import xml.etree.ElementTree as ET

import fast_simplification
import numpy as np
import trimesh
from build_variants import PACKAGE, TOOL_RPY, TOOL_XYZ, ZERO
from scipy.spatial.transform import Rotation

OUT = PACKAGE.parent / "previews"
MODELS = {
    "l20lite": "esrobo_waist_with_head",
    "l20_g": "esrobo_l20_g",
    "dm_tac_v51": "esrobo_dm_tac_v51",
}


def transform(xyz, rpy):
    matrix = np.eye(4)
    matrix[:3, :3] = Rotation.from_euler("xyz", rpy).as_matrix()
    matrix[:3, 3] = xyz
    return matrix


def origin(node):
    tag = node.find("origin")
    if tag is None:
        return np.eye(4)
    return transform(*(np.fromstring(tag.get(key, "0 0 0"), sep=" ") for key in ("xyz", "rpy")))


def wrist(robot, name, pose):
    link = robot.find(f"link[@name='{name}']")
    for visual in link.findall("visual"):
        mesh = visual.find("geometry/mesh")
        path = mesh.attrib["filename"].removeprefix("package://esrobo_waist_with_head/")
        shape = trimesh.load_mesh(PACKAGE / path, process=False)
        shape.apply_scale(np.fromstring(mesh.get("scale", "1 1 1"), sep=" "))
        shape.apply_transform(pose @ origin(visual))
        shape.apply_scale(1000)
        shape.merge_vertices()
        # Keep the CAD-derived display meshes intact, especially the fingertip edges.
        if path.endswith(("/gm_open.stl", "/F.stl")):
            yield shape
            continue
        budget = max(850, round(len(shape.faces) * 0.145))
        if len(shape.faces) > budget:
            vertices, faces = fast_simplification.simplify(
                shape.vertices.copy(), shape.faces.copy(), target_count=budget, agg=6
            )
            shape = trimesh.Trimesh(vertices, faces, process=False)
        yield shape
    for joint in robot.findall("joint"):
        if joint.find("parent").attrib["link"] == name:
            yield from wrist(robot, joint.find("child").attrib["link"], pose @ origin(joint))


def main():
    OUT.mkdir(exist_ok=True)
    for label, variant in MODELS.items():
        xml = ET.parse(PACKAGE / "urdf" / (variant + ".urdf"))
        # Invert the tool frame. Show the mounting face up, fingers down.
        view = transform(ZERO, (np.pi, 0, 0 if label == "l20_g" else np.pi / 2))
        start = view @ np.linalg.inv(transform(TOOL_XYZ, TOOL_RPY))
        result = trimesh.util.concatenate(list(wrist(xml, "leftSensor_link", start)))
        output = OUT / (label + ".stl")
        result.export(output)
        if output.stat().st_size >= 10_000_000 or not 280 < result.extents[2] < 360:
            raise ValueError(f"Check units or file size: {output}")
        print(output.name, len(result.faces), result.extents.round(1))


if __name__ == "__main__":
    main()
