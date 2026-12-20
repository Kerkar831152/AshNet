# AshNet

**Lightweight Windows Network Monitoring and Diagnostics Toolkit**

AshNet is a Windows-focused network monitoring and troubleshooting tool built with Python. It provides a command-line interface (CLI) for inspecting network health, diagnosing connectivity problems and performing user-approved repairs.

It also includes a lightweight Microsoft Edge extension that detects the active website and communicates with the local AshNet Native Messaging host.

## Features

### Network monitoring and diagnostics
- Inspect active network interfaces and IPv4 configuration.
- Examine default gateways, DNS configuration and MTU/MSS values.
- Monitor TCP connection states.
- Inspect network traffic statistics, errors and dropped packets.
- Diagnose network configuration and connectivity issues.
- Perform traceroute investigations.
- Monitor interface changes and network activity.

### Troubleshooting and repairs
- Generate diagnostic findings and troubleshooting recommendations.
- Flush the Windows DNS cache.
- Renew DHCP leases.
- Restart a selected network adapter.
- Restore automatic DNS configuration.

Repairs are manual and require user confirmation. AshNet does not automatically modify network settings.

### Microsoft Edge integration
- Detect the active HTTP or HTTPS website.
- Send the hostname, protocol and tab ID to the local Native Messaging host.
- Receive network diagnostic findings.
- Display Edge notifications for warning and critical findings.
- Suppress repeated notifications for the same finding during the cooldown period.

The extension does not collect cookies, page contents, browser history, request headers, request bodies or individual resource URLs.

## Architecture

```text
                 Microsoft Edge
                       |
                 AshNet Extension
                       |
                Native Messaging
                       |
                Python Native Host
                       |
              AshNet Diagnostic Core
                       |
              Network Information
                       |
                Diagnostic Findings
                       |
              Edge Notifications


              AshNet CLI
                  |
           Diagnostic Core
                  |
        Monitoring and Troubleshooting
                  |
          User-approved Repairs
```

The CLI is the primary interface for detailed diagnostics and repair operations. The Edge extension is a lightweight companion, not a network dashboard.

## Requirements

- Windows 10 or Windows 11
- Microsoft Edge for browser integration

Python is not required when using the packaged Windows executables.

## Installation

1. Download and extract `AshNet-Windows.zip`.
2. Open the extracted `AshNet` folder.
3. Open Microsoft Edge and navigate to `edge://extensions`.
4. Enable **Developer mode**.
5. Select **Load unpacked** and choose the `EdgeExtension` folder.
6. Copy the AshNet extension ID displayed by Edge.
7. Open PowerShell in the extracted `AshNet` folder.
8. Run:

```powershell
.\Install-AshNet.ps1
```

9. Enter the copied extension ID when prompted.
10. Restart Microsoft Edge.

The installer registers the Native Messaging host for the current Windows user.

## Using the CLI

Open PowerShell in the extracted `AshNet\CLI` folder.

Display available commands:

```powershell
.\AshNet.exe --help
```

Display help for a specific command:

```powershell
.\AshNet.exe diagnose --help
```

Available command groups:

| Command | Purpose |
|---|---|
| `scan` | Perform active connectivity checks |
| `trace` | Trace a network route |
| `diagnose` | Inspect network configuration and diagnostic findings |
| `monitor` | Monitor network activity |
| `troubleshoot` | Display findings and troubleshooting recommendations |
| `repair` | Perform an explicitly approved repair |

Use each command's `--help` option to see its available arguments.

## Using the Edge Extension

1. Open the AshNet extension from the Edge toolbar.
2. Turn monitoring ON.
3. Browse or switch between websites.
4. The extension sends permitted website identification information to the local Native Messaging host.
5. Warning and critical diagnostic findings can generate Edge notifications.

Detailed diagnostic output remains in the CLI.

## Privacy and Safety

AshNet is designed to minimize unnecessary network activity and data collection.

- Website detection is limited to the active website's hostname, protocol and tab ID.
- No browser page content, cookies, request bodies or headers are collected.
- Passive monitoring does not generate artificial connectivity probes.
- Active connectivity tests are performed through explicit CLI commands.
- Network repairs require user approval.
- The Edge extension does not automatically repair network settings.

## Project Structure

```text
AshNet/
├── ashnet/
│   ├── core/
│   ├── cli/
│   └── extension/
├── tests/
├── data/
├── ashnet_native_host.py
├── pyproject.toml
├── README.md
└── AshNet-Windows.zip
```

The packaged Windows release contains:

```text
AshNet/
├── CLI/
│   ├── AshNet.exe
│   └── _internal/
├── NativeHost/
│   ├── AshNetNativeHost.exe
│   └── _internal/
├── EdgeExtension/
├── Install-AshNet.ps1
└── README.md
```

## Technology Stack

- Python
- Typer
- Rich
- psutil
- PyInstaller
- Microsoft Edge Extensions API
- Native Messaging

## License

See the repository license information for usage and distribution terms.