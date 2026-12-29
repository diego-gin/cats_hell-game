import copy
import io
import sys
import json
import struct
from pathlib import Path

from PIL import Image

MAX_SIZE = 512
JPEG_QUALITY = 75

ROOT = Path(__file__).resolve().parents[1]

PATH = (
    ROOT
    / "dist"
    / "cat's hell"
    / "_internal"
    / "data"
    / "maps"
    / "downtown_alley"
    / "map.glb"
)

if len(sys.argv) > 1:
    PATH = Path(sys.argv[1]).resolve()

raw = PATH.read_bytes()

magic, version, length = struct.unpack_from("<4sII", raw)

assert magic == b"glTF" and version == 2
assert length == len(raw)

json_size, json_type = struct.unpack_from("<II", raw, 12)
data = json.loads(raw[20 : 20 + json_size])

offset = 20 + json_size
bin_size, bin_type = struct.unpack_from("<II", raw, offset)

binary = memoryview(raw)[offset + 8 : offset + 8 + bin_size]

assert json_type == 0x4E4F534A
assert bin_type == 0x004E4942
assert len(data["buffers"]) == 1

original_data = copy.deepcopy(data)

views = data["bufferViews"]
original_views = original_data["bufferViews"]

geometry_views = set()

for accessor in data.get("accessors", []):
    if "bufferView" in accessor:
        geometry_views.add(accessor["bufferView"])

    for part in accessor.get("sparse", {}).values():
        if isinstance(part, dict) and "bufferView" in part:
            geometry_views.add(part["bufferView"])

if any(v.get("extensions") or v.get("buffer", 0) != 0 for v in views):
    raise ValueError("Unsupported buffer view layout")

images = data.get("images", [])
textures = data.get("textures", [])

protected = set()
color_images = set()


def register(info, target):
    if info is not None:
        target.add(textures[info["index"]]["source"])


for material in data.get("materials", []):
    pbr = material.get("pbrMetallicRoughness", {})

    register(pbr.get("baseColorTexture"), color_images)
    register(material.get("emissiveTexture"), color_images)

    register(pbr.get("metallicRoughnessTexture"), protected)
    register(material.get("normalTexture"), protected)
    register(material.get("occlusionTexture"), protected)


replacements = {}

for index, image in enumerate(images):
    view_index = image["bufferView"]
    view = views[view_index]

    if (
        view_index in geometry_views
        or sum(i.get("bufferView") == view_index for i in images) != 1
    ):
        continue

    start = view.get("byteOffset", 0)
    end = start + view["byteLength"]

    if any(
        j != view_index
        and start < v.get("byteOffset", 0) + v["byteLength"]
        and v.get("byteOffset", 0) < end
        for j, v in enumerate(views)
    ):
        continue

    start = view.get("byteOffset", 0)
    original = bytes(binary[start : start + view["byteLength"]])

    with Image.open(io.BytesIO(original)) as source:
        img = source.convert("RGBA")

    img.thumbnail((MAX_SIZE, MAX_SIZE), Image.Resampling.LANCZOS)

    opaque = img.getchannel("A").getextrema() == (255, 255)
    output = io.BytesIO()

    if opaque and index in color_images and index not in protected:
        img.convert("RGB").save(
            output, format="JPEG", quality=JPEG_QUALITY, optimize=True
        )
        mime = "image/jpeg"
    else:
        img.save(output, format="PNG", optimize=True)
        mime = "image/png"

    compressed = output.getvalue()

    if len(compressed) < len(original):
        replacements[view_index] = compressed
        image["mimeType"] = mime

    print(f"Texture {index + 1}/{len(images)}")

new_binary = bytearray()

cursor = 0
shift = 0

changes = []

for index in sorted(replacements, key=lambda i: original_views[i].get("byteOffset", 0)):
    view = original_views[index]
    start = view.get("byteOffset", 0)
    end = start + view["byteLength"]
    content = replacements[index]
    padding = (view["byteLength"] - len(content)) % 16

    new_binary.extend(binary[cursor:start])
    new_binary.extend(content)
    new_binary.extend(b"\0" * padding)

    changes.append((end, len(content) + padding - view["byteLength"]))

    cursor = end

new_binary.extend(binary[cursor:])

for index, view in enumerate(views):
    start = original_views[index].get("byteOffset", 0)
    view["byteOffset"] = start + sum(delta for end, delta in changes if end <= start)

    if index in replacements:
        view["byteLength"] = len(replacements[index])

data["buffers"][0]["byteLength"] = len(new_binary)

for index, old in enumerate(original_views):
    if index in replacements:
        continue

    new = views[index]
    a = old.get("byteOffset", 0)
    b = new["byteOffset"]
    n = old["byteLength"]

    if new["byteLength"] != n or binary[a : a + n] != memoryview(new_binary)[b : b + n]:
        raise ValueError(f"Non-image bufferView changed: {index}")

for key in original_data:
    if (
        key not in {"bufferViews", "buffers", "images"}
        and data[key] != original_data[key]
    ):
        raise ValueError(f"Metadata changed: {key}")

print("Validation OK: all non-image buffer views and geometry metadata preserved.")

json_bytes = json.dumps(data, separators=(",", ":")).encode("utf-8")

json_bytes += b" " * (-len(json_bytes) % 4)

total = 28 + len(json_bytes) + len(new_binary)

temp = PATH.with_suffix(".tmp")

with temp.open("wb") as file:
    file.write(struct.pack("<4sII", b"glTF", 2, total))
    file.write(struct.pack("<II", len(json_bytes), json_type))
    file.write(json_bytes)
    file.write(struct.pack("<II", len(new_binary), bin_type))
    file.write(new_binary)

temp.replace(PATH)

print(f"Original: {len(raw) / 1e6:.2f} MB")
print(f"Optimized: {total / 1e6:.2f} MB")
