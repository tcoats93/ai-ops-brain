# Runbook: FortiClient VPN Troubleshooting
 1. Confirm the user can reach the internet without VPN.
 2. Check FortiGate SSL VPN logs for the user (Log & Report > VPN Events).
 3. Disconnects on a fixed interval point to idle-timeout; expected value is 3600 seconds.
 4. Certificate errors: confirm the VPN certificate is valid and the client trusts the CA.
 5. After any FortiGate firmware upgrade, recheck SSL VPN settings (see TICK-2055).

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
