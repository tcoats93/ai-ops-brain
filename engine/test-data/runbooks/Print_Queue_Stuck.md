# Runbook: Print Queue Stuck
 1. Open the queue on NW-PRT02 and look for a job stuck in Error or Deleting.
 2. Early check: if the stuck job came from the carrier label integration, note the job size; malformed label jobs are usually under 2 KB.
 3. Stop the Print Spooler service, delete the files in C:\Windows\System32\spool\PRINTERS, start the service.
 4. Confirm the queue drains and print a test label.
 5. Three or more stuck queues in a month: open a problem record (see TICK-2065, TICK-2066).

## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
