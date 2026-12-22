# Runbook: Service Account Credential Rotation
 ## Accounts in scope
 | Account | Used by | Rotation |
 |---|---|---|
 | svc-veeam | Veeam jobs on NW-BKP01 | every 180 days |
 | svc-scan | Scan-to-folder on copiers | every 180 days |
 | svc-sql-agent | SQL Agent on NW-SQL01 | every 180 days |

 ## Steps
 1. Generate a new password in the password vault.
 2. Update the account in Active Directory.
 3. Update every consumer listed above before the old password expires.
 4. Run one job per consumer and confirm success.
 5. Log the rotation date. Zabbix alerts 14 days before the next one.

 Lesson from TICK-2050: an expired svc-veeam password silently stopped backups.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
