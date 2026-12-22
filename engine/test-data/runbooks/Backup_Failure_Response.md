# Runbook: Backup Failure Response (Veeam)
 1. Open the failed job in Veeam and read the first error line.
 2. Common causes: expired service credential, repository full, VSS writer failure on the source.
 3. Credential errors: follow Credential_Rotation.md.
 4. Repository full: check NW-BKP01 repository free space; remove expired restore points per retention policy.
 5. VSS errors: run `vssadmin list writers` on the source and restart the failed writer's service.
 6. Rerun the job. If it fails twice, escalate to the infrastructure lead.
 Target: no more than one missed nightly backup per server per month.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
