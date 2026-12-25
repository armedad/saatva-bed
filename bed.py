"""Bluetooth connection to one or two Saatva bed receivers."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from bleak import BleakClient, BleakScanner

from protocol import NOTIFY_UUID, REFRESH_SECONDS, SERVICE_UUID, WRITE_UUID, command_frame


@dataclass
class Receiver:
    name: str
    address: str
    rssi: int | None


class BedLink:
    def __init__(self) -> None:
        self.clients: dict[str, BleakClient] = {}
        self._hold_tasks: dict[str, asyncio.Task] = {}
        self._hold_names: dict[str, str] = {}

    @property
    def connected_addresses(self) -> list[str]:
        return [address for address, client in self.clients.items() if client.is_connected]

    async def scan(self, seconds: float = 8.0) -> list[Receiver]:
        found = await BleakScanner.discover(timeout=seconds, return_adv=True)
        receivers: list[Receiver] = []
        for address, (device, advertisement) in found.items():
            name = advertisement.local_name or device.name or ""
            uuids = {uuid.lower() for uuid in (advertisement.service_uuids or [])}
            if name.upper().startswith("QRRM") or SERVICE_UUID in uuids:
                receivers.append(Receiver(name=name or address, address=address, rssi=advertisement.rssi))
        receivers.sort(key=lambda item: item.name)
        return receivers

    async def ensure_connected(self, addresses: list[str]) -> None:
        wanted = list(dict.fromkeys(addresses))
        missing = [address for address in wanted if address not in self.connected_addresses]
        if not missing:
            return
        errors: list[str] = []
        await asyncio.gather(*(self._open_one(address, errors) for address in missing))
        still_missing = [address for address in wanted if address not in self.connected_addresses]
        if still_missing:
            raise RuntimeError("; ".join(errors) or "no receivers connected")

    async def connect(self, addresses: list[str]) -> None:
        await self.disconnect()
        await self.ensure_connected(addresses)

    async def _open_one(self, address: str, errors: list[str]) -> None:
        stale = self.clients.pop(address, None)
        if stale is not None:
            try:
                await stale.disconnect()
            except Exception:
                pass
        client = BleakClient(address, timeout=25.0)
        try:
            await client.connect()
            if not client.is_connected:
                raise RuntimeError("not connected")
            self.clients[address] = client
        except Exception as exc:
            errors.append(f"{address}: {exc}")
            try:
                await client.disconnect()
            except Exception:
                pass

    async def disconnect(self) -> None:
        await self.stop_hold()
        clients = list(self.clients.values())
        self.clients.clear()
        for client in clients:
            try:
                await client.disconnect()
            except Exception:
                pass

    async def tap(self, name: str, addresses: list[str] | None = None) -> None:
        targets = self._targets(addresses)
        await self.stop_hold(targets)
        await self._write_addresses(targets, command_frame(name))

    async def start_hold(self, name: str, addresses: list[str] | None = None) -> None:
        targets = self._targets(addresses)
        payload = command_frame(name)
        for address in targets:
            await self._stop_hold_one(address)
            await self._write_address(address, payload)
            self._hold_names[address] = name
            self._hold_tasks[address] = asyncio.create_task(self._hold_loop(name, address))

    async def stop_hold(self, addresses: list[str] | None = None) -> None:
        targets = list(self._hold_tasks) if addresses is None else list(dict.fromkeys(addresses))
        for address in targets:
            await self._stop_hold_one(address)

    async def _stop_hold_one(self, address: str) -> None:
        task = self._hold_tasks.pop(address, None)
        self._hold_names.pop(address, None)
        if task is None:
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    async def _hold_loop(self, name: str, address: str) -> None:
        payload = command_frame(name)
        while True:
            await asyncio.sleep(REFRESH_SECONDS)
            await self._write_address(address, payload)

    def _targets(self, addresses: list[str] | None) -> list[str]:
        if not self.clients:
            raise RuntimeError("not connected")
        if addresses is None:
            return list(self.connected_addresses)
        targets = list(dict.fromkeys(addresses))
        missing = [address for address in targets if address not in self.connected_addresses]
        if missing:
            raise RuntimeError("not connected: " + ", ".join(missing))
        return targets

    async def _write_addresses(self, addresses: list[str], payload: bytes) -> None:
        for address in addresses:
            await self._write_address(address, payload)

    async def _write_address(self, address: str, payload: bytes) -> None:
        client = self.clients.get(address)
        if client is None or not client.is_connected:
            raise RuntimeError(f"{address} disconnected")
        await self._write(client, payload)

    async def _write(self, client: BleakClient, payload: bytes) -> None:
        characteristic = client.services.get_characteristic(WRITE_UUID)
        if characteristic is None:
            raise RuntimeError("bed write characteristic missing")
        # The official BedTech/Saatva apps write with a response. The receiver
        # also accepts write-without-response, which is the fallback.
        try:
            await client.write_gatt_char(characteristic, payload, response=True)
        except Exception:
            await client.write_gatt_char(characteristic, payload, response=False)


# Imported by the UI only to keep the notify UUID documented next to the link.
_ = NOTIFY_UUID
