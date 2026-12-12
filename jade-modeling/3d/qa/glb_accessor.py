"""Read packed, interleaved or sparse glTF mesh and animation accessors."""

import numpy as np


def accessor(model, index):
    a = model.gltf["accessors"][index]
    widths = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}
    types = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
    dtype, width = np.dtype(types[a["componentType"]]), widths[a["type"]]
    def offset(descriptor):
        view = model.gltf["bufferViews"][descriptor["bufferView"]]
        return view.get("byteOffset", 0) + descriptor.get("byteOffset", 0)
    if "bufferView" in a:
        stride = model.gltf["bufferViews"][a["bufferView"]].get("byteStride", width * dtype.itemsize)
        data = np.ndarray((a["count"], width), dtype, model.binary, offset(a),
                          strides=(stride, dtype.itemsize))
    else:
        data = np.zeros((a["count"], width), dtype)
    if "sparse" in a:
        s = a["sparse"]
        keys = np.frombuffer(model.binary, types[s["indices"]["componentType"]], s["count"], offset(s["indices"]))
        values = np.frombuffer(model.binary, dtype, s["count"] * width, offset(s["values"]))
        data = data.copy()
        data[keys] = values.reshape(-1, width)
    return data
