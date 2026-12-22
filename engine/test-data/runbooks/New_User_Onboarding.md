# Runbook: New User Onboarding
 1. Create the user in Active Directory from the department template.
 2. Assign the Microsoft 365 license group; mailbox appears within 30 minutes.
 3. Enroll the laptop in Intune and confirm it shows Compliant.
 4. Add VPN group membership only for remote roles.
 5. Send the welcome sheet with first-login steps.

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
