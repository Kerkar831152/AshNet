
import json
import os
import subprocess


def inspect_dns_cache(hostname=None):
    """
    Inspect the Windows DNS cache.

    If hostname is provided, return only records matching
    that hostname. Otherwise, return all cached records.

    This function is read-only.
    """

    if os.name != "nt":
        return {
            "success": False,
            "entry_count": 0,
            "entries": [],
            "error": "DNS cache inspection is supported only on Windows."
        }

    if hostname is not None:
        if not isinstance(hostname, str) or not hostname.strip():
            raise ValueError("A valid hostname is required.")

        hostname = hostname.strip().rstrip(".")

        if (
            "://" in hostname
            or "/" in hostname
            or any(character.isspace() for character in hostname)
        ):
            raise ValueError("Provide a hostname, not a complete URL.")

    hostname_filter = ""

    if hostname:
        hostname_filter = (
            "Where-Object { $_.Entry -eq "
            + "'" + hostname.replace("'", "''") + "' } |"
        )

    powershell_command = f"""
    $ErrorActionPreference = 'Stop'

    $entries = @(Get-DnsClientCache |
        {hostname_filter}
        Select-Object Entry, Name, Type, Status, Section, TimeToLive, Data)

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
            "hostname": hostname,
            "entry_count": len(entries),
            "entries": entries,
            "error": None
        }

    except subprocess.TimeoutExpired:
        error = "DNS cache inspection timed out."

    except json.JSONDecodeError:
        error = "Could not read the DNS cache output."

    except FileNotFoundError:
        error = "PowerShell was not found."

    except OSError as exception:
        error = str(exception)

    return {
        "success": False,
        "hostname": hostname,
        "entry_count": 0,
        "entries": [],
        "error": error
    }
