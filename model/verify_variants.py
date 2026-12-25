#!/usr/bin/env python3
"""Offline checks for the three ESROBO descriptions. No ROS, network or hardware."""

import json
import xml.etree.ElementTree as ET
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from math import dist, isfinite, pi, remainder, tau
from pathlib import Path
from struct import iter_unpack, unpack_from

PREFIX = "package://esrobo_waist_with_head/meshes/"
MM = {"variants/l20_g/G1_sensor.stl", "variants/l20_g/G2_hand.stl"} | {
    f"variants/dm_tac_v51/{part}.stl" for part in ("A1", "A2", "C15", "F", "gm_open")
}
SIDES = ("left", "right")
ZERO = (0.0, 0.0, 0.0)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def vec(node, key, default="0 0 0"):
    out = tuple(map(float, (node.get(key, default) if node is not None else default).split()))
    check(len(out) == 3 and all(map(isfinite, out)), f"invalid {key}: {out}")
    return out


@lru_cache(None)
def faces(path):
    with path.open("rb") as stream:
        header = stream.read(84)
    check(
        header and not header.startswith(b"version https://git-lfs"),
        f"empty file or LFS pointer: {path}",
    )
    if path.suffix.lower() == ".dae":
        return None
    count = unpack_from("<I", header, 80)[0]
    check(count > 0 and path.stat().st_size == 84 + 50 * count, f"invalid binary STL: {path}")
    return count


@lru_cache(None)
def bounds(path):
    low, high = [float("inf")] * 3, [-float("inf")] * 3
    for tri in iter_unpack("<12x9f2x", path.read_bytes()[84:]):
        for i, value in enumerate(tri):
            if not isfinite(value):
                raise ValueError(f"invalid vertex: {path}")
            k = i % 3
            low[k] = min(low[k], value)
            high[k] = max(high[k], value)
    return low + high


@lru_cache(None)
def check_gm_tips(path):
    # Tool coordinates are in mm in the GM file. Above Z=210 only the pads
    # and finger carriers remain. A body bounding box alone misses wrong tips.
    tips = [[float("inf"), float("-inf"), float("inf")] for _ in SIDES]
    for tri in iter_unpack("<12x9f2x", path.read_bytes()[84:]):
        for i in (0, 3, 6):
            x, y, z = tri[i : i + 3]
            if z > 210:
                tip = tips[int(y > 0)]
                tip[0], tip[1], tip[2] = min(tip[0], x), max(tip[1], x), min(tip[2], abs(y))
    for lo, hi, inner in tips:
        check(
            abs(hi - lo - 35.0) < 0.1 and abs(inner - 47.3544) < 0.06,
            f"wrong GM pad or aperture: {path}",
        )


def canonical(element):
    return element.tag, element.attrib, [canonical(x) for x in element]


def inspect(package, variant, baseline=None):
    robot = ET.parse(package / "urdf" / (variant + ".urdf")).getroot()

    def names(tag):
        return {x.attrib["name"]: x for x in robot.findall(tag)}

    links, joints = names("link"), names("joint")
    check(
        robot.tag == "robot"
        and robot.get("name") == variant
        and all(
            "" not in d and len(d) == len(robot.findall(t))
            for t, d in (("link", links), ("joint", joints))
        ),
        "invalid robot or duplicate names",
    )
    children, parent, moving, mimic = {}, {}, set(), {}
    for name, j in joints.items():
        p, c = (j.find(part).attrib["link"] for part in ("parent", "child"))
        check(p in links and c in links and c not in parent, f"invalid parent/child: {name}")
        parent[c] = p
        children[c] = j
        check(j.get("type") in ("fixed", "revolute"), f"unexpected joint type: {name}")
        if j.get("type") == "revolute":
            moving.add(name)
            limit = j.find("limit")
            check(
                abs(dist(vec(j.find("axis"), "xyz"), ZERO) - 1) < 1e-4
                and limit is not None
                and float(limit.get("lower")) < float(limit.get("upper")),
                f"axis/limits: {name}",
            )
        if j.find("mimic") is not None:
            mimic[name] = j.find("mimic").attrib["joint"]
    check(links.keys() - parent.keys() == {"base_link"}, "single base_link root required")

    def subtree(name):
        result = {name}
        for _ in range(len(links)):
            more = {c for c, p in parent.items() if p in result} - result
            if not more:
                break
            result.update(more)
        return result

    check(subtree("base_link") == links.keys(), "cycle or disconnected link")
    for name, ref in mimic.items():
        check(
            name in moving and ref in moving - mimic.keys() and name.split("_")[0] == ref.split("_")[0],
            f"invalid or cross-hand mimic: {name} -> {ref}",
        )
    for origin in robot.iter("origin"):
        vec(origin, "xyz")
        vec(origin, "rpy")
    paths = {}
    for m in robot.iter("mesh"):
        uri = m.attrib["filename"]
        rel = uri.removeprefix(PREFIX)
        path = (package / "meshes" / rel).resolve()
        check(
            uri.startswith(PREFIX)
            and "\\" not in rel
            and not {"", ".", ".."}.intersection(rel.split("/"))
            and path.is_relative_to((package / "meshes").resolve())
            and path.suffix.lower() in (".stl", ".dae"),
            f"invalid mesh URI: {uri}",
        )
        check(path.is_file(), f"missing mesh: {path}")
        faces(path)
        paths[m] = path
        # CAD adapters and gripper in mm; the wrist, hand and camera meshes are in m.
        scale = 0.001 if rel in MM or rel.startswith("local_dm_tac/") else 1.0
        check(vec(m, "scale", "1 1 1") == (scale,) * 3, f"mesh scale: {uri}")

    def mesh(link):
        return paths[links[link].find("visual/geometry/mesh")]

    def mount(link, p, xyz=ZERO, rpy=ZERO):
        j = children[link]
        o = j.find("origin")
        angles = [remainder(a - b, tau) for a, b in zip(vec(o, "rpy"), rpy)]
        check(
            parent[link] == p
            and j.get("type") == "fixed"
            and dist(vec(o, "xyz"), xyz) < 5e-6
            and dist(angles, ZERO) < 1e-5,
            f"unexpected transform: {p} -> {link}",
        )

    body = set(links)
    is_old, is_hand = baseline is None, variant == "esrobo_l20_g"
    for i, side in enumerate(SIDES):
        sensor, prefix = side + "Sensor_link", side + "_"
        arm = subtree(sensor) - {sensor}
        body -= arm
        check(all(x.startswith(side) for x in arm), f"{sensor}: crossed side")
        check(
            faces(mesh(sensor)) == ((23676, 22008) if is_old else (17478, 15810))[i], f"{sensor}: sleeve"
        )
        if is_old or is_hand:
            root = side + "Hand_link" if is_old else prefix + "l20_hand_base_link"
            hand = subtree(root)
            channel = {children[k].get("name") for k in hand - {root}}
            check(
                (len(hand), len(channel & moving), len(channel & mimic.keys()))
                == ((21, 20, 10) if is_old else (22, 21, 5)),
                f"{side}: hand joints",
            )
            hand_meshes = {mesh(k) for k in hand}
            check(
                len(hand_meshes) == len(hand)
                and all(p.parent.name == side for p in hand_meshes)
                and sum(map(faces, hand_meshes))
                == ((359388, 360010) if is_old else (368590, 375964))[i],
                f"{side}: hand meshes",
            )
        if is_old:
            check(arm == hand, f"{side}: baseline hand")
            continue
        tool, camera = prefix + "tool_face", prefix + "wrist_camera"
        for k in arm | {sensor}:
            check(
                len(list(links[k].iter("mesh"))) == (0 if k == tool else 2),
                f"missing or duplicate visual/collision: {k}",
            )
            custom = variant.endswith("_local") and k in {prefix + "flange", prefix + "dm_gm"}
            folder = "local_dm_tac/" if custom else "variants/"
            for m in links[k].iter("mesh"):
                check(
                    m.get("filename").startswith(PREFIX + folder) and paths[m] == mesh(k),
                    f"unexpected visual/collision geometry: {k}",
                )
        # O, U, V and W from six measured bore centres in the nominal Sensor_link mesh.
        mount(tool, sensor, (-0.000121516, -0.049999853, 0), (pi / 2, -0.001636, -0.002430))
        check(
            faces(mesh(camera)) == 1680
            and mesh(camera).name == prefix + "camera.stl"
            and abs(bounds(mesh(camera))[0] - 0.08) < 1e-5,
            f"{camera}: separate camera in tool frame",
        )
        if is_hand:
            g1, g2 = prefix + "g1", prefix + "g2"
            mount(camera, tool)
            mount(g1, tool, ZERO, (0, 0, -pi / 2))
            mount(g2, g1, (0, 0, 0.023), (pi, 0, 0))
            mount(root, g1, (0, 0, 0.023))
            check(arm == hand | {tool, camera, g1, g2}, f"{sensor}: wrong hand branch")
            check(
                abs(bounds(mesh(g1))[5] - 13.2) < 0.01 and abs(bounds(mesh(g2))[5] - 9.8) < 0.01,
                "G1/G2 thickness",
            )
            for finger in ("thumb", "index", "middle", "ring", "pinky"):
                a = prefix + "l20_" + finger + "_"
                key = a + ("ip" if finger == "thumb" else "dip")
                src = a + ("mcp" if finger == "thumb" else "pip")
                mult = (1.02, 1.03)[i] if finger == "thumb" else 0.89
                ref = joints[key].find("mimic")
                check(
                    mimic.get(key) == src
                    and float(ref.get("multiplier")) == mult
                    and float(ref.get("offset", "0")) == 0,
                    f"unexpected coupling: {key}",
                )
        else:
            mount(camera, tool, (-0.0046127103, -0.010, -0.0159629869), (0, -pi / 12, 0))
            a1, a2, flange, gm, c15 = (prefix + k for k in ("a1", "a2", "flange", "dm_gm", "c15"))
            check(arm == {tool, camera, a1, a2, flange, gm, c15}, f"{sensor}: wrong gripper branch")
            for a, b in ((a1, tool), (a2, a1), (flange, a2), (gm, flange), (c15, tool)):
                mount(a, b)
            for link, zmin, zmax in (
                (a1, 0, 11.6),
                (a2, 8, 20),
                (flange, 16.5, 34.7),
                (c15, -30, -17.65),
            ):
                b = bounds(mesh(link))
                check(dist([b[2], b[5]], [zmin, zmax]) < 0.03, f"misplaced part: {link}")
            check_gm_tips(mesh(gm))
            b = bounds(mesh(gm))
            check(
                dist(b, [-26.9, -81.178, 25, 26.8, 81.178, 242.069]) < 0.2,
                f"open GM without duplicate flange: {b}",
            )
    trunk = {k: canonical(links[k]) for k in body if not k.endswith("Sensor_link")}
    original = {j.get("name"): canonical(j) for k, j in children.items() if k in body}
    check(is_old or (trunk, original) == baseline, "base body or original joint changed")
    print(
        f"{variant}: {len(links)} links, {len(joints)} joints, {len(moving) - len(mimic)} independent, "
        f"{len(mimic)} mimic, {len(set(paths.values()))} meshes"
    )
    return trunk, original


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "package",
        type=Path,
        nargs="?",
        default=Path(__file__).resolve().parent / "esrobo_waist_with_head",
        help="esrobo_waist_with_head package directory",
    )
    package = parser.parse_args().package.resolve()
    manifest = json.loads((package / "VARIANTS.json").read_text())
    entries = {
        "l20lite": "esrobo_waist_with_head",
        "l20_g": "esrobo_l20_g",
        "dm_tac_v51": "esrobo_dm_tac_v51",
    }
    check(
        {k: v["urdf"] for k, v in manifest["variants"].items()}
        == {k: f"urdf/{v}.urdf" for k, v in entries.items()},
        "unexpected model entry points",
    )
    for entry in manifest["files"]:
        path = (package / entry["path"]).resolve()
        check(path.is_relative_to(package), f"invalid manifest path: {path}")
        check(
            path.stat().st_size == entry["bytes"]
            and sha256(path.read_bytes()).hexdigest() == entry["sha256"],
            f"content differs or LFS data missing: {path}",
        )
    baseline = inspect(package, entries["l20lite"])
    for variant in (entries["l20_g"], entries["dm_tac_v51"]):
        inspect(package, variant, baseline)
    local = "esrobo_dm_tac_v51_local"
    if (package / "urdf" / (local + ".urdf")).exists():
        inspect(package, local, baseline)
