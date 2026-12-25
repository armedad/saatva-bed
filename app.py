"""Desktop controller for the Saatva adjustable bed."""

from __future__ import annotations

import asyncio
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from bed import BedLink, Receiver


class BedApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Saatva bed")
        self.root.minsize(420, 560)
        self.link = BedLink()
        self.receivers: list[Receiver] = []
        self.checks: dict[str, tk.BooleanVar] = {}
        self.busy = False

        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

        self.status = tk.StringVar(value="Close the phone app first. The bed accepts one Bluetooth connection.")
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.after(200, self.scan)

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def _call(self, coro, on_done=None) -> None:
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)

        def finish() -> None:
            try:
                result = future.result()
            except Exception as exc:
                self.busy = False
                self.status.set(str(exc))
                return
            self.busy = False
            if on_done:
                on_done(result)

        def poll() -> None:
            if future.done():
                finish()
            else:
                self.root.after(50, poll)

        poll()

    def _build(self) -> None:
        pad = {"padx": 12, "pady": 6}
        outer = ttk.Frame(self.root, padding=12)
        outer.pack(fill=tk.BOTH, expand=True)

        ttk.Label(outer, text="Saatva bed", font=("Segoe UI", 16, "bold")).pack(anchor=tk.W)
        ttk.Label(
            outer,
            text="Hold a move button to keep moving. Release it to stop.",
            wraplength=380,
        ).pack(anchor=tk.W, pady=(0, 8))

        scan_row = ttk.Frame(outer)
        scan_row.pack(fill=tk.X)
        ttk.Button(scan_row, text="Scan", command=self.scan).pack(side=tk.LEFT)
        ttk.Button(scan_row, text="Connect", command=self.connect).pack(side=tk.LEFT, padx=6)
        ttk.Button(scan_row, text="Disconnect", command=self.disconnect).pack(side=tk.LEFT)

        self.receiver_box = ttk.LabelFrame(outer, text="Receivers", padding=8)
        self.receiver_box.pack(fill=tk.X, **pad)

        move = ttk.LabelFrame(outer, text="Move", padding=8)
        move.pack(fill=tk.X, **pad)
        self._hold_button(move, "Head up", "head_up", 0, 0)
        self._hold_button(move, "Head down", "head_down", 0, 1)
        self._hold_button(move, "Feet up", "feet_up", 1, 0)
        self._hold_button(move, "Feet down", "feet_down", 1, 1)

        presets = ttk.LabelFrame(outer, text="Presets", padding=8)
        presets.pack(fill=tk.X, **pad)
        self._tap_button(presets, "Flat", "flat", 0, 0)
        self._tap_button(presets, "Zero G", "zero_g", 0, 1)
        self._tap_button(presets, "Anti-snore", "anti_snore", 1, 0)
        self._tap_button(presets, "Memory 1", "memory_1", 1, 1)
        self._tap_button(presets, "Memory 2", "memory_2", 2, 0)
        ttk.Button(presets, text="Save memory 1", command=lambda: self.save_memory("save_memory_1")).grid(
            row=2, column=1, sticky="ew", padx=4, pady=4
        )
        ttk.Button(presets, text="Save memory 2", command=lambda: self.save_memory("save_memory_2")).grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=4, pady=4
        )
        presets.columnconfigure(0, weight=1)
        presets.columnconfigure(1, weight=1)

        extras = ttk.LabelFrame(outer, text="Adjustable Base Plus", padding=8)
        extras.pack(fill=tk.X, **pad)
        self._tap_button(extras, "TV", "tv", 0, 0)
        self._tap_button(extras, "Light", "light", 0, 1)
        self._tap_button(extras, "Massage", "massage", 1, 0)
        self._tap_button(extras, "Massage mode", "massage_mode", 1, 1)
        self._tap_button(extras, "Head massage up", "head_massage_up", 2, 0)
        self._tap_button(extras, "Head massage down", "head_massage_down", 2, 1)
        self._tap_button(extras, "Foot massage up", "foot_massage_up", 3, 0)
        self._tap_button(extras, "Foot massage down", "foot_massage_down", 3, 1)
        self._tap_button(extras, "Massage 10 min", "massage_timer_10", 4, 0)
        self._tap_button(extras, "Massage 20 min", "massage_timer_20", 4, 1)
        extras.columnconfigure(0, weight=1)
        extras.columnconfigure(1, weight=1)

        ttk.Label(outer, textvariable=self.status, wraplength=380).pack(anchor=tk.W, pady=(8, 0))

    def _hold_button(self, parent, label: str, name: str, row: int, column: int) -> None:
        button = ttk.Button(parent, text=label)
        button.grid(row=row, column=column, sticky="ew", padx=4, pady=4)
        button.bind("<ButtonPress-1>", lambda _event, command=name: self.hold_start(command))
        button.bind("<ButtonRelease-1>", lambda _event: self.hold_stop())
        parent.columnconfigure(column, weight=1)

    def _tap_button(self, parent, label: str, name: str, row: int, column: int) -> None:
        ttk.Button(parent, text=label, command=lambda: self.tap(name)).grid(
            row=row, column=column, sticky="ew", padx=4, pady=4
        )

    def _selected(self) -> list[str]:
        return [address for address, var in self.checks.items() if var.get()]

    def scan(self) -> None:
        if self.busy:
            return
        self.busy = True
        self.status.set("Scanning for the bed...")
        self._call(self.link.scan(), self._show_receivers)

    def _show_receivers(self, receivers: list[Receiver]) -> None:
        self.receivers = receivers
        for child in self.receiver_box.winfo_children():
            child.destroy()
        self.checks.clear()
        if not receivers:
            ttk.Label(self.receiver_box, text="No bed found. Move this PC closer and scan again.").pack(anchor=tk.W)
            self.status.set("No bed found.")
            return
        for receiver in receivers:
            var = tk.BooleanVar(value=True)
            self.checks[receiver.address] = var
            rssi = "" if receiver.rssi is None else f"  {receiver.rssi} dBm"
            ttk.Checkbutton(
                self.receiver_box,
                text=f"{receiver.name}{rssi}",
                variable=var,
            ).pack(anchor=tk.W)
        self.status.set(f"Found {len(receivers)} receiver(s). Connect, then hold a move button.")

    def connect(self) -> None:
        addresses = self._selected()
        if not addresses:
            self.status.set("Select at least one receiver.")
            return
        if self.busy:
            return
        self.busy = True
        self.status.set("Connecting...")
        self._call(self.link.connect(addresses), lambda _result: self.status.set("Connected."))

    def disconnect(self) -> None:
        if self.busy:
            return
        self.busy = True
        self.status.set("Disconnecting...")
        self._call(self.link.disconnect(), lambda _result: self.status.set("Disconnected."))

    def tap(self, name: str) -> None:
        if not self.link.connected_addresses:
            self.status.set("Connect first.")
            return
        self._call(self.link.tap(name), lambda _result: self.status.set(name.replace("_", " ")))

    def save_memory(self, name: str) -> None:
        if not self.link.connected_addresses:
            self.status.set("Connect first.")
            return
        label = "memory 1" if name.endswith("1") else "memory 2"
        if not messagebox.askyesno("Save memory", f"Save the current position as {label}?"):
            return
        self.tap(name)

    def hold_start(self, name: str) -> None:
        if not self.link.connected_addresses:
            self.status.set("Connect first.")
            return
        self.status.set(name.replace("_", " "))
        asyncio.run_coroutine_threadsafe(self.link.start_hold(name), self.loop)

    def hold_stop(self) -> None:
        asyncio.run_coroutine_threadsafe(self._stop_and_report(), self.loop)

    async def _stop_and_report(self) -> None:
        try:
            await self.link.stop_hold()
        except Exception as exc:
            self.root.after(0, lambda: self.status.set(str(exc)))
            return
        self.root.after(0, lambda: self.status.set("Stopped."))

    def _close(self) -> None:
        future = asyncio.run_coroutine_threadsafe(self.link.disconnect(), self.loop)
        try:
            future.result(timeout=5)
        except Exception:
            pass
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    BedApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
