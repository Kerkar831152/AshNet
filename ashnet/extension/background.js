
const NATIVE_HOST_NAME = "com.ashnet.native_host";

let lastDiagnosedHostname = null;

async function isMonitoringEnabled() {
    const result = await chrome.storage.local.get("monitoringEnabled");
    return result.monitoringEnabled === true;
}

async function sendWebsiteToPython(websiteInfo) {
    try {
        if (websiteInfo.hostname === lastDiagnosedHostname) {
            return;
        }

        const response = await chrome.runtime.sendNativeMessage(
            NATIVE_HOST_NAME,
            {
                type: "website_detected",
                hostname: websiteInfo.hostname,
                protocol: websiteInfo.protocol,
                tabId: websiteInfo.tabId
            }
        );

        if (response && response.success) {
            lastDiagnosedHostname = websiteInfo.hostname;
        }

        console.log("AshNet Python response:", response);

    } catch (error) {
        console.error("Could not communicate with AshNet:", error);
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

        await chrome.storage.local.set({
            activeWebsite: websiteInfo
        });

        await sendWebsiteToPython(websiteInfo);

    } catch (error) {
        console.error("Could not detect website:", error);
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
        console.error("Could not detect active website:", error);
    }
}

chrome.tabs.onActivated.addListener(async (activeInfo) => {
    try {
        const tab = await chrome.tabs.get(activeInfo.tabId);
        await detectWebsite(tab);
    } catch (error) {
        console.error("Could not access active tab:", error);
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

    await detectActiveTab();
});

chrome.runtime.onMessage.addListener((message) => {
    if (message.action === "DETECT_ACTIVE_TAB") {
        detectActiveTab();
    }
});
