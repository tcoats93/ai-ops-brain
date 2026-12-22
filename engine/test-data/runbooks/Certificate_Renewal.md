# Runbook: Certificate Renewal (internal web services)
 Applies to: NW-WEB01 and anything behind the intranet reverse proxy.

 ## Key facts
 - Certificates are issued by the internal CA NW-ISSUING-CA02.
 - NW-WEB01 certificates must be renewed at least 21 days before expiry.
 - Expiry is monitored by the Zabbix item "cert.days_left" (warning at 30 days, high at 14).

 ## Steps
 1. Request a new certificate from NW-ISSUING-CA02 using the "NW Web Server" template.
 2. Import it on NW-WEB01 and bind it to the intranet site in IIS.
 3. Restart the site, then load https://intranet.northwind.example and confirm the new expiry date.
 4. Check dependents: timesheet app, scanner sync, carrier label integration, print console.
 5. Record the new expiry date in the certificate register.

 ## Why this exists
 TICK-2041: an expired certificate broke five services in one morning.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
