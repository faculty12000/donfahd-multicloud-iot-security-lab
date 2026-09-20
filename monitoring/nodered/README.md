# Optional Node-RED flow

Start the `nodered` Compose profile after setup. Open **http://localhost:1880**, sign in as `admin` with the generated `NODERED_ADMIN_PASSWORD` from the ignored `.env` file. The UI is bound to host loopback and editor/admin API authentication is required. The generated `NODERED_CREDENTIAL_SECRET` protects any flow credentials. HTTP input nodes are disabled in this example. Plain HTTP is suitable only for this local loopback workflow; use HTTPS before permitting remote UI access.

The preloaded flow observes `devices/+/telemetry` over mTLS, checks the device/topic match and numeric values, evaluates demonstrative thresholds, and publishes normalized events to `security/alerts`. The separate `nodered` certificate can read telemetry and write alerts; it cannot publish device commands. Alerts are throttled to one per device every 30 seconds. Thresholds are illustrative rules, not validated security analytics.

The container entrypoint copies only the mounted Node-RED identity to a private temporary directory and drops root privileges before starting Node-RED. It does not need the CA signing key, gateway key, or any device key. This avoids making host private keys world-readable to accommodate the container UID.

The versioned flow is deliberately copied from the image on every container start. Editor changes work for that session; export them and update the versioned `flows.json`, then rebuild to preserve them across restarts. Keep secrets out of exported flows. `settings.js` fails closed when generated credentials are missing. The gateway remains operational when Node-RED is stopped.
