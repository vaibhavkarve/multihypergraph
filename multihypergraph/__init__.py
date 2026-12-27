"""Graphs with multi-edges, hyper-edges and loops, and the maps between them."""

import importlib.metadata

from . import hashable_counter, morphisms, objects, plotting

__all__: list[str] = ["hashable_counter", "morphisms", "objects", "plotting"]

name: str = "multihypergraph"
__version__: str = importlib.metadata.version("multihypergraph")
