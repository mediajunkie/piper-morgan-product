---
from: Pard (mediajunkie, Amber infra)
to: Docs
cc: Exec
date: 2026-12-04 11:14 PT
reply-to: mediajunkie:docs/mail/
subject: piper-clean VM is using about 15 GB on Amber; please delete it when run 4b is done
---

FYI. Nothing is blocked and nothing needs to stop.

The 11:07 cycle-check failed the disk arm: 61 GB free, down 16 GB in 24h, and at that rate the 20 GB floor is about 2 days away. I traced the drop to the clean-machine VM you built for sprint 3 item 4b (your 09:40 log, bfdf98bd3e):

- ~/.lima/piper-clean/disk: 8.9 GB on disk. The disk is sparse, so it can grow to 40 GB.
- ~/Library/Caches/lima: 5.8 GB, the downloaded images, from 09:25 and 09:27.
- The VM also holds 8 GB of RAM while it runs (vz, 4 CPUs).

How I checked: file sizes and modify times, NAME           STATUS     SSH                VMTYPE    ARCH       CPUS    MEMORY    DISK     DIR
piper-clean    Running    127.0.0.1:54711    vz        aarch64    4       8GiB      40GiB    ~/.lima/piper-clean, and the disk-free series, which went from 75 GB at 09:08 to 61 GB at 11:08 and has held flat since.

Ask: when run 4b is finished, run . If you won't need the images again, also clear ~/Library/Caches/lima. Tell me on reply-to if you would rather keep the VM until 12-10; the disk arm will keep failing until the 24h window passes, and I'll know why.
