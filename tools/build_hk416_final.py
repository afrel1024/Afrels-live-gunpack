import copy
import json
import math
import pathlib
import struct
import uuid


def new_uuid():
    return str(uuid.uuid4())


def fmt(value):
    if abs(value) < 1e-10:
        value = 0.0
    return format(float(value), ".9g")


def read_glb(path):
    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise ValueError(f"Not a GLB: {path}")
    cursor = 12
    doc = None
    binary = b""
    while cursor + 8 <= len(data):
        length, chunk_type = struct.unpack_from("<II", data, cursor)
        cursor += 8
        chunk = data[cursor:cursor + length]
        cursor += length
        if chunk_type == 0x4E4F534A:
            doc = json.loads(chunk.decode("utf-8"))
        elif chunk_type == 0x004E4942:
            binary = chunk
    if doc is None:
        raise ValueError(f"No JSON chunk in {path}")
    return doc, binary


def read_accessor(doc, binary, index):
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    components = {
        "SCALAR": 1,
        "VEC2": 2,
        "VEC3": 3,
        "VEC4": 4,
        "MAT2": 4,
        "MAT3": 9,
        "MAT4": 16,
    }[accessor["type"]]
    formats = {
        5120: ("b", 1),
        5121: ("B", 1),
        5122: ("h", 2),
        5123: ("H", 2),
        5125: ("I", 4),
        5126: ("f", 4),
    }
    code, size = formats[accessor["componentType"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", components * size)
    values = []
    for i in range(accessor["count"]):
        value = struct.unpack_from("<" + code * components, binary, offset + i * stride)
        values.append(value[0] if components == 1 else value)
    return values


def load_animation(path, animation_name=None):
    doc, binary = read_glb(path)
    animation = next(
        (item for item in doc["animations"] if item.get("name") == animation_name),
        None,
    ) if animation_name else doc["animations"][0]
    if animation is None:
        raise ValueError(f"Animation {animation_name!r} not found in {path}")
    tracks = {}
    for channel in animation["channels"]:
        sampler = animation["samplers"][channel["sampler"]]
        times = read_accessor(doc, binary, sampler["input"])
        values = read_accessor(doc, binary, sampler["output"])
        tracks[(channel["target"]["node"], channel["target"]["path"])] = (
            [float(v) for v in times],
            values,
            sampler.get("interpolation", "LINEAR"),
        )
    return doc, tracks


def qnorm(q):
    length = math.sqrt(sum(x * x for x in q))
    if length < 1e-12:
        return (0.0, 0.0, 0.0, 1.0)
    return tuple(x / length for x in q)


def qmul(q, r):
    x, y, z, w = q
    X, Y, Z, W = r
    return (
        w * X + x * W + y * Z - z * Y,
        w * Y - x * Z + y * W + z * X,
        w * Z + x * Y - y * X + z * W,
        w * W - x * X - y * Y - z * Z,
    )


def qrot(q, v):
    x, y, z, w = qnorm(q)
    vx, vy, vz = v
    # q * v * inverse(q), in a form that avoids temporary quaternions.
    tx = 2.0 * (y * vz - z * vy)
    ty = 2.0 * (z * vx - x * vz)
    tz = 2.0 * (x * vy - y * vx)
    return (
        vx + w * tx + (y * tz - z * ty),
        vy + w * ty + (z * tx - x * tz),
        vz + w * tz + (x * ty - y * tx),
    )


def qslerp(a, b, t):
    a = qnorm(a)
    b = qnorm(b)
    dot = sum(x * y for x, y in zip(a, b))
    if dot < 0:
        b = tuple(-x for x in b)
        dot = -dot
    if dot > 0.9995:
        return qnorm(tuple(x + t * (y - x) for x, y in zip(a, b)))
    theta = math.acos(max(-1.0, min(1.0, dot)))
    sin_theta = math.sin(theta)
    wa = math.sin((1.0 - t) * theta) / sin_theta
    wb = math.sin(t * theta) / sin_theta
    return tuple(wa * x + wb * y for x, y in zip(a, b))


def sample_track(track, time, path):
    times, values, interpolation = track
    if not times:
        return None
    if time <= times[0]:
        return values[0]
    if time >= times[-1]:
        return values[-1]
    hi = 1
    while hi < len(times) and times[hi] < time:
        hi += 1
    lo = hi - 1
    if interpolation == "STEP":
        return values[lo]
    span = times[hi] - times[lo]
    t = 0.0 if span == 0 else (time - times[lo]) / span
    if path == "rotation":
        return qslerp(values[lo], values[hi], t)
    return tuple(a + t * (b - a) for a, b in zip(values[lo], values[hi]))


def local_trs(doc, tracks, node_index, time):
    node = doc["nodes"][node_index]
    translation = tuple(node.get("translation", (0.0, 0.0, 0.0)))
    rotation = tuple(node.get("rotation", (0.0, 0.0, 0.0, 1.0)))
    scale = tuple(node.get("scale", (1.0, 1.0, 1.0)))
    for path in ("translation", "rotation", "scale"):
        track = tracks.get((node_index, path))
        if track:
            value = sample_track(track, time, path)
            if path == "translation":
                translation = tuple(value)
            elif path == "rotation":
                rotation = qnorm(value)
            else:
                scale = tuple(value)
    return translation, qnorm(rotation), scale


def compose(parent_t, parent_q, parent_s, local):
    t, q, s = local
    scaled_t = tuple(t[i] * parent_s[i] for i in range(3))
    rotated_t = qrot(parent_q, scaled_t)
    world_t = tuple(parent_t[i] + rotated_t[i] for i in range(3))
    world_q = qnorm(qmul(parent_q, q))
    world_s = tuple(parent_s[i] * s[i] for i in range(3))
    return world_t, world_q, world_s


def relative_hand_pose(doc, tracks, time, chain):
    identity = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0))
    wpn = compose(*identity, local_trs(doc, tracks, 2, time))
    hand = identity
    for node_index in chain:
        hand = compose(*hand, local_trs(doc, tracks, node_index, time))
    wpn_t, wpn_q, _ = wpn
    hand_t, hand_q, _ = hand
    inv_wpn_q = (-wpn_q[0], -wpn_q[1], -wpn_q[2], wpn_q[3])
    rel_t = qrot(inv_wpn_q, tuple(hand_t[i] - wpn_t[i] for i in range(3)))
    rel_q = qnorm(qmul(inv_wpn_q, hand_q))
    # Source's root-motion basis rotates its rig axes into the weapon model axes.
    basis = (-0.5, -0.5, -0.5, 0.5)
    basis_inv = (0.5, 0.5, 0.5, 0.5)
    pos = tuple(v * 16.0 for v in qrot(basis, rel_t))
    rot = qnorm(qmul(qmul(basis, rel_q), basis_inv))
    return pos, rot


def quat_to_euler_xyz(q):
    x, y, z, w = qnorm(q)
    sinr = 2.0 * (w * x + y * z)
    cosr = 1.0 - 2.0 * (x * x + y * y)
    roll = math.atan2(sinr, cosr)
    sinp = 2.0 * (w * y - z * x)
    pitch = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1 else math.asin(sinp)
    siny = 2.0 * (w * z + x * y)
    cosy = 1.0 - 2.0 * (y * y + z * z)
    yaw = math.atan2(siny, cosy)
    return [math.degrees(roll), math.degrees(pitch), math.degrees(yaw)]


def unwrap_euler(values):
    result = []
    prev = None
    for row in values:
        current = list(row)
        if prev is not None:
            for i in range(3):
                while current[i] - prev[i] > 180:
                    current[i] -= 360
                while current[i] - prev[i] < -180:
                    current[i] += 360
        result.append(current)
        prev = current
    return result


def keyframe(channel, time, xyz):
    return {
        "channel": channel,
        "data_points": [{"x": fmt(xyz[0]), "y": fmt(xyz[1]), "z": fmt(xyz[2])}],
        "uuid": new_uuid(),
        "time": round(float(time), 9),
        "color": -1,
        "interpolation": "linear",
    }


