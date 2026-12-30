"""Saatva bed MCP library. gauth or the Twilio stub host calls create_mcp()."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from bridge import BedBridge, load_config
from schema import home_assistant_config

_bridge: BedBridge | None = None
_mcp: FastMCP | None = None


def get_bridge() -> BedBridge:
    global _bridge
    if _bridge is None:
        _bridge = BedBridge(load_config())
    return _bridge


def create_mcp() -> FastMCP:
    global _mcp
    if _mcp is not None:
        return _mcp

    bridge = get_bridge()
    mcp = FastMCP(
        "saatva-bed",
        instructions=(
            "Controls the Saatva adjustable bed over Bluetooth. "
            "head_up, head_down, feet_up, and feet_down are short presses. "
            "start_head_up and the other start tools keep moving until stop. "
            "If that same continuous move is already running, another short press of the same button stops it. "
            "side is both, QRRM153912, or QRRM147600. "
            "stop accepts the same side values and defaults to both. "
            "A continuous move stops by itself after max_move_seconds if stop is not called. "
            "Plus models also have massage intensity, mode, timers, light, TV, and memory. "
            "get_home_assistant_config describes the two side devices and their entities. "
            "device_schema is the same payload under the older tool name."
        ),
    )

    @mcp.tool(name="get_home_assistant_config")
    async def get_home_assistant_config() -> dict[str, Any]:
        """Describe the devices and entities MCP Devices should create in Home Assistant."""
        return home_assistant_config()

    @mcp.tool(name="device_schema")
    async def device_schema() -> dict[str, Any]:
        """Return the same Home Assistant device schema as get_home_assistant_config."""
        return home_assistant_config()

    @mcp.tool()
    async def bed_status() -> dict[str, Any]:
        """Report whether the bed is connected and whether a move is running."""
        return bridge.status()

    @mcp.tool()
    async def head_up(side: str = "both") -> dict[str, Any]:
        """Short press of Head Up, like a quick tap on the remote."""
        return await bridge.pulse("head_up", side)

    @mcp.tool()
    async def head_down(side: str = "both") -> dict[str, Any]:
        """Short press of Head Down, like a quick tap on the remote."""
        return await bridge.pulse("head_down", side)

    @mcp.tool()
    async def feet_up(side: str = "both") -> dict[str, Any]:
        """Short press of Feet Up, like a quick tap on the remote."""
        return await bridge.pulse("feet_up", side)

    @mcp.tool()
    async def feet_down(side: str = "both") -> dict[str, Any]:
        """Short press of Feet Down, like a quick tap on the remote."""
        return await bridge.pulse("feet_down", side)

    @mcp.tool()
    async def start_head_up(side: str = "both") -> dict[str, Any]:
        """Start raising the head. Keeps moving until stop."""
        return await bridge.start("head_up", side)

    @mcp.tool()
    async def start_head_down(side: str = "both") -> dict[str, Any]:
        """Start lowering the head. Keeps moving until stop."""
        return await bridge.start("head_down", side)

    @mcp.tool()
    async def start_feet_up(side: str = "both") -> dict[str, Any]:
        """Start raising the feet. Keeps moving until stop."""
        return await bridge.start("feet_up", side)

    @mcp.tool()
    async def start_feet_down(side: str = "both") -> dict[str, Any]:
        """Start lowering the feet. Keeps moving until stop."""
        return await bridge.start("feet_down", side)

    @mcp.tool()
    async def stop(side: str = "both") -> dict[str, Any]:
        """Stop the current head or feet movement on one side or both."""
        return await bridge.stop(side)

    @mcp.tool()
    async def flat(side: str = "both") -> dict[str, Any]:
        """Press Flat."""
        return await bridge.tap("flat", side)

    @mcp.tool()
    async def zero_g(side: str = "both") -> dict[str, Any]:
        """Press Zero G."""
        return await bridge.tap("zero_g", side)

    @mcp.tool()
    async def anti_snore(side: str = "both") -> dict[str, Any]:
        """Press Anti-snore."""
        return await bridge.tap("anti_snore", side)

    @mcp.tool()
    async def memory_1(side: str = "both") -> dict[str, Any]:
        """Recall memory position 1."""
        return await bridge.tap("memory_1", side)

    @mcp.tool()
    async def memory_2(side: str = "both") -> dict[str, Any]:
        """Recall memory position 2."""
        return await bridge.tap("memory_2", side)

    @mcp.tool()
    async def save_memory_1(side: str = "both", confirm: bool = False) -> dict[str, Any]:
        """Save the current position as memory 1. Requires confirm true."""
        return await bridge.tap("save_memory_1", side, confirm)

    @mcp.tool()
    async def save_memory_2(side: str = "both", confirm: bool = False) -> dict[str, Any]:
        """Save the current position as memory 2. Requires confirm true."""
        return await bridge.tap("save_memory_2", side, confirm)

    @mcp.tool()
    async def tv(side: str = "both") -> dict[str, Any]:
        """Press TV. Present on Adjustable Base Plus remotes."""
        return await bridge.tap("tv", side)

    @mcp.tool()
    async def light(side: str = "both") -> dict[str, Any]:
        """Toggle the under-bed light. Present on Adjustable Base Plus remotes."""
        return await bridge.tap("light", side)

    @mcp.tool()
    async def massage(side: str = "both") -> dict[str, Any]:
        """Toggle massage. Present on Adjustable Base Plus remotes."""
        return await bridge.tap("massage", side)

    @mcp.tool()
    async def massage_mode(side: str = "both") -> dict[str, Any]:
        """Step the massage pattern or mode."""
        return await bridge.tap("massage_mode", side)

    @mcp.tool()
    async def head_massage_up(side: str = "both") -> dict[str, Any]:
        """Increase head massage intensity."""
        return await bridge.tap("head_massage_up", side)

    @mcp.tool()
    async def head_massage_down(side: str = "both") -> dict[str, Any]:
        """Decrease head massage intensity."""
        return await bridge.tap("head_massage_down", side)

    @mcp.tool()
    async def foot_massage_up(side: str = "both") -> dict[str, Any]:
        """Increase foot massage intensity."""
        return await bridge.tap("foot_massage_up", side)

    @mcp.tool()
    async def foot_massage_down(side: str = "both") -> dict[str, Any]:
        """Decrease foot massage intensity."""
        return await bridge.tap("foot_massage_down", side)

    @mcp.tool()
    async def massage_timer_10(side: str = "both") -> dict[str, Any]:
        """Set the massage timer to 10 minutes."""
        return await bridge.tap("massage_timer_10", side)

    @mcp.tool()
    async def massage_timer_20(side: str = "both") -> dict[str, Any]:
        """Set the massage timer to 20 minutes."""
        return await bridge.tap("massage_timer_20", side)

    @mcp.tool()
    async def disconnect() -> dict[str, Any]:
        """Stop any move and drop the Bluetooth connection now."""
        return await bridge.disconnect()

    _mcp = mcp
    return mcp
