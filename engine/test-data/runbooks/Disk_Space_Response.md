# Runbook: Low Disk Space
 Trigger: Zabbix "Free disk space below 10%".
 1. Find the largest folders (WizTree or `Get-ChildItem -Recurse | Sort Length`).
 2. NW-SQL01 T: drive is tempdb. Do not delete files; shrink tempdb only after jobs finish.
 3. Clear only known-safe locations: Windows Update cache, old IIS logs past 30 days.
 4. If the same volume alerts three weeks in a row, open a problem record instead of cleaning again.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
