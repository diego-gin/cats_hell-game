import io
import json
import struct

import numpy as np
from PIL import Image


class GLBLoader:
    """Reader for static, uncompressed Godot GLB maps."""

    COMPONENTS = {
        5120: "i1",
        5121: "u1",
        5122: "<i2",
        5123: "<u2",
        5125: "<u4",
        5126: "<f4",
    }
    WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def __init__(self, path):
        with path.open("rb") as file:
            magic, version, length = struct.unpack("<4sII", file.read(12))

            if magic != b"glTF" or version != 2 or length != path.stat().st_size:
                raise ValueError("Invalid GLB header")

            size, kind = struct.unpack("<II", file.read(8))

            if kind != 0x4E4F534A:
                raise ValueError("Invalid GLB JSON chunk")

            self.data = json.loads(file.read(size))

            size, kind = struct.unpack("<II", file.read(8))

            if kind != 0x004E4942:
                raise ValueError("Invalid GLB binary chunk")

            self.binary = file.read(size)

            if len(self.binary) != size:
                raise ValueError("Truncated GLB")

        if self.data.get("extensionsRequired"):
            unsupported = set(self.data["extensionsRequired"]) - {
                "GODOT_single_root",
                "KHR_materials_emissive_strength",
            }

            if unsupported:
                raise ValueError(f"Unsupported GLB extensions: {unsupported}")

        self.images = {}
        self.nodes = {}

        scene = self.data["scenes"][self.data.get("scene", 0)]

        for index in scene["nodes"]:
            self.collect_node(index, np.eye(4, dtype=np.float32))

    def collect_node(self, index, parent):
        node = self.data["nodes"][index]
        transform = parent @ self.node_transform(node)

        if "mesh" in node:
            name = node["name"]

            if name in self.nodes:
                raise ValueError(f"Duplicate mesh node: {name}")

            self.nodes[name] = (node["mesh"], transform)

        for child in node.get("children", []):
            self.collect_node(child, transform)

    @staticmethod
    def node_transform(node):
        if "matrix" in node:
            return np.asarray(node["matrix"], dtype=np.float32).reshape(4, 4).T
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        rotation = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ],
            dtype=np.float32,
        )

        matrix = np.eye(4, dtype=np.float32)

        matrix[:3, :3] = rotation * node.get("scale", (1, 1, 1))
        matrix[:3, 3] = node.get("translation", (0, 0, 0))

        return matrix

    def accessor(self, index):
        accessor = self.data["accessors"][index]

        if "sparse" in accessor or accessor.get("normalized"):
            raise ValueError("Unsupported sparse or normalized accessor")

        view = self.data["bufferViews"][accessor["bufferView"]]

        if view["buffer"] != 0:
            raise ValueError("External GLB buffers are unsupported")

        dtype = np.dtype(self.COMPONENTS[accessor["componentType"]])
        width = self.WIDTHS[accessor["type"]]
        offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", width * dtype.itemsize)

        return np.ndarray(
            (accessor["count"], width),
            dtype=dtype,
            buffer=self.binary,
            offset=offset,
            strides=(stride, dtype.itemsize),
        )

    def texture(self, info):
        if info is None:
            return None

        if info.get("texCoord", 0) != 0:
            raise ValueError("Only TEXCOORD_0 materials are supported")

        index = self.data["textures"][info["index"]]["source"]

        if index not in self.images:
            image = self.data["images"][index]
            view = self.data["bufferViews"][image["bufferView"]]
            start = view.get("byteOffset", 0)
            end = start + view["byteLength"]

            with Image.open(io.BytesIO(memoryview(self.binary)[start:end])) as source:
                self.images[index] = source.convert("RGBA")

        return self.images[index]

    def material(self, primitive, surface):
        index = primitive.get("material")
        material = self.data["materials"][index] if index is not None else {}
        pbr = material.get("pbrMetallicRoughness", {})
        color = pbr.get("baseColorFactor", (1, 1, 1, 1))
        normal = material.get("normalTexture", {})
        occlusion = material.get("occlusionTexture", {})
        emission = material.get("extensions", {}).get(
            "KHR_materials_emissive_strength", {}
        )

        return {
            "albedo_color": tuple(round(v * 255) for v in color[:3]),
            "alpha": color[3],
            "texture": self.texture(pbr.get("baseColorTexture")),
            "metallic": pbr.get("metallicFactor", 1.0),
            "roughness": pbr.get("roughnessFactor", 1.0),
            "metallic_roughness_texture": self.texture(
                pbr.get("metallicRoughnessTexture")
            ),
            "emission_color": tuple(material.get("emissiveFactor", (0, 0, 0))),
            "emission_strength": emission.get("emissiveStrength", 1.0),
            "emission_texture": self.texture(material.get("emissiveTexture")),
            "normal_texture": self.texture(material.get("normalTexture")),
            "normal_scale": normal.get("scale", 1.0),
            "occlusion_texture": self.texture(material.get("occlusionTexture")),
            "occlusion_strength": occlusion.get("strength", 1.0),
            "transparency": surface.get("transparency", 0),
            "object_transparency": surface.get("object_transparency", 0.0),
            "alpha_scissor_threshold": surface.get("alpha_scissor_threshold", 0.5),
            "cull_mode": surface.get("cull_mode", 0),
        }

    def load_mesh(self, name, surface):
        index, transform = self.nodes[name]
        meshes = []

        for primitive in self.data["meshes"][index]["primitives"]:
            if primitive.get("mode", 4) != 4:
                raise ValueError("Only triangle meshes are supported")

            attributes = primitive["attributes"]
            vertices = self.accessor(attributes["POSITION"])
            vertices = vertices @ transform[:3, :3].T + transform[:3, 3]

            if "indices" in primitive:
                faces = (
                    self.accessor(primitive["indices"]).reshape(-1, 3).astype(np.int32)
                )
            else:
                faces = np.arange(len(vertices), dtype=np.int32).reshape(-1, 3)

            if np.linalg.det(transform[:3, :3]) < 0:
                faces = faces[:, ::-1].copy()

            uv = None

            if "TEXCOORD_0" in attributes:
                uv = self.accessor(attributes["TEXCOORD_0"]).copy()
                uv[:, 1] = 1.0 - uv[:, 1]

            meshes.append(
                {
                    "vertices": vertices,
                    "faces": faces,
                    "uv": uv,
                    "bounds": np.array([vertices.min(axis=0), vertices.max(axis=0)]),
                    "material": self.material(primitive, surface),
                }
            )

        return meshes
