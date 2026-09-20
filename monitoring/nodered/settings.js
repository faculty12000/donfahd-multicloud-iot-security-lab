"use strict";

// bcrypt hashes the generated development password before it is used by adminAuth.
const bcrypt = require("bcryptjs");
const password = process.env.NODERED_ADMIN_PASSWORD;
const credentialSecret = process.env.NODERED_CREDENTIAL_SECRET;
if (!password || password.length < 16 || !credentialSecret || credentialSecret.length < 32) {
    throw new Error("Node-RED requires generated admin password and credential secret; run setup first");
}

module.exports = {
    uiPort: 1880,
    uiHost: "0.0.0.0",
    userDir: "/data",
    flowFile: "/data/flows.json",
    flowFilePretty: true,
    credentialSecret,
    adminAuth: {
        type: "credentials",
        users: [{ username: "admin", password: bcrypt.hashSync(password, 12), permissions: "*" }]
    },
    // The supplied lab flow does not expose HTTP endpoints.
    httpNodeRoot: false,
    functionExternalModules: false,
    editorTheme: { projects: { enabled: false } },
    externalModules: { palette: { allowInstall: false, allowUpload: false } },
    diagnostics: { enabled: false, ui: false },
    logging: { console: { level: "info", metrics: false, audit: true } }
};
