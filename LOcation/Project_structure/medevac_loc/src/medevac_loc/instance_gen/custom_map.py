"""Load/save custom map instances from JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from medevac_loc.domain import (
    Capacities,
    Costs,
    Edge,
    Instance,
    Network,
    TimeConstants,
)


def load_instance_from_json(path: str | Path, *, seed_override: int | None = None) -> Instance:
    """Load an `Instance` from a JSON file."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return instance_from_mapping(payload, seed_override=seed_override)


def instance_from_mapping(
    payload: Mapping[str, Any],
    *,
    seed_override: int | None = None,
) -> Instance:
    """Build an `Instance` from a dict-like mapping."""
    ground = _parse_network(payload, "ground")
    air = _parse_network(payload, "air")
    roles = _parse_roles(payload)
    capacities = _parse_capacities(payload)
    costs = _parse_costs(payload)
    times = _parse_times(payload)
    base_demand = _to_float_map(payload.get("base_demand", {}), "base_demand")
    seed = int(seed_override if seed_override is not None else payload.get("seed", 0))

    return Instance(
        ground=ground,
        air=air,
        demand_nodes=roles["demand_nodes"],
        candidate_ccp=roles["candidate_ccp"],
        candidate_lz=roles["candidate_lz"],
        mtfs=roles["mtfs"],
        base_demand=base_demand,
        capacities=capacities,
        costs=costs,
        times=times,
        seed=seed,
    )


def save_instance_to_json(instance: Instance, path: str | Path) -> str:
    """Serialize an `Instance` into a JSON file."""
    out_path = Path(path)
    payload = {
        "seed": instance.seed,
        "ground": {
            "nodes": list(instance.ground.nodes),
            "edges": [
                {"src": e.src, "dst": e.dst, "travel_time": e.travel_time}
                for e in instance.ground.edges
            ],
        },
        "air": {
            "nodes": list(instance.air.nodes),
            "edges": [
                {"src": e.src, "dst": e.dst, "travel_time": e.travel_time}
                for e in instance.air.edges
            ],
        },
        "roles": {
            "demand": list(instance.demand_nodes),
            "ccp": list(instance.candidate_ccp),
            "lz": list(instance.candidate_lz),
            "mtf": list(instance.mtfs),
        },
        "base_demand": {str(k): float(v) for k, v in instance.base_demand.items()},
        "capacities": {
            "ccp": {str(k): float(v) for k, v in instance.capacities.ccp.items()},
            "lz": {str(k): float(v) for k, v in instance.capacities.lz.items()},
            "mtf": {str(k): float(v) for k, v in instance.capacities.mtf.items()},
            "air_corridor": [
                {"src": int(src), "dst": int(dst), "capacity": float(cap)}
                for (src, dst), cap in instance.capacities.air_corridor.items()
            ],
        },
        "costs": {
            "open_ccp": {str(k): float(v) for k, v in instance.costs.open_ccp.items()},
            "open_lz": {str(k): float(v) for k, v in instance.costs.open_lz.items()},
            "ground_per_unit": float(instance.costs.ground_per_unit),
            "air_per_unit": float(instance.costs.air_per_unit),
        },
        "times": {
            "golden_hour": float(instance.times.golden_hour),
            "load_at_ccp": float(instance.times.load_at_ccp),
            "transfer_at_lz": float(instance.times.transfer_at_lz),
        },
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")
    return str(out_path.resolve())


def _parse_network(payload: Mapping[str, Any], key: str) -> Network:
    raw = payload.get(key)
    if not isinstance(raw, Mapping):
        raise ValueError(f"Missing or invalid network '{key}'")
    nodes = _to_int_tuple(raw.get("nodes", ()), f"{key}.nodes")
    edges_raw = raw.get("edges", ())
    if not isinstance(edges_raw, list):
        raise ValueError(f"{key}.edges must be a list")
    edges: list[Edge] = []
    for idx, edge in enumerate(edges_raw):
        if not isinstance(edge, Mapping):
            raise ValueError(f"{key}.edges[{idx}] must be an object")
        src = _to_int(edge.get("src"), f"{key}.edges[{idx}].src")
        dst = _to_int(edge.get("dst"), f"{key}.edges[{idx}].dst")
        travel_time = float(edge.get("travel_time"))
        edges.append(Edge(src, dst, travel_time))
    return Network(nodes, tuple(edges))


def _parse_roles(payload: Mapping[str, Any]) -> dict[str, tuple[int, ...]]:
    raw = payload.get("roles", {})
    if not isinstance(raw, Mapping):
        raise ValueError("roles must be an object")
    return {
        "demand_nodes": _to_int_tuple(
            raw.get("demand", raw.get("demand_nodes", ())),
            "roles.demand",
        ),
        "candidate_ccp": _to_int_tuple(
            raw.get("ccp", raw.get("candidate_ccp", ())),
            "roles.ccp",
        ),
        "candidate_lz": _to_int_tuple(
            raw.get("lz", raw.get("candidate_lz", ())),
            "roles.lz",
        ),
        "mtfs": _to_int_tuple(raw.get("mtf", raw.get("mtfs", ())), "roles.mtf"),
    }


def _parse_capacities(payload: Mapping[str, Any]) -> Capacities:
    raw = payload.get("capacities", {})
    if not isinstance(raw, Mapping):
        raise ValueError("capacities must be an object")
    return Capacities(
        ccp=_to_float_map(raw.get("ccp", {}), "capacities.ccp"),
        lz=_to_float_map(raw.get("lz", {}), "capacities.lz"),
        mtf=_to_float_map(raw.get("mtf", {}), "capacities.mtf"),
        air_corridor=_to_air_corridor_map(raw.get("air_corridor", {})),
    )


def _parse_costs(payload: Mapping[str, Any]) -> Costs:
    raw = payload.get("costs", {})
    if not isinstance(raw, Mapping):
        raise ValueError("costs must be an object")
    return Costs(
        open_ccp=_to_float_map(raw.get("open_ccp", {}), "costs.open_ccp"),
        open_lz=_to_float_map(raw.get("open_lz", {}), "costs.open_lz"),
        ground_per_unit=float(raw.get("ground_per_unit", 1.0)),
        air_per_unit=float(raw.get("air_per_unit", 3.0)),
    )


def _parse_times(payload: Mapping[str, Any]) -> TimeConstants:
    raw = payload.get("times", {})
    if not isinstance(raw, Mapping):
        raise ValueError("times must be an object")
    return TimeConstants(
        golden_hour=float(raw.get("golden_hour", 60.0)),
        load_at_ccp=float(raw.get("load_at_ccp", 5.0)),
        transfer_at_lz=float(raw.get("transfer_at_lz", 8.0)),
    )


def _to_air_corridor_map(raw: Any) -> Mapping[tuple[int, int], float]:
    out: dict[tuple[int, int], float] = {}
    if isinstance(raw, Mapping):
        for key, val in raw.items():
            src, dst = _parse_air_key(key)
            out[(src, dst)] = float(val)
        return out
    if isinstance(raw, list):
        for idx, item in enumerate(raw):
            if not isinstance(item, Mapping):
                raise ValueError(f"capacities.air_corridor[{idx}] must be an object")
            src = _to_int(item.get("src"), f"capacities.air_corridor[{idx}].src")
            dst = _to_int(item.get("dst"), f"capacities.air_corridor[{idx}].dst")
            cap = float(item.get("capacity"))
            out[(src, dst)] = cap
        return out
    raise ValueError("capacities.air_corridor must be object or list")


def _parse_air_key(key: Any) -> tuple[int, int]:
    if isinstance(key, (tuple, list)) and len(key) == 2:
        return _to_int(key[0], "air_corridor key src"), _to_int(key[1], "air_corridor key dst")
    if isinstance(key, str):
        token = key.replace("->", ",")
        parts = [p.strip() for p in token.split(",") if p.strip()]
        if len(parts) == 2:
            return int(parts[0]), int(parts[1])
    raise ValueError(f"Invalid air corridor key: {key!r}")


def _to_float_map(raw: Any, name: str) -> Mapping[int, float]:
    if not isinstance(raw, Mapping):
        raise ValueError(f"{name} must be an object")
    out: dict[int, float] = {}
    for key, val in raw.items():
        out[_to_int(key, f"{name} key")] = float(val)
    return out


def _to_int_tuple(raw: Any, name: str) -> tuple[int, ...]:
    if not isinstance(raw, list):
        raise ValueError(f"{name} must be a list")
    return tuple(_to_int(item, name) for item in raw)


def _to_int(value: Any, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} expects integer-like value, got {value!r}") from exc


__all__ = [
    "instance_from_mapping",
    "load_instance_from_json",
    "save_instance_to_json",
]
