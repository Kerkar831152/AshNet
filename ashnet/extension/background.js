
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
