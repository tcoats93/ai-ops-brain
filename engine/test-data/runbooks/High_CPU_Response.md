# Runbook: Sustained High CPU on a Server
 Trigger: Zabbix "CPU utilization > 90% for 15m".
 1. Identify the top process (Task Manager or `Get-Process | Sort CPU -Desc | Select -First 5`).
 2. If it is a scheduled scan or backup, confirm it is running inside its window.
 3. If it is SQL Server on NW-SQL01, check for long-running queries before restarting anything.
 4. Never restart a domain controller during business hours without approval.
 5. Document the process, duration and action in the ticket.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
