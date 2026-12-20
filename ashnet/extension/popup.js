const status = document.getElementById("status");
const toggle = document.getElementById("toggle");

async function updatePopup() {
    const result = await chrome.storage.local.get("monitoringEnabled");
    const enabled = result.monitoringEnabled === true;

    status.textContent = enabled
        ? "Website monitoring is ON"
        : "Website monitoring is OFF";

    toggle.textContent = enabled ? "Turn OFF" : "Turn ON";
    toggle.className = enabled ? "on" : "off";
}

toggle.addEventListener("click", async () => {
    const result = await chrome.storage.local.get("monitoringEnabled");
    const enabled = result.monitoringEnabled === true;

    await chrome.storage.local.set({
        monitoringEnabled: !enabled
    });

    if (!enabled) {
        chrome.runtime.sendMessage({
            action: "DETECT_ACTIVE_TAB"
        });
    }

    await updatePopup();
});

updatePopup();
