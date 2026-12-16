
import ipaddress
import json
import os
import subprocess


NEIGHBOR_STATES = {
    0: "Unreachable",
    1: "Incomplete",
    2: "Probe",
    3: "Delay",
    4: "Stale",
    5: "Reachable",
    6: "Permanent"
}


def classify_neighbor(ip_address, mac_address):
    """
    Classify a neighbour entry based on its IP and MAC addresses.
    """

    try:
        address = ipaddress.ip_address(ip_address)
    except ValueError:
        return "Unknown"

    if address.is_multicast:
        return "Multicast"

    if address.is_unspecified:
        return "Unspecified"

    mac = (mac_address or "").replace("-", "").replace(":", "").upper()

    if address == ipaddress.ip_address("255.255.255.255"):
        return "Broadcast"

    if mac == "FFFFFFFFFFFF":
        return "Broadcast"

    if not mac or mac == "000000000000":
        return "Unresolved"

    return "Unicast neighbour"


def inspect_neighbor_table():
    """
    Inspect the Windows neighbour table.

    Retrieves IP-to-MAC mappings, interface names,
    address families and readable neighbour states.

    This function does not modify network configuration.
    """

    if os.name != "nt":
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": "Neighbour table inspection is supported only on Windows."
        }

    powershell_command = """
    $ErrorActionPreference = 'Stop'

    $adapterMap = @{}

    Get-NetAdapter -IncludeHidden -ErrorAction SilentlyContinue |
        ForEach-Object {
            $adapterMap[[string]$_.ifIndex] = $_.Name
        }

    $entries = @(Get-NetNeighbor -ErrorAction Stop |
        ForEach-Object {

            $index = [string]$_.InterfaceIndex

            [PSCustomObject]@{
                InterfaceIndex = $_.InterfaceIndex
                InterfaceName = $adapterMap[$index]
                IPAddress = $_.IPAddress
                LinkLayerAddress = $_.LinkLayerAddress
                State = [int]$_.State
                PolicyStore = $_.PolicyStore
            }
        })

    $response = [PSCustomObject]@{
        EntryCount = $entries.Count
        Entries = $entries
    }

    ConvertTo-Json -InputObject $response -Compress -Depth 3
    """

    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                powershell_command
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False
        )

        if result.returncode != 0:
            return {
                "success": False,
                "entry_count": 0,
                "entries": [],
                "error": result.stderr.strip() or result.stdout.strip()
            }

        response = json.loads(result.stdout)

        entries = response.get("Entries") or []

        for entry in entries:

            raw_state = entry.get("State")

            try:
                state_number = int(raw_state)
                entry["State"] = NEIGHBOR_STATES.get(
                    state_number,
                    f"Unknown ({state_number})"
                )
            except (ValueError, TypeError):
                entry["State"] = str(raw_state)

            ip_address = entry.get("IPAddress", "")
            mac_address = entry.get("LinkLayerAddress", "")

            try:
                address = ipaddress.ip_address(ip_address)
                entry["AddressFamily"] = (
                    "IPv4" if address.version == 4 else "IPv6"
                )
            except ValueError:
                entry["AddressFamily"] = "Unknown"

            entry["EntryType"] = classify_neighbor(
                ip_address,
                mac_address
            )

        return {
            "success": True,
            "entry_count": len(entries),
            "entries": entries,
            "error": None
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": "Neighbour table inspection timed out."
        }

    except json.JSONDecodeError:
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": "Could not read the neighbour table output."
        }

    except FileNotFoundError:
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": "PowerShell was not found."
        }

    except OSError as error:
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": str(error)
        }
