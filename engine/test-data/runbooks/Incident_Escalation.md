# Runbook: Incident Escalation
 | Priority | Example | Respond within | Escalate to |
 |---|---|---|---|
 | P1 | Site-wide outage | 15 minutes | Infrastructure lead, then IT manager |
 | P2 | One critical system down | 1 hour | Infrastructure lead |
 | P3 | Degraded service | 4 hours | Team queue |
 | P4 | Single user, workaround exists | 1 business day | Team queue |
 Post-incident review is required for every P1 within 3 business days.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
