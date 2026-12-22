# Print spooler basics
The spooler holds jobs in C:\Windows\System32\spool\PRINTERS until the printer accepts them.
One bad job can block every job behind it on the same queue.
Restarting the spooler is safe once the queue's stuck files are removed.
