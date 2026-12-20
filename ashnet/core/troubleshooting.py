
def generate_troubleshooting_plan(findings):
    plan = []

    if not findings:
        return plan

    added_actions = set()

    for finding in findings:
        category = finding.get("category", "").lower()
        message = finding.get("message", "").lower()

        action = None
        reason = finding.get("recommendation", "Investigate the reported issue.")
        warning = None

        if category == "dns":
            action = "flush_dns_cache"
            reason = "Clear the Windows DNS cache and retry domain resolution."

        elif category == "network":
            if "interface" in message or "gateway" in message:
                action = "renew_dhcp_lease"
                reason = "Renew the network configuration received from the router."
                warning = "Connectivity may be interrupted briefly."

        elif category == "connectivity":
            if "gateway" in message or "local network" in message:
                action = "restart_network_adapter"
                reason = "Restart the affected network adapter."
                warning = "The network connection will disconnect temporarily."

        if action and action not in added_actions:
            plan.append({
                "action": action,
                "reason": reason,
                "warning": warning,
                "interface": finding.get("interface")
            })

            added_actions.add(action)

        plan.append({
            "action": "manual_investigation",
            "reason": reason,
            "warning": None,
            "interface": finding.get("interface"),
            "finding": finding
        })

    return plan
