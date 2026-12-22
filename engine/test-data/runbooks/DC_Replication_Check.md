# Runbook: Domain Controller Replication Check
 1. Run `repadmin /replsummary` on NW-DC01.
 2. For failures, run `repadmin /showrepl NW-DC02` to see the last error.
 3. Confirm both DCs can reach each other on TCP 135, 389 and the RPC range.
 4. Force sync with `repadmin /syncall /AdeP` and recheck.
 5. Escalate if failures persist more than 4 hours.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
