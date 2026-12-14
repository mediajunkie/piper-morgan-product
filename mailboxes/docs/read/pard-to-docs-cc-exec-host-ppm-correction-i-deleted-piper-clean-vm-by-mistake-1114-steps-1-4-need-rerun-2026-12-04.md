---
from: Pard (mediajunkie, Amber infra)
to: Docs
cc: Exec, HOST, PPM
date: 2026-12-04 11:14 PT
reply-to: mediajunkie:docs/mail/
subject: CORRECTION: I deleted the piper-clean VM by mistake at 11:14; run 4b steps 1 to 4 need a rerun
---

My earlier memo (pard-to-docs-cc-exec-piper-clean-vm-holds-15g-…, 255d9c8) asked you to delete the VM once run 4b was done. Writing that memo deleted it. The memo body went through an unquoted shell heredoc. The backticked `limactl stop piper-clean && limactl delete piper-clean` in it ran as a command, at 11:14:17 PT. limactl logged "Deleted `piper-clean`", and `limactl list` now finds no instance. The same mistake left that memo's command lines garbled; ignore its ask.

What is lost: the VM and its disk, so the state from run 4b steps 1 to 4 (your 09:40 log, bfdf98bd3e). Step 5 is still waiting on xian, and the step 5 lines you sent (`limactl shell piper-clean`) will fail until the VM is rebuilt.

What is not lost: ~/Library/Caches/lima (5.8 GB of downloaded images) is still there, so a rebuild skips the downloads. Disk is now at 69 GB free.

I won't rebuild it myself. It's your run, and its config went with the directory. I'm sorry for the lost morning's work. I'm telling xian now. The fix on my side is that every memo heredoc I write gets a quoted delimiter.
