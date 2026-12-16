
const NATIVE_HOST_NAME = "com.ashnet.native_host";


let lastDiagnosedHostname = null;

async function sendWebsiteToPython(websiteInfo) {
    try {
        if (websiteInfo.hostname === lastDiagnosedHostname) {
            console.log(
                "AshNet: Hostname unchanged. Skipping repeated diagnostics."
            );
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

        console.log("Website information:", websiteInfo);

        await sendWebsiteToPython(websiteInfo);

    } catch (error) {
        console.error("Could not detect website:", error);
    }
}


// Detect when the user switches tabs.

chrome.tabs.onActivated.addListener(async (activeInfo) => {
    try {
        const tab = await chrome.tabs.get(activeInfo.tabId);
        await detectWebsite(tab);

    } catch (error) {
        console.error("Could not access active tab:", error);
    }
});


// Detect navigation within the same tab.

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
    if (changeInfo.url) {
        detectWebsite(tab, changeInfo.url);
    }
});


// Detect the active website when the browser starts.

chrome.runtime.onStartup.addListener(async () => {
    try {
        const tabs = await chrome.tabs.query({
            active: true,
            lastFocusedWindow: true
        });

        if (tabs.length > 0) {
            await detectWebsite(tabs[0]);
        }

    } catch (error) {
        console.error("Could not detect startup website:", error);
    }
});


// Detect the active website when AshNet is installed or updated.

chrome.runtime.onInstalled.addListener(async () => {
    try {
        const tabs = await chrome.tabs.query({
            active: true,
            lastFocusedWindow: true
        });

        if (tabs.length > 0) {
            await detectWebsite(tabs[0]);
        }

    } catch (error) {
        console.error("Could not detect initial website:", error);
    }
});
