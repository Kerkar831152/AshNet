
def detect_interface_changes(previous_interfaces, current_interfaces):
    """
    Compare two interface snapshots and report configuration changes.
    Does not generate network traffic.
    """

    if previous_interfaces is None:
        return []

    previous = {
        interface.get("name"): interface
        for interface in previous_interfaces
        if interface.get("name")
    }

    current = {
        interface.get("name"): interface
        for interface in current_interfaces
        if interface.get("name")
    }

    changes = []

    previous_names = set(previous)
    current_names = set(current)

    for name in sorted(current_names - previous_names):
        changes.append({
            "interface": name,
            "type": "connected",
            "message": f"Network interface detected: {name}"
        })

    for name in sorted(previous_names - current_names):
        changes.append({
            "interface": name,
            "type": "disconnected",
            "message": f"Network interface disappeared: {name}"
        })

    for name in sorted(previous_names & current_names):
        old = previous[name]
        new = current[name]

        fields = {
            "ipv4": "IPv4 address",
            "gateway": "Gateway",
            "dns": "DNS configuration",
            "speed": "Interface speed"
        }

        for field, label in fields.items():
            old_value = old.get(field)
            new_value = new.get(field)

            if old_value != new_value:
                changes.append({
                    "interface": name,
                    "type": "configuration_changed",
                    "message": (
                        f"{name}: {label} changed "
                        f"from {old_value} to {new_value}"
                    )
                })

    return changes
