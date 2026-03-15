#!/usr/bin/env python3
"""
MCP Server for Enterprise SONiC.

Exposes tools to manage SONiC switches via the RESTCONF/YANG REST API.
Set environment variables or pass connection details per-tool.

Environment variables:
  SONIC_HOST      - Switch management IP or hostname (required)
  SONIC_USERNAME  - Login username (default: admin)
  SONIC_PASSWORD  - Login password (required)
  SONIC_VERIFY_SSL - Verify TLS cert (default: false)
"""

import json
import os
from typing import Any

import mcp.server.stdio
import mcp.types as types
from mcp.server import Server

from sonic_client import SonicClient

app = Server("enterprise-sonic")

# ---------------------------------------------------------------------------
# Helper – build client from env
# ---------------------------------------------------------------------------

def _client() -> SonicClient:
    host = os.environ.get("SONIC_HOST")
    if not host:
        raise ValueError("SONIC_HOST environment variable is required")
    username = os.environ.get("SONIC_USERNAME", "admin")
    password = os.environ.get("SONIC_PASSWORD")
    if not password:
        raise ValueError("SONIC_PASSWORD environment variable is required")
    verify = os.environ.get("SONIC_VERIFY_SSL", "false").lower() == "true"
    return SonicClient(host, username, password, verify_ssl=verify)


def _fmt(data: Any) -> str:
    return json.dumps(data, indent=2)


# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        # ── System ──────────────────────────────────────────────────────────
        types.Tool(
            name="get_system_info",
            description="Get switch hostname, software version, uptime, and platform details.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        # ── Interfaces ───────────────────────────────────────────────────────
        types.Tool(
            name="list_interfaces",
            description="List all physical and logical interfaces with their admin/oper state and speed.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="get_interface",
            description="Get detailed state for a single interface including counters.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Interface name, e.g. Ethernet0 or Management0"}
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="set_interface_admin_state",
            description="Administratively enable or disable an interface.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Interface name, e.g. Ethernet0"},
                    "enabled": {"type": "boolean", "description": "true = admin up, false = admin down"},
                },
                "required": ["name", "enabled"],
            },
        ),
        types.Tool(
            name="set_interface_description",
            description="Set the description/alias on an interface.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                },
                "required": ["name", "description"],
            },
        ),
        # ── VLANs ────────────────────────────────────────────────────────────
        types.Tool(
            name="list_vlans",
            description="List all configured VLANs.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="create_vlan",
            description="Create a new VLAN.",
            inputSchema={
                "type": "object",
                "properties": {
                    "vlan_id": {"type": "integer", "minimum": 1, "maximum": 4094},
                    "name": {"type": "string", "description": "Optional VLAN name"},
                },
                "required": ["vlan_id"],
            },
        ),
        types.Tool(
            name="delete_vlan",
            description="Delete a VLAN.",
            inputSchema={
                "type": "object",
                "properties": {
                    "vlan_id": {"type": "integer", "minimum": 1, "maximum": 4094},
                },
                "required": ["vlan_id"],
            },
        ),
        types.Tool(
            name="add_vlan_member",
            description="Add an interface to a VLAN as access or trunk member.",
            inputSchema={
                "type": "object",
                "properties": {
                    "vlan_id": {"type": "integer"},
                    "interface": {"type": "string", "description": "Interface name, e.g. Ethernet4"},
                    "tagging_mode": {
                        "type": "string",
                        "enum": ["tagged", "untagged"],
                        "description": "tagged = trunk, untagged = access",
                    },
                },
                "required": ["vlan_id", "interface", "tagging_mode"],
            },
        ),
        types.Tool(
            name="remove_vlan_member",
            description="Remove an interface from a VLAN.",
            inputSchema={
                "type": "object",
                "properties": {
                    "vlan_id": {"type": "integer"},
                    "interface": {"type": "string"},
                },
                "required": ["vlan_id", "interface"],
            },
        ),
        # ── IP / Routing ─────────────────────────────────────────────────────
        types.Tool(
            name="get_ip_interfaces",
            description="List all IP addresses assigned to interfaces.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="add_ip_address",
            description="Assign an IP address to an interface.",
            inputSchema={
                "type": "object",
                "properties": {
                    "interface": {"type": "string"},
                    "ip_prefix": {"type": "string", "description": "e.g. 192.168.1.1/24"},
                },
                "required": ["interface", "ip_prefix"],
            },
        ),
        types.Tool(
            name="remove_ip_address",
            description="Remove an IP address from an interface.",
            inputSchema={
                "type": "object",
                "properties": {
                    "interface": {"type": "string"},
                    "ip_prefix": {"type": "string"},
                },
                "required": ["interface", "ip_prefix"],
            },
        ),
        types.Tool(
            name="get_ip_routes",
            description="Show the IP routing table.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="add_static_route",
            description="Add a static IP route.",
            inputSchema={
                "type": "object",
                "properties": {
                    "prefix": {"type": "string", "description": "Destination prefix, e.g. 10.0.0.0/8"},
                    "nexthop": {"type": "string", "description": "Next-hop IP address"},
                    "vrf": {"type": "string", "description": "VRF name (default: default)"},
                },
                "required": ["prefix", "nexthop"],
            },
        ),
        types.Tool(
            name="delete_static_route",
            description="Delete a static IP route.",
            inputSchema={
                "type": "object",
                "properties": {
                    "prefix": {"type": "string"},
                    "nexthop": {"type": "string"},
                    "vrf": {"type": "string"},
                },
                "required": ["prefix", "nexthop"],
            },
        ),
        # ── BGP ──────────────────────────────────────────────────────────────
        types.Tool(
            name="get_bgp_global",
            description="Get BGP global configuration (ASN, router-id).",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="list_bgp_neighbors",
            description="List all BGP neighbors and their state.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="get_bgp_neighbor",
            description="Get detailed info for a specific BGP neighbor.",
            inputSchema={
                "type": "object",
                "properties": {
                    "neighbor_ip": {"type": "string"},
                },
                "required": ["neighbor_ip"],
            },
        ),
        # ── Port Channels (LAG) ───────────────────────────────────────────────
        types.Tool(
            name="list_port_channels",
            description="List all port channel (LAG) interfaces.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="create_port_channel",
            description="Create a new port channel.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "e.g. PortChannel1"},
                    "min_links": {"type": "integer", "description": "Minimum active member links"},
                    "mtu": {"type": "integer", "description": "MTU (default: 9100)"},
                },
                "required": ["name"],
            },
        ),
        types.Tool(
            name="add_port_channel_member",
            description="Add a physical interface to a port channel.",
            inputSchema={
                "type": "object",
                "properties": {
                    "port_channel": {"type": "string"},
                    "interface": {"type": "string"},
                },
                "required": ["port_channel", "interface"],
            },
        ),
        # ── ACLs ─────────────────────────────────────────────────────────────
        types.Tool(
            name="list_acls",
            description="List all ACL tables.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="get_acl_rules",
            description="Get all rules in an ACL table.",
            inputSchema={
                "type": "object",
                "properties": {
                    "acl_name": {"type": "string"},
                },
                "required": ["acl_name"],
            },
        ),
        # ── NTP / DNS ─────────────────────────────────────────────────────────
        types.Tool(
            name="get_ntp_servers",
            description="List configured NTP servers.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="get_dns_nameservers",
            description="List configured DNS nameservers.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
    ]


# ---------------------------------------------------------------------------
# Tool handlers
# ---------------------------------------------------------------------------

@app.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:

    def ok(data: Any) -> list[types.TextContent]:
        return [types.TextContent(type="text", text=_fmt(data))]

    def err(msg: str) -> list[types.TextContent]:
        return [types.TextContent(type="text", text=f"ERROR: {msg}")]

    try:
        c = _client()
    except ValueError as e:
        return err(str(e))

    try:
        # ── System ────────────────────────────────────────────────────────────
        if name == "get_system_info":
            data = c.get("openconfig-system:system/state")
            return ok(data)

        # ── Interfaces ────────────────────────────────────────────────────────
        elif name == "list_interfaces":
            data = c.get("openconfig-interfaces:interfaces")
            return ok(data)

        elif name == "get_interface":
            iface = arguments["name"]
            data = c.get(f"openconfig-interfaces:interfaces/interface={iface}")
            return ok(data)

        elif name == "set_interface_admin_state":
            iface = arguments["name"]
            enabled = arguments["enabled"]
            payload = {
                "openconfig-interfaces:config": {
                    "name": iface,
                    "enabled": enabled,
                }
            }
            c.patch(f"openconfig-interfaces:interfaces/interface={iface}/config", payload)
            return ok({"result": "ok", "interface": iface, "enabled": enabled})

        elif name == "set_interface_description":
            iface = arguments["name"]
            desc = arguments["description"]
            payload = {
                "openconfig-interfaces:config": {
                    "name": iface,
                    "description": desc,
                }
            }
            c.patch(f"openconfig-interfaces:interfaces/interface={iface}/config", payload)
            return ok({"result": "ok", "interface": iface, "description": desc})

        # ── VLANs ─────────────────────────────────────────────────────────────
        elif name == "list_vlans":
            data = c.get("openconfig-network-instance:network-instances/network-instance=default/vlans")
            return ok(data)

        elif name == "create_vlan":
            vid = arguments["vlan_id"]
            vlan_name = arguments.get("name", f"Vlan{vid}")
            payload = {
                "openconfig-network-instance:vlans": {
                    "vlan": [{
                        "vlan-id": vid,
                        "config": {
                            "vlan-id": vid,
                            "name": vlan_name,
                            "status": "ACTIVE",
                        }
                    }]
                }
            }
            c.patch(
                "openconfig-network-instance:network-instances/network-instance=default/vlans",
                payload,
            )
            return ok({"result": "ok", "vlan_id": vid, "name": vlan_name})

        elif name == "delete_vlan":
            vid = arguments["vlan_id"]
            c.delete(
                f"openconfig-network-instance:network-instances/network-instance=default/vlans/vlan={vid}"
            )
            return ok({"result": "ok", "vlan_id": vid, "deleted": True})

        elif name == "add_vlan_member":
            vid = arguments["vlan_id"]
            iface = arguments["interface"]
            mode = arguments["tagging_mode"]
            oc_mode = "TAGGED" if mode == "tagged" else "UNTAGGED"
            payload = {
                "openconfig-interfaces:routed-vlan": {
                    "openconfig-if-ethernet:ethernet": {
                        "openconfig-vlan:switched-vlan": {
                            "config": {
                                "access-vlan" if mode == "untagged" else "trunk-vlans": vid,
                                "interface-mode": oc_mode,
                            }
                        }
                    }
                }
            }
            c.patch(f"openconfig-interfaces:interfaces/interface={iface}", payload)
            return ok({"result": "ok", "vlan_id": vid, "interface": iface, "mode": mode})

        elif name == "remove_vlan_member":
            vid = arguments["vlan_id"]
            iface = arguments["interface"]
            c.delete(
                f"openconfig-interfaces:interfaces/interface={iface}/"
                f"openconfig-if-ethernet:ethernet/openconfig-vlan:switched-vlan/config/trunk-vlans={vid}"
            )
            return ok({"result": "ok", "vlan_id": vid, "interface": iface, "removed": True})

        # ── IP / Routing ──────────────────────────────────────────────────────
        elif name == "get_ip_interfaces":
            data = c.get("openconfig-interfaces:interfaces")
            # Extract only IP-related info
            interfaces = data.get("openconfig-interfaces:interfaces", {}).get("interface", [])
            ip_info = []
            for iface in interfaces:
                sub = iface.get("subinterfaces", {}).get("subinterface", [])
                for s in sub:
                    v4 = s.get("openconfig-if-ip:ipv4", {}).get("addresses", {}).get("address", [])
                    v6 = s.get("openconfig-if-ip:ipv6", {}).get("addresses", {}).get("address", [])
                    if v4 or v6:
                        ip_info.append({"interface": iface["name"], "ipv4": v4, "ipv6": v6})
            return ok(ip_info)

        elif name == "add_ip_address":
            iface = arguments["interface"]
            prefix = arguments["ip_prefix"]
            ip, mask = prefix.split("/")
            payload = {
                "openconfig-if-ip:ipv4": {
                    "addresses": {
                        "address": [{
                            "ip": ip,
                            "config": {"ip": ip, "prefix-length": int(mask)},
                        }]
                    }
                }
            }
            c.patch(
                f"openconfig-interfaces:interfaces/interface={iface}/subinterfaces/subinterface=0",
                payload,
            )
            return ok({"result": "ok", "interface": iface, "ip_prefix": prefix})

        elif name == "remove_ip_address":
            iface = arguments["interface"]
            ip = arguments["ip_prefix"].split("/")[0]
            c.delete(
                f"openconfig-interfaces:interfaces/interface={iface}/"
                f"subinterfaces/subinterface=0/openconfig-if-ip:ipv4/addresses/address={ip}"
            )
            return ok({"result": "ok", "interface": iface, "removed": arguments["ip_prefix"]})

        elif name == "get_ip_routes":
            data = c.get(
                "openconfig-network-instance:network-instances/network-instance=default/"
                "afts/ipv4-unicast"
            )
            return ok(data)

        elif name == "add_static_route":
            prefix = arguments["prefix"]
            nexthop = arguments["nexthop"]
            vrf = arguments.get("vrf", "default")
            payload = {
                "openconfig-local-routing:static-routes": {
                    "static": [{
                        "prefix": prefix,
                        "config": {"prefix": prefix},
                        "next-hops": {
                            "next-hop": [{
                                "index": nexthop,
                                "config": {
                                    "index": nexthop,
                                    "next-hop": nexthop,
                                },
                            }]
                        },
                    }]
                }
            }
            c.patch(
                f"openconfig-network-instance:network-instances/network-instance={vrf}/"
                "protocols/protocol=STATIC,static/static-routes",
                payload,
            )
            return ok({"result": "ok", "prefix": prefix, "nexthop": nexthop, "vrf": vrf})

        elif name == "delete_static_route":
            prefix = arguments["prefix"]
            nexthop = arguments["nexthop"]
            vrf = arguments.get("vrf", "default")
            c.delete(
                f"openconfig-network-instance:network-instances/network-instance={vrf}/"
                f"protocols/protocol=STATIC,static/static-routes/static={prefix}/"
                f"next-hops/next-hop={nexthop}"
            )
            return ok({"result": "ok", "prefix": prefix, "deleted": True})

        # ── BGP ───────────────────────────────────────────────────────────────
        elif name == "get_bgp_global":
            data = c.get(
                "openconfig-network-instance:network-instances/network-instance=default/"
                "protocols/protocol=BGP,bgp/bgp/global/config"
            )
            return ok(data)

        elif name == "list_bgp_neighbors":
            data = c.get(
                "openconfig-network-instance:network-instances/network-instance=default/"
                "protocols/protocol=BGP,bgp/bgp/neighbors"
            )
            return ok(data)

        elif name == "get_bgp_neighbor":
            nbr = arguments["neighbor_ip"]
            data = c.get(
                f"openconfig-network-instance:network-instances/network-instance=default/"
                f"protocols/protocol=BGP,bgp/bgp/neighbors/neighbor={nbr}"
            )
            return ok(data)

        # ── Port Channels ─────────────────────────────────────────────────────
        elif name == "list_port_channels":
            data = c.get("openconfig-interfaces:interfaces")
            ifaces = data.get("openconfig-interfaces:interfaces", {}).get("interface", [])
            lags = [i for i in ifaces if i.get("name", "").startswith("PortChannel")]
            return ok(lags)

        elif name == "create_port_channel":
            pc_name = arguments["name"]
            min_links = arguments.get("min_links", 1)
            mtu = arguments.get("mtu", 9100)
            payload = {
                "openconfig-interfaces:interfaces": {
                    "interface": [{
                        "name": pc_name,
                        "config": {
                            "name": pc_name,
                            "type": "iana-if-type:ieee8023adLag",
                            "mtu": mtu,
                        },
                        "openconfig-if-aggregate:aggregation": {
                            "config": {
                                "lag-type": "LACP",
                                "min-links": min_links,
                            }
                        },
                    }]
                }
            }
            c.patch("openconfig-interfaces:interfaces", payload)
            return ok({"result": "ok", "name": pc_name, "min_links": min_links, "mtu": mtu})

        elif name == "add_port_channel_member":
            pc = arguments["port_channel"]
            iface = arguments["interface"]
            payload = {
                "openconfig-if-ethernet:ethernet": {
                    "config": {
                        "aggregate-id": pc,
                    }
                }
            }
            c.patch(
                f"openconfig-interfaces:interfaces/interface={iface}/openconfig-if-ethernet:ethernet",
                payload,
            )
            return ok({"result": "ok", "port_channel": pc, "member": iface})

        # ── ACLs ──────────────────────────────────────────────────────────────
        elif name == "list_acls":
            data = c.get("openconfig-acl:acl/acl-sets")
            return ok(data)

        elif name == "get_acl_rules":
            acl = arguments["acl_name"]
            data = c.get(f"openconfig-acl:acl/acl-sets/acl-set={acl},ACL_L3/acl-entries")
            return ok(data)

        # ── NTP / DNS ─────────────────────────────────────────────────────────
        elif name == "get_ntp_servers":
            data = c.get("openconfig-system:system/ntp/servers")
            return ok(data)

        elif name == "get_dns_nameservers":
            data = c.get("openconfig-system:system/dns/servers")
            return ok(data)

        else:
            return err(f"Unknown tool: {name}")

    except Exception as exc:
        return err(str(exc))
    finally:
        c.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

async def main() -> None:
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
