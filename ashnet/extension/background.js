
const NATIVE_HOST_NAME = "com.ashnet.native_host";

const notifiedFindings = new Map();
const NOTIFICATION_COOLDOWN = 5 * 60 * 1000;

async function isMonitoringEnabled() {
    const result = await chrome.storage.local.get("monitoringEnabled");
    return result.monitoringEnabled === true;
}

async function showDiagnosticNotifications(findings) {
    if (!Array.isArray(findings)) {
        console.warn("AshNet: No findings array received.");
        return;
    }

    console.log("AshNet: Diagnostic findings:", findings);

    const importantFindings = findings.filter(finding => {
        const severity = String(finding.severity || "").toLowerCase();
        return severity === "critical" || severity === "warning";
    });

    console.log(
        `AshNet: ${importantFindings.length} important finding(s) detected.`
    );

    for (const finding of importantFindings) {
        const severity = String(finding.severity || "warning").toUpperCase();
        const message = finding.message || "A network issue was detected.";
        const recommendation =
            finding.recommendation || "Run AshNet diagnostics to investigate.";

        const key = `${severity}:${finding.category || "network"}:${message}`;
        const now = Date.now();
        const previousNotification = notifiedFindings.get(key);

        if (
            previousNotification &&
            now - previousNotification < NOTIFICATION_COOLDOWN
        ) {
            console.log("AshNet: Duplicate notification suppressed:", message);
            continue;
        }

        const notificationId = `ashnet-${now}-${Math.random()}`;

        try {
            await chrome.notifications.create(notificationId, {
                type: "basic",
                iconUrl: chrome.runtime.getURL("notification.png"),
                title: `AshNet: ${severity} network issue`,
                message: `${message}\nRecommendation: ${recommendation}`,
                priority: severity === "CRITICAL" ? 2 : 1
            });

            notifiedFindings.set(key, now);
            console.log("AshNet: Notification displayed:", message);

        } catch (error) {
            console.error("AshNet: Notification failed:", error);
        }
    }

    for (const [key, timestamp] of notifiedFindings.entries()) {
        if (Date.now() - timestamp > NOTIFICATION_COOLDOWN) {
            notifiedFindings.delete(key);
        }
    }
}

async function sendWebsiteToPython(websiteInfo) {
    try {
        console.log(
            "AshNet: Sending website to Native Host:",
            websiteInfo.hostname
        );

        const response = await chrome.runtime.sendNativeMessage(
            NATIVE_HOST_NAME,
            {
                type: "website_detected",
                hostname: websiteInfo.hostname,
                protocol: websiteInfo.protocol,
                tabId: websiteInfo.tabId
            }
        );

        console.log("AshNet: Native Host response received:", response);

        if (!response || !response.success) {
            console.error("AshNet: Diagnostic request failed:", response);
            return;
        }

        await showDiagnosticNotifications(response.findings);

    } catch (error) {
        console.error("AshNet: Native Messaging error:", error);
    }
}

async function detectWebsite(tab, newUrl = null) {
    if (!(await isMonitoringEnabled())) {
        return;
    }

    if (!tab || tab.id === undefined) {
        return;
    }

    const url = newUrl || tab.url;

    if (!url) {
        return;
    }

    try {
        const website = new URL(url);

        if (
            website.protocol !== "http:" &&
            website.protocol !== "https:"
        ) {
            return;
        }

        const websiteInfo = {
            hostname: website.hostname,
            protocol: website.protocol,
            tabId: tab.id
        };

        console.log("AshNet: Website detected:", websiteInfo);

        await chrome.storage.local.set({
            activeWebsite: websiteInfo
        });

        await sendWebsiteToPython(websiteInfo);

    } catch (error) {
        console.error("AshNet: Website detection failed:", error);
    }
}

async function detectActiveTab() {
    try {
        const tabs = await chrome.tabs.query({
            active: true,
            lastFocusedWindow: true
        });

        if (tabs.length > 0) {
            await detectWebsite(tabs[0]);
        }

    } catch (error) {
        console.error("AshNet: Could not detect active tab:", error);
    }
}

chrome.tabs.onActivated.addListener(async activeInfo => {
    try {
        const tab = await chrome.tabs.get(activeInfo.tabId);
        await detectWebsite(tab);
    } catch (error) {
        console.error("AshNet: Tab detection failed:", error);
    }
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
    if (changeInfo.url) {
        detectWebsite(tab, changeInfo.url);
    }
});

chrome.runtime.onStartup.addListener(detectActiveTab);

chrome.runtime.onInstalled.addListener(async () => {
    const result = await chrome.storage.local.get("monitoringEnabled");

    if (result.monitoringEnabled === undefined) {
        await chrome.storage.local.set({
            monitoringEnabled: false
        });
    }

    console.log("AshNet: Extension installed or updated.");
});

chrome.runtime.onMessage.addListener(message => {
    if (message.action === "DETECT_ACTIVE_TAB") {
        detectActiveTab();
    }
});

console.log("AshNet: Background service worker loaded.");
