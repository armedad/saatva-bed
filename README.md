# Saatva bed MCP library

Bluetooth MCP library for a Saatva adjustable bed. gauth can load it the same way it loads Twilio Lookup. A standalone process can also serve it with the stub launcher in the Twilio repo.

The library entry point is `server:create_mcp`.

## Host it from gauth

Add this library to gauth `mcp-libraries.json`. Use the bed repo as `python_path`:

```json
{
  "id": "saatva-bed",
  "enabled": true,
  "python_path": "../saatva-bed",
  "factory": "server:create_mcp",
  "call": {
    "transport": "streamable-http",
    "path": "/mcp-libraries/saatva-bed",
    "auth": "gauth-bearer",
    "username": "chee"
  }
}
```

Then call `http://<gauth-host>:4664/mcp-libraries/saatva-bed` with `Authorization: Bearer <gauth mcp token>`.

## Standalone stub launch

The stub host lives in the Twilio Lookup repo as `main.py`. It reads the same JSON shape:

```bat
python ..\twilio-lookup-mcp\main.py --config mcp-libraries.example.json --id saatva-bed
```

That serves `http://127.0.0.1:8952/mcp` with no extra process of its own in this repo.

On this PC, `start-bridge.bat` runs that stub with the shared virtualenv.

## Home Assistant

MCP Devices does not need a code change for a new MCP. Add another config entry:

1. URL of this library.
2. Bearer token if the host requires one.
3. Schema tool `get_home_assistant_config`. `device_schema` returns the same object for older configs.

The tool returns schema version 1: two devices, one per split-base receiver, with the full remote as covers and buttons. Each action pins `side` to that receiver. Optional `labels` in `bridge-config.json` rename the devices, for example `"QRRM153912": "Chee"`. See [MCP Devices](https://github.com/armedad/ha-mcp-devices) for the schema rules.

## Bed config

Copy `bridge-config.example.json` to `bridge-config.json` and put in the receiver names and addresses from a Bluetooth scan. The bed accepts one Bluetooth controller at a time. After 90 seconds of idle the library disconnects.

Short presses are `head_up`, `head_down`, `feet_up`, and `feet_down`. Continuous moves use `start_head_up`, `start_head_down`, `start_feet_up`, and `start_feet_down` until `stop`. While that same continuous move is running, another short press of the same button stops it. `stop` takes `side` and defaults to `both`.

The other tools match the Adjustable Base Plus remote: `flat`, `zero_g`, `anti_snore`, `memory_1`, `memory_2`, `save_memory_1`, `save_memory_2`, `tv`, `light`, `massage`, `massage_mode`, `head_massage_up`, `head_massage_down`, `foot_massage_up`, `foot_massage_down`, `massage_timer_10`, and `massage_timer_20`. Saving a memory requires `confirm: true`.
