# Runbook: User Offboarding
 1. Disable the AD account at the agreed end time; do not delete for 30 days.
 2. Revoke Entra ID sessions and remove MFA methods.
 3. Convert the mailbox to shared if the manager needs access.
 4. Wipe or retire the device in Intune.
 5. Remove VPN and application group memberships.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
