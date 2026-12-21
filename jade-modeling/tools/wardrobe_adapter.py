"""Small, explicit interface between this owner project and the wardrobe tools.

The Lab constructs the added materials, topology and bindings. The project keeps
its tested editor document serializer. No editor or VTube Studio installation
is started on import.
"""
from cmo3_caff_rebuild import RawMember, rebuild_caff_with_raw_members
from cmo3_r21_iris_occlusion import replace_geometry, set_array
from cmo3_safe_roundtrip import _validate_surgical_layout as document_layout
from cmo3_safe_roundtrip import _replace_main_xml as replace_document_xml
from cmo3_secondary_professional import _binding_block as binding_block
from cmo3_secondary_professional import _grid_block as grid_block

__all__ = [
    "RawMember", "binding_block", "document_layout", "grid_block",
    "rebuild_caff_with_raw_members", "replace_document_xml", "replace_geometry", "set_array",
]
