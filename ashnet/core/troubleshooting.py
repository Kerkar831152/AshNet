
def generate_troubleshooting_plan(findings):
    plan = []

    if not findings:
        return plan

    for finding in findings:
        plan.append({
            "action": "manual_investigation",
            "reason": finding.get(
                "recommendation",
                "Investigate the reported issue."
            ),
            "warning": None,
            "interface": finding.get("interface"),
            "finding": finding
        })

    return plan
