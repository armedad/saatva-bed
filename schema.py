"""Device and entity definition served to the Home Assistant MCP integration."""

from __future__ import annotations

from typing import Any

from bridge import load_config


def _button(
    entity_id: str,
    name: str,
    tool: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    return {
        "id": entity_id,
        "name": name,
        "platform": "button",
        "actions": {"press": {"tool": tool, "arguments": arguments}},
    }


def _cover(
    entity_id: str,
    name: str,
    open_tool: str,
    close_tool: str,
    side: str,
) -> dict[str, Any]:
    side_args = {"side": side}
    return {
        "id": entity_id,
        "name": name,
        "platform": "cover",
        "assumed_state": True,
        "actions": {
            "open": {"tool": open_tool, "arguments": dict(side_args)},
            "close": {"tool": close_tool, "arguments": dict(side_args)},
            "stop": {"tool": "stop", "arguments": dict(side_args)},
        },
    }


def _device_id(receiver: str) -> str:
    return "saatva_" + "".join(char.lower() if char.isalnum() else "_" for char in receiver)


def _device_name(receiver: str, labels: dict[str, str]) -> str:
    label = str(labels.get(receiver) or "").strip()
    if label:
        return f"{label}'s bed" if not label.lower().endswith("bed") else label
    return f"Saatva bed {receiver}"


def _entities(side: str) -> list[dict[str, Any]]:
    side_args = {"side": side}
    return [
        _cover("head", "Head", "start_head_up", "start_head_down", side),
        _cover("foot", "Foot", "start_feet_up", "start_feet_down", side),
        _button("head_up_short", "Head up short", "head_up", dict(side_args)),
        _button("head_down_short", "Head down short", "head_down", dict(side_args)),
        _button("foot_up_short", "Foot up short", "feet_up", dict(side_args)),
        _button("foot_down_short", "Foot down short", "feet_down", dict(side_args)),
        _button("stop", "Stop", "stop", dict(side_args)),
        _button("flat", "Flat", "flat", dict(side_args)),
        _button("zero_g", "Zero G", "zero_g", dict(side_args)),
        _button("anti_snore", "Anti-snore", "anti_snore", dict(side_args)),
        _button("memory_1", "Memory 1", "memory_1", dict(side_args)),
        _button("memory_2", "Memory 2", "memory_2", dict(side_args)),
        _button(
            "save_memory_1",
            "Save memory 1",
            "save_memory_1",
            {**side_args, "confirm": True},
        ),
        _button(
            "save_memory_2",
            "Save memory 2",
            "save_memory_2",
            {**side_args, "confirm": True},
        ),
        _button("tv", "TV", "tv", dict(side_args)),
        _button("light", "Light", "light", dict(side_args)),
        _button("massage", "Massage", "massage", dict(side_args)),
        _button("head_massage_up", "Head massage up", "head_massage_up", dict(side_args)),
        _button("head_massage_down", "Head massage down", "head_massage_down", dict(side_args)),
        _button("foot_massage_up", "Foot massage up", "foot_massage_up", dict(side_args)),
        _button("foot_massage_down", "Foot massage down", "foot_massage_down", dict(side_args)),
        _button("massage_mode", "Massage mode", "massage_mode", dict(side_args)),
        _button("massage_timer_10", "Massage 10 min", "massage_timer_10", dict(side_args)),
        _button("massage_timer_20", "Massage 20 min", "massage_timer_20", dict(side_args)),
    ]


def home_assistant_config() -> dict[str, Any]:
    config = load_config()
    labels = config.get("labels") or {}
    devices = []
    for receiver in config["receivers"]:
        devices.append(
            {
                "id": _device_id(receiver),
                "name": _device_name(receiver, labels),
                "manufacturer": "Saatva",
                "model": "Adjustable Base Plus",
                "entities": _entities(receiver),
            }
        )
    return {"schema_version": 1, "devices": devices}


def device_schema() -> dict[str, Any]:
    """Alias used by older MCP Devices configs."""
    return home_assistant_config()
