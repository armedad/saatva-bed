# Registering an MCP with Home Assistant MCP Devices

MCP Devices turns one MCP server into Home Assistant devices and entities. A new MCP can join that integration without changing integration code.

## What the MCP must provide

Expose a tool that returns this schema. The documented name is `get_home_assistant_config`. MCP Devices defaults to `device_schema`; either name works if the config entry uses that tool name.

```json
{
  "schema_version": 1,
  "devices": [
    {
      "id": "device_id",
      "name": "Device name",
      "manufacturer": "Optional",
      "model": "Optional",
      "entities": [
        {
          "id": "entity_id",
          "name": "Entity name",
          "platform": "button",
          "actions": {
            "press": {"tool": "mcp_tool_name", "arguments": {}}
          }
        }
      ]
    }
  ]
}
```

The Saatva library advertises two devices, one per split-base receiver. Version 1 supports `button` and `cover`.

- A button calls `press`.
- A cover may call `open`, `close`, and `stop`.

Each action names an MCP tool on the same server and the arguments to pass.

## What to enter in Home Assistant

Add **MCP Devices** and fill:

| Field | Value |
|---|---|
| URL | The MCP HTTP endpoint |
| Token | Bearer token, if the host requires one |
| Schema source | Read the schema from an MCP tool |
| Schema tool | `get_home_assistant_config`, or whatever name that MCP uses |

One config entry is one MCP server. A second device MCP is a second config entry, not a new integration.

## Hosting

gauth can load the MCP as a library from `mcp-libraries.json`. The Twilio repo `main.py` stub can also serve the same library from that JSON.
