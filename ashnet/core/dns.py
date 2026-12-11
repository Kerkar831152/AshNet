
import json
import os
import subprocess


def inspect_dns_cache():
    """
    Read the Windows DNS client cache.

    This function only inspects cached DNS records.
    It does not modify or clear the cache.
    """

    if os.name != "nt":
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": "DNS cache inspection is supported only on Windows."
        }

    powershell_command = """
    $ErrorActionPreference = 'Stop'

    $entries = @(Get-DnsClientCache | Select-Object `
        Entry, Name, Type, Status, Section, TimeToLive, Data)

    ConvertTo-Json -InputObject $entries -Compress -Depth 3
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

        entries = json.loads(result.stdout)

        if isinstance(entries, dict):
            entries = [entries]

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
            "error": "DNS cache inspection timed out."
        }

    except json.JSONDecodeError:
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": "Could not read the DNS cache output."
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
