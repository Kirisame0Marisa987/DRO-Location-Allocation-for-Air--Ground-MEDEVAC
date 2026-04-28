"""Layer 1: instance, path, and scenario generation."""

from .custom_map import instance_from_mapping, load_instance_from_json, save_instance_to_json
from .paths import precompute_paths
from .scenarios import apply_scenario, sample_scenarios
from .synthetic import make_synthetic_instance
from .tiny import make_tiny_instance

__all__ = [
    "apply_scenario",
    "instance_from_mapping",
    "load_instance_from_json",
    "make_synthetic_instance",
    "make_tiny_instance",
    "precompute_paths",
    "sample_scenarios",
    "save_instance_to_json",
]
