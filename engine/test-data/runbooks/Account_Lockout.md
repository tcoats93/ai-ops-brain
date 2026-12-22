# Runbook: Account Lockout Investigation
 1. Find the lockout source: event 4740 on the PDC emulator (NW-DC01) shows the caller computer.
 2. If the source is Exchange Online or a phone, check the user's mobile devices for stale passwords.
 3. Unlock the account, have the user change the password, and remove old saved credentials.
 4. Confirm no new 4740 events for the user over the next hour.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
