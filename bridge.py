"""Bluetooth bed control used by the Saatva MCP library."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from bed import BedLink
from protocol import HOLD_CODES, TAP_CODES

CONFIG_PATH = Path(__file__).with_name("bridge-config.json")
SAVE_COMMANDS = {"save_memory_1", "save_memory_2"}
DEFAULT_RECEIVERS = {
    "QRRM153912": "57:4C:54:01:CF:0A",
    "QRRM147600": "57:4C:54:7A:25:A2",
}
PULSE_SECONDS = 0.4


def load_config() -> dict[str, Any]:
    created = not CONFIG_PATH.exists()
    if CONFIG_PATH.exists():
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    else:
        config = {}
    config.setdefault("idle_seconds", 90)
    config.setdefault("max_move_seconds", 30)
    config.setdefault("pulse_seconds", PULSE_SECONDS)
    config.setdefault("receivers", DEFAULT_RECEIVERS)
    config.setdefault("labels", {})
    if created:
        CONFIG_PATH.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return config


def resolve_side(side: str, receivers: dict[str, str]) -> list[str]:
    key = side.strip()
    if key == "both":
        return list(receivers.values())
    if key in receivers:
        return [receivers[key]]
    for name, address in receivers.items():
        if key.lower() in {name.lower(), address.lower()}:
            return [address]
    known = ", ".join(["both", *receivers])
    raise ValueError(f"side must be one of: {known}")


def receiver_name(address: str, receivers: dict[str, str]) -> str:
    for name, value in receivers.items():
        if value == address:
            return name
    return address


class BedBridge:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.link = BedLink()
        self.lock = asyncio.Lock()
        self.idle_task: asyncio.Task | None = None
        self.move_limit_tasks: dict[str, asyncio.Task] = {}
        self.moving: dict[str, str] = {}

    def status(self) -> dict[str, Any]:
        connected = self.link.connected_addresses
        names = [
            name
            for name, address in self.config["receivers"].items()
            if address in connected
        ]
        moving = {
            receiver_name(address, self.config["receivers"]): command
            for address, command in self.moving.items()
        }
        return {
            "ok": True,
            "connected": names,
            "moving": moving or None,
            "idle_seconds": self.config["idle_seconds"],
            "pulse_seconds": self.config["pulse_seconds"],
            "max_move_seconds": self.config["max_move_seconds"],
        }

    async def pulse(self, command: str, side: str) -> dict[str, Any]:
        if command not in HOLD_CODES:
            raise ValueError(f"{command} is not a move button")
        addresses = resolve_side(side, self.config["receivers"])
        async with self.lock:
            if addresses and all(self.moving.get(address) == command for address in addresses):
                await self._stop_move(addresses)
                if self.link.connected_addresses:
                    self._arm_idle()
                result = self.status()
                result["command"] = command
                result["side"] = side
                result["pulse"] = False
                result["stopped"] = True
                return result
            await self._connect(addresses)
            try:
                await self._stop_move(addresses)
                await self.link.start_hold(command, addresses)
                self._mark_moving(addresses, command)
                await asyncio.sleep(float(self.config["pulse_seconds"]))
            finally:
                await self._stop_move(addresses)
            self._arm_idle()
            result = self.status()
            result["command"] = command
            result["side"] = side
            result["pulse"] = True
            return result

    async def start(self, command: str, side: str) -> dict[str, Any]:
        if command not in HOLD_CODES:
            raise ValueError(f"{command} is not a move button")
        addresses = resolve_side(side, self.config["receivers"])
        async with self.lock:
            await self._connect(addresses)
            try:
                await self._stop_move(addresses)
                await self.link.start_hold(command, addresses)
            except Exception:
                await self._disconnect()
                raise
            self._mark_moving(addresses, command)
            self._arm_move_limit(addresses)
            if self.idle_task is not None:
                self.idle_task.cancel()
                self.idle_task = None
            result = self.status()
            result["command"] = command
            result["side"] = side
            return result

    async def tap(self, command: str, side: str, confirm: bool = False) -> dict[str, Any]:
        if command not in TAP_CODES:
            raise ValueError(f"unknown command {command}")
        if command in SAVE_COMMANDS and not confirm:
            raise ValueError(f"{command} requires confirm true")
        addresses = resolve_side(side, self.config["receivers"])
        async with self.lock:
            await self._connect(addresses)
            try:
                await self._stop_move(addresses)
                await self.link.tap(command, addresses)
            except Exception:
                await self._disconnect()
                raise
            self._arm_idle()
            result = self.status()
            result["command"] = command
            result["side"] = side
            return result

    async def stop(self, side: str = "both") -> dict[str, Any]:
        addresses = resolve_side(side, self.config["receivers"])
        async with self.lock:
            await self._stop_move(addresses)
            if self.link.connected_addresses:
                self._arm_idle()
            result = self.status()
            result["command"] = "stop"
            result["side"] = side
            return result

    async def disconnect(self) -> dict[str, Any]:
        async with self.lock:
            await self._disconnect()
            return self.status()

    async def _connect(self, addresses: list[str]) -> None:
        await self.link.ensure_connected(addresses)

    def _mark_moving(self, addresses: list[str], command: str) -> None:
        for address in addresses:
            self.moving[address] = command

    def _arm_idle(self) -> None:
        if self.idle_task is not None:
            self.idle_task.cancel()
        self.idle_task = asyncio.create_task(self._idle_disconnect())

    async def _idle_disconnect(self) -> None:
        try:
            await asyncio.sleep(float(self.config["idle_seconds"]))
        except asyncio.CancelledError:
            return
        async with self.lock:
            if self.moving:
                return
            await self.link.disconnect()

    def _arm_move_limit(self, addresses: list[str]) -> None:
        for address in addresses:
            task = self.move_limit_tasks.pop(address, None)
            if task is not None:
                task.cancel()
            self.move_limit_tasks[address] = asyncio.create_task(self._stop_after_limit(address))

    async def _stop_after_limit(self, address: str) -> None:
        try:
            await asyncio.sleep(float(self.config["max_move_seconds"]))
        except asyncio.CancelledError:
            return
        async with self.lock:
            await self._stop_move([address])
            self._arm_idle()

    async def _stop_move(self, addresses: list[str] | None = None) -> None:
        targets = list(self.moving) if addresses is None else list(addresses)
        for address in targets:
            task = self.move_limit_tasks.pop(address, None)
            if task is not None and task is not asyncio.current_task():
                task.cancel()
            self.moving.pop(address, None)
        if self.link.connected_addresses:
            connected_targets = [
                address for address in targets if address in self.link.connected_addresses
            ]
            if connected_targets:
                await self.link.stop_hold(connected_targets)
        elif addresses is None:
            await self.link.stop_hold()

    async def _disconnect(self) -> None:
        if self.idle_task is not None:
            self.idle_task.cancel()
            self.idle_task = None
        await self._stop_move()
        await self.link.disconnect()

    async def close(self) -> None:
        async with self.lock:
            await self._disconnect()
