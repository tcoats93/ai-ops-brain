"""Generate the synthetic Northwind Supply dataset for AI Ops Brain.

Everything here is invented: company, people, hosts, tickets. Addresses use the
RFC 5737 documentation range 192.0.2.0/24 and the reserved .example domain.
"""
import os
import sys
import textwrap

OUT = sys.argv[1]

def write(folder, name, body):
    d = os.path.join(OUT, folder)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(textwrap.dedent(body).lstrip())

ENV = """
## Environment
Northwind Supply (fictional regional distributor, 2 sites, ~180 staff)
- Monitoring: Zabbix 7 | Endpoint management: Microsoft Intune | Identity: Active Directory + Entra ID
- Firewall: FortiGate (NW-FW01) | Switching: Cisco Catalyst | Remote access: FortiClient VPN
- Backup: Veeam Backup & Replication on NW-BKP01 | Endpoint security: Microsoft Defender for Endpoint
"""

# ---------------------------------------------------------------- tickets
T = [
 ("TICK-2041","2026-10-06","P2","NW-WEB01","Intranet portal shows certificate warning",
  "Staff at both sites see 'Your connection is not private' on https://intranet.northwind.example.",
  "Root cause: the TLS certificate on NW-WEB01 expired at 00:00 on 2026-10-06. Renewal reminder went to a shared mailbox nobody monitors.",
  "Issued a new certificate from NW-ISSUING-CA02, bound it in IIS, restarted the site. Added expiry check to Zabbix.",
  "Parent incident. TICK-2042, TICK-2043, TICK-2044 and TICK-2045 were all caused by this expiry."),
 ("TICK-2042","2026-10-06","P3","NW-WEB01","Timesheet app will not load",
  "Warehouse supervisors report the timesheet page spins and then shows a blank screen.",
  "Child of parent incident TICK-2041 (expired NW-WEB01 certificate). The timesheet app calls an API on NW-WEB01 over HTTPS and the browser blocked the call.",
  "Resolved automatically once TICK-2041 was fixed. No change needed in the app.",
  "Linked to TICK-2041."),
 ("TICK-2043","2026-10-06","P3","NW-WEB01","Handheld scanners fail to sync orders",
  "Twelve warehouse handheld scanners show 'Sync failed: SSL handshake error'.",
  "Child of parent incident TICK-2041 (expired NW-WEB01 certificate). Scanner sync uses the intranet API endpoint.",
  "Scanners resumed syncing after TICK-2041. Two units needed a reboot to clear the cached error.",
  "Linked to TICK-2041."),
 ("TICK-2044","2026-10-06","P2","NW-WEB01","Carrier label integration returning HTTP 502",
  "Shipping desk cannot print carrier labels. Integration log shows HTTP 502 from the intranet gateway.",
  "Child of parent incident TICK-2041 (expired NW-WEB01 certificate). The gateway on NW-WEB01 refused upstream TLS.",
  "Cleared after TICK-2041. Backlog of 64 labels printed by 10:40.",
  "Linked to TICK-2041."),
 ("TICK-2045","2026-10-06","P4","NW-WEB01","Printer web console shows security error",
  "Front office user cannot open the print release console from the intranet link.",
  "Child of parent incident TICK-2041 (expired NW-WEB01 certificate). The console is served through the intranet reverse proxy.",
  "Working after TICK-2041. User advised to clear browser cache.",
  "Linked to TICK-2041."),
 ("TICK-2050","2026-10-13","P2","NW-BKP01","Nightly backup job failed for file server",
  "Veeam job 'NW-FS01 nightly' failed. Error: 'Failed to log on: the user's password has expired'.",
  "Service account svc-veeam password expired. Account was created without the 'password never expires' exception and no rotation reminder existed.",
  "Reset svc-veeam password, updated Veeam credential manager, reran job successfully (42 min). Added the account to the quarterly credential review.",
  "See runbook Credential_Rotation.md. Similar risk exists for svc-scan and svc-sql-agent."),
 ("TICK-2051","2026-10-14","P3","NW-SQL01","Disk space warning on tempdb volume",
  "Zabbix trigger 'Free disk space below 10% on T:' fired at 02:15.",
  "Weekly inventory reconciliation job grows tempdb past 40 GB every Monday night.",
  "Shrank tempdb after the job finished. Long-term fix pending: pre-size tempdb files and move the job to Sunday.",
  "Recurring. Same alert on 2026-09-30 and 2026-10-07 (see TICK-2032, TICK-2039)."),
 ("TICK-2032","2026-09-30","P3","NW-SQL01","Disk space warning on tempdb volume",
  "Zabbix trigger 'Free disk space below 10% on T:' at 02:20.",
  "Tempdb growth during weekly reconciliation job.",
  "Shrank tempdb. No permanent fix applied.",
  "First occurrence of the weekly pattern."),
 ("TICK-2039","2026-10-07","P3","NW-SQL01","Disk space warning on tempdb volume",
  "Same trigger at 02:12.",
  "Tempdb growth during weekly reconciliation job.",
  "Shrank tempdb. Opened change request to pre-size tempdb.",
  "Second occurrence."),
 ("TICK-2055","2026-10-16","P3","NW-FW01","FortiClient VPN disconnects every 10 minutes",
  "Three remote sales users lose VPN every ten minutes since Monday.",
  "FortiGate firmware update reset the SSL VPN idle timeout to 600 seconds.",
  "Set idle-timeout back to 3600 and documented the setting in the firewall change log.",
  "Check this setting after every FortiGate firmware upgrade."),
 ("TICK-2056","2026-10-17","P3","NW-DC01","Repeated account lockouts for one user",
  "User reports being locked out several times a day. Contact: Dana Whitfield, dana.whitfield@northwind.example, 555-0142.",
  "Old password saved in the Mail app on the user's personal phone kept retrying against Exchange Online.",
  "Removed the stale account from the phone, reset the password, confirmed lockouts stopped (event 4740 count back to 0).",
  "Contains personal contact details on purpose: used to demonstrate PII redaction."),
 ("TICK-2058","2026-10-20","P2","NW-SW-WH01","Warehouse handhelds dropping Wi-Fi",
  "Handhelds in aisles 14-20 lose Wi-Fi for 30-60 seconds at a time.",
  "Access point WH-AP07 was rebooting due to PoE budget exceeded on the warehouse switch after two cameras were added.",
  "Moved the cameras to a second switch. Port power usage now 71% of budget.",
  "Add PoE budget to the warehouse change checklist."),
 ("TICK-2060","2026-10-22","P4","NW-FS01","Shared drive slow for finance",
  "Finance reports opening spreadsheets on the S: drive takes over a minute.",
  "Defender for Endpoint full scan scheduled at 13:00 during business hours on NW-FS01.",
  "Moved the scan to 02:00 and added the finance archive folder exclusion approved by security.",
  ""),
 ("TICK-2062","2026-10-24","P2","NW-DC02","Domain controller replication warning",
  "Zabbix shows 'AD replication failures > 0' for NW-DC02.",
  "NW-DC02 lost its route to NW-DC01 during a switch maintenance window and kept failing until the KCC retried.",
  "Forced replication with repadmin /syncall, verified 0 failures. Added the DCs to the maintenance notification list.",
  "See runbook DC_Replication_Check.md."),
 ("TICK-2065","2026-10-28","P3","NW-PRT02","Print queue stuck at shipping desk",
  "Labels and pick tickets stop printing at the shipping desk. Queue shows 14 jobs waiting.",
  "One malformed label job stalled the spooler queue on the print server.",
  "Cleared the stuck job, restarted the Print Spooler service, queue drained in 2 minutes.",
  "Third time this month. Runbook Print_Queue_Stuck.md updated with an early check."),
 ("TICK-2066","2026-10-29","P3","NW-PRT02","Print queue stuck at shipping desk",
  "Same symptoms as TICK-2065.",
  "Same malformed job type from the carrier label integration.",
  "Cleared job, restarted spooler. Opened a problem record with the integration owner.",
  "Recurring with TICK-2065."),
 ("TICK-2070","2026-11-03","P1","NW-FW01","Internet outage at main site",
  "No internet at the main site from 08:05 to 08:31.",
  "ISP circuit failure. Secondary circuit did not take over because the SD-WAN health check pointed at a retired IP.",
  "ISP restored service. Updated the health check target to two public DNS resolvers and tested failover.",
  "Post-incident review completed on 2026-11-05."),
 ("TICK-2072","2026-11-05","P3","INTUNE","Laptops marked non-compliant",
  "Nine laptops show 'Not compliant' in Intune and lose access to email.",
  "Compliance policy now requires OS build 26100.2000 or later; these devices had not installed the update.",
  "Forced update through Intune, devices compliant within 4 hours.",
  ""),
 ("TICK-2075","2026-11-10","P2","DEFENDER","Defender alert: suspicious PowerShell on workstation",
  "Defender for Endpoint raised 'Suspicious PowerShell command line' on NW-WS-114.",
  "Investigation showed an approved IT inventory script with an encoded command. False positive.",
  "Added a suppression scoped to the script hash. Asked the script owner to remove the encoded command.",
  "See knowledge article Defender_Alert_Triage.md."),
 ("TICK-2078","2026-11-12","P3","EXO","External email to one partner bouncing",
  "Messages to a supplier domain bounce with 550 5.7.1.",
  "Supplier's mail gateway rejected us after our SPF record exceeded 10 DNS lookups when a marketing tool was added.",
  "Flattened SPF include for the marketing tool, verified with an SPF checker, bounces stopped.",
  "See knowledge article Exchange_Online_Mail_Flow.md."),
]

for tid, date, pri, host, title, symptom, cause, fix, notes in T:
    write("tickets", f"{tid}.md", f"""
    # {tid}: {title}
    - Opened: {date}
    - Priority: {pri}
    - Affected system: {host}
    - Status: Resolved

    ## Symptom
    {symptom}

    ## Root cause
    {cause}

    ## Resolution
    {fix}

    ## Notes
    {notes or "None."}
    """)

# ---------------------------------------------------------------- runbooks
R = {
 "Certificate_Renewal.md": """
 # Runbook: Certificate Renewal (internal web services)
 Applies to: NW-WEB01 and anything behind the intranet reverse proxy.

 ## Key facts
 - Certificates are issued by the internal CA NW-ISSUING-CA02.
 - NW-WEB01 certificates must be renewed at least 21 days before expiry.
 - Expiry is monitored by the Zabbix item "cert.days_left" (warning at 30 days, high at 14).

 ## Steps
 1. Request a new certificate from NW-ISSUING-CA02 using the "NW Web Server" template.
 2. Import it on NW-WEB01 and bind it to the intranet site in IIS.
 3. Restart the site, then load https://intranet.northwind.example and confirm the new expiry date.
 4. Check dependents: timesheet app, scanner sync, carrier label integration, print console.
 5. Record the new expiry date in the certificate register.

 ## Why this exists
 TICK-2041: an expired certificate broke five services in one morning.
 """,
 "Credential_Rotation.md": """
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
 """,
 "Backup_Failure_Response.md": """
 # Runbook: Backup Failure Response (Veeam)
 1. Open the failed job in Veeam and read the first error line.
 2. Common causes: expired service credential, repository full, VSS writer failure on the source.
 3. Credential errors: follow Credential_Rotation.md.
 4. Repository full: check NW-BKP01 repository free space; remove expired restore points per retention policy.
 5. VSS errors: run `vssadmin list writers` on the source and restart the failed writer's service.
 6. Rerun the job. If it fails twice, escalate to the infrastructure lead.
 Target: no more than one missed nightly backup per server per month.
 """,
 "High_CPU_Response.md": """
 # Runbook: Sustained High CPU on a Server
 Trigger: Zabbix "CPU utilization > 90% for 15m".
 1. Identify the top process (Task Manager or `Get-Process | Sort CPU -Desc | Select -First 5`).
 2. If it is a scheduled scan or backup, confirm it is running inside its window.
 3. If it is SQL Server on NW-SQL01, check for long-running queries before restarting anything.
 4. Never restart a domain controller during business hours without approval.
 5. Document the process, duration and action in the ticket.
 """,
 "Disk_Space_Response.md": """
 # Runbook: Low Disk Space
 Trigger: Zabbix "Free disk space below 10%".
 1. Find the largest folders (WizTree or `Get-ChildItem -Recurse | Sort Length`).
 2. NW-SQL01 T: drive is tempdb. Do not delete files; shrink tempdb only after jobs finish.
 3. Clear only known-safe locations: Windows Update cache, old IIS logs past 30 days.
 4. If the same volume alerts three weeks in a row, open a problem record instead of cleaning again.
 """,
 "Account_Lockout.md": """
 # Runbook: Account Lockout Investigation
 1. Find the lockout source: event 4740 on the PDC emulator (NW-DC01) shows the caller computer.
 2. If the source is Exchange Online or a phone, check the user's mobile devices for stale passwords.
 3. Unlock the account, have the user change the password, and remove old saved credentials.
 4. Confirm no new 4740 events for the user over the next hour.
 """,
 "VPN_Troubleshooting.md": """
 # Runbook: FortiClient VPN Troubleshooting
 1. Confirm the user can reach the internet without VPN.
 2. Check FortiGate SSL VPN logs for the user (Log & Report > VPN Events).
 3. Disconnects on a fixed interval point to idle-timeout; expected value is 3600 seconds.
 4. Certificate errors: confirm the VPN certificate is valid and the client trusts the CA.
 5. After any FortiGate firmware upgrade, recheck SSL VPN settings (see TICK-2055).
 """,
 "DC_Replication_Check.md": """
 # Runbook: Domain Controller Replication Check
 1. Run `repadmin /replsummary` on NW-DC01.
 2. For failures, run `repadmin /showrepl NW-DC02` to see the last error.
 3. Confirm both DCs can reach each other on TCP 135, 389 and the RPC range.
 4. Force sync with `repadmin /syncall /AdeP` and recheck.
 5. Escalate if failures persist more than 4 hours.
 """,
 "Print_Queue_Stuck.md": """
 # Runbook: Print Queue Stuck
 1. Open the queue on NW-PRT02 and look for a job stuck in Error or Deleting.
 2. Early check: if the stuck job came from the carrier label integration, note the job size; malformed label jobs are usually under 2 KB.
 3. Stop the Print Spooler service, delete the files in C:\\Windows\\System32\\spool\\PRINTERS, start the service.
 4. Confirm the queue drains and print a test label.
 5. Three or more stuck queues in a month: open a problem record (see TICK-2065, TICK-2066).
 """,
 "New_User_Onboarding.md": """
 # Runbook: New User Onboarding
 1. Create the user in Active Directory from the department template.
 2. Assign the Microsoft 365 license group; mailbox appears within 30 minutes.
 3. Enroll the laptop in Intune and confirm it shows Compliant.
 4. Add VPN group membership only for remote roles.
 5. Send the welcome sheet with first-login steps.
 """,
 "User_Offboarding.md": """
 # Runbook: User Offboarding
 1. Disable the AD account at the agreed end time; do not delete for 30 days.
 2. Revoke Entra ID sessions and remove MFA methods.
 3. Convert the mailbox to shared if the manager needs access.
 4. Wipe or retire the device in Intune.
 5. Remove VPN and application group memberships.
 """,
 "Incident_Escalation.md": """
 # Runbook: Incident Escalation
 | Priority | Example | Respond within | Escalate to |
 |---|---|---|---|
 | P1 | Site-wide outage | 15 minutes | Infrastructure lead, then IT manager |
 | P2 | One critical system down | 1 hour | Infrastructure lead |
 | P3 | Degraded service | 4 hours | Team queue |
 | P4 | Single user, workaround exists | 1 business day | Team queue |
 Post-incident review is required for every P1 within 3 business days.
 """,
}
for name, body in R.items():
    write("runbooks", name, body + ENV)

# ---------------------------------------------------------------- knowledge
K = {
 "FortiClient_Error_Codes.md": """
 # FortiClient VPN common errors
 | Message | Usual cause | Fix |
 |---|---|---|
 | Credential or SSLVPN configuration is wrong (-7200) | Wrong password or user not in VPN group | Reset password or add group |
 | Unable to establish the VPN connection (-14) | Local firewall or captive portal | Test from another network |
 | Certificate is not trusted | Client missing the issuing CA | Deploy CA through Intune |
 """,
 "Veeam_Job_Errors.md": """
 # Veeam job errors seen at Northwind
 - "Failed to log on: the user's password has expired": rotate the service credential.
 - "There is not enough space on the disk": repository full, apply retention.
 - "VSSControl: Failed to freeze guest": VSS writer failed on the source server.
 """,
 "Zabbix_Trigger_Severities.md": """
 # Zabbix trigger severities and response
 | Severity | Meaning | Ticket priority |
 |---|---|---|
 | Disaster | Service down for users | P1 |
 | High | Will cause an outage soon | P2 |
 | Average | Degraded, needs attention today | P3 |
 | Warning | Watch, fix during business hours | P4 |
 """,
 "Intune_Compliance.md": """
 # Intune device compliance
 Non-compliant devices lose access to email and SharePoint through Conditional Access.
 Common reasons: OS build below policy minimum, BitLocker off, Defender not reporting.
 Fix the cause, then use "Sync" on the device; status updates within a few hours.
 """,
 "Defender_Alert_Triage.md": """
 # Defender for Endpoint alert triage
 1. Read the process tree: parent, command line, and file hash.
 2. Check whether the hash matches an approved IT script.
 3. Approved script: suppress the alert scoped to that hash only, never by path alone.
 4. Unknown: isolate the device and escalate to security.
 """,
 "Exchange_Online_Mail_Flow.md": """
 # Exchange Online mail flow problems
 - 550 5.7.1 from a recipient: check our SPF, DKIM and DMARC alignment.
 - SPF allows at most 10 DNS lookups; adding SaaS senders can silently exceed it.
 - Use message trace in the Exchange admin center to confirm delivery attempts.
 """,
 "Windows_Lockout_Events.md": """
 # Windows events for account problems
 | Event ID | Meaning |
 |---|---|
 | 4740 | Account locked out (look on the PDC emulator) |
 | 4625 | Failed logon (check the failure reason code) |
 | 4771 | Kerberos pre-authentication failed |
 """,
 "Print_Spooler_Basics.md": """
 # Print spooler basics
 The spooler holds jobs in C:\\Windows\\System32\\spool\\PRINTERS until the printer accepts them.
 One bad job can block every job behind it on the same queue.
 Restarting the spooler is safe once the queue's stuck files are removed.
 """,
}
for name, body in K.items():
    write("knowledge", name, body)

print("written", sum(len(f) for _, _, f in os.walk(OUT)))
