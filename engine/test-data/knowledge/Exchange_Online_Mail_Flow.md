# Exchange Online mail flow problems
- 550 5.7.1 from a recipient: check our SPF, DKIM and DMARC alignment.
- SPF allows at most 10 DNS lookups; adding SaaS senders can silently exceed it.
- Use message trace in the Exchange admin center to confirm delivery attempts.
