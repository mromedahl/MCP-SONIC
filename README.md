# MCP Server – Enterprise SONiC

An MCP (Model Context Protocol) server that exposes Enterprise SONiC switch management as LLM-callable tools, using the SONiC RESTCONF/OpenConfig REST API.

## Requirements

- Python 3.10+
- `mcp` and `httpx` packages

```bash
pip install mcp httpx
```

## Configuration

Set the following environment variables before running:

| Variable | Required | Default | Description |
|---|---|---|---|
| `SONIC_HOST` | ✅ | — | Switch management IP or hostname |
| `SONIC_USERNAME` | | `admin` | Login username |
| `SONIC_PASSWORD` | ✅ | — | Login password |
| `SONIC_VERIFY_SSL` | | `false` | Verify TLS certificate (`true`/`false`) |

## Running

```bash
export SONIC_HOST=192.168.1.1
export SONIC_PASSWORD=YourPassword

python server.py
```

## Claude Desktop Integration

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "sonic": {
      "command": "python3",
      "args": ["/path/to/MCP-SONIC/server.py"],
      "env": {
        "SONIC_HOST": "192.168.1.1",
        "SONIC_USERNAME": "admin",
        "SONIC_PASSWORD": "YourPassword"
      }
    }
  }
}
```

## Available Tools

### System
| Tool | Description |
|---|---|
| `get_system_info` | Hostname, software version, uptime, platform |

### Interfaces
| Tool | Description |
|---|---|
| `list_interfaces` | All interfaces with admin/oper state and speed |
| `get_interface` | Detailed state + counters for one interface |
| `set_interface_admin_state` | Enable or disable an interface |
| `set_interface_description` | Set interface description |

### VLANs
| Tool | Description |
|---|---|
| `list_vlans` | All configured VLANs |
| `create_vlan` | Create a VLAN |
| `delete_vlan` | Delete a VLAN |
| `add_vlan_member` | Add interface to VLAN (tagged/untagged) |
| `remove_vlan_member` | Remove interface from VLAN |

### IP & Routing
| Tool | Description |
|---|---|
| `get_ip_interfaces` | IP addresses per interface |
| `add_ip_address` | Assign IP to interface |
| `remove_ip_address` | Remove IP from interface |
| `get_ip_routes` | IPv4 routing table |
| `add_static_route` | Add static route |
| `delete_static_route` | Delete static route |

### BGP
| Tool | Description |
|---|---|
| `get_bgp_global` | ASN and router-id |
| `list_bgp_neighbors` | All BGP neighbors and session state |
| `get_bgp_neighbor` | Detailed info for one BGP neighbor |

### Port Channels (LAG)
| Tool | Description |
|---|---|
| `list_port_channels` | All port channel interfaces |
| `create_port_channel` | Create a port channel |
| `add_port_channel_member` | Add physical interface to port channel |

### ACLs
| Tool | Description |
|---|---|
| `list_acls` | All ACL tables |
| `get_acl_rules` | Rules in a specific ACL |

### NTP / DNS
| Tool | Description |
|---|---|
| `get_ntp_servers` | Configured NTP servers |
| `get_dns_nameservers` | Configured DNS nameservers |

## API Reference

Enterprise SONiC exposes a RESTCONF API at `https://<switch-ip>/restconf/data/`.
Interactive Swagger docs are available at `https://<switch-ip>/ui`.

The server uses **OpenConfig YANG models** as the primary data model, which is the standard northbound API across all Enterprise SONiC distributions (Dell, Broadcom, etc.).
