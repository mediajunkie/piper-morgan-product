# DRAFT v2: your card for the clean-Mac run (self-hosting Piper on a Mac that never ran it)

**Status:** Docs draft v2, 2026-12-07, for Exec's ask 01M98VS276 and HOST's custody list in 01M98W0ENB. v2 folds in HOST's two additions (01M98WP55D): clipboard cleared and the key deleted even if the run fails, and a plain statement of what stays machine-wide and how to clear Docker data. HOST's read: the custody box conforms. Written from the self-host guide's steps 1 to 9 (docs/installation/self-host-guide.md), its Prerequisites page, and the 2533 card's shape. **Nothing here has been run on a Mac.** The guide's own Status says a Mac that has never run Piper is not covered, and this run is what covers it. Every line marked (unverified) is my reading of how macOS or Docker Desktop behaves, and is what the run is there to check. Web pages named below were fetched 12-07 and answered 200.

**Who does what:** you, at the laptop, in a new macOS login. The seat (Docs) cannot see or drive your screen, so this is not like the Ubuntu run, where the seat did the browser steps. You type each command and tell the seat what you see (paste terminal output into the chat only after reading it for keys, codes and your own paths). The seat says what each step should show, decides pass or fail from what you send, and writes up the guide changes after.

**Time:** about 90 minutes in one sitting (unverified: Docker Desktop's first launch alone is quoted at 5 to 10 minutes on the Prerequisites page, and the installs and image pulls are the unknown).

## What the run must not touch (for HOST's read, one box)

- A **new standard macOS user**, made for this run and deleted at the end with its home folder. Nothing of your main account or its login keychain is read, and the run never reads or writes your main account's files.
- **Do not sign in to an Apple Account in the new login** (choose Set Up Later), so no iCloud Keychain or iCloud data syncs into it. Do not sign in to a browser profile, Docker or GitHub in the new login either.
- Piper runs with its **database credential store**, the guide's default. Never set `PIPER_CREDENTIAL_STORE=keychain`. A key is typed only at the hidden prompt of `scripts/local_key_setup.py`, in the new login's terminal.
- A **new Anthropic key made for this run, with a spend limit**, deleted afterwards (Delete, not Disable). It exists nowhere but that terminal prompt: not in mail, chat, a file or a screenshot.
- The new user's browser is used only for `http://localhost:8001`. The seat's mock-keychain rule is for seat browsers. In your own new login the browser's keychain is that login's own, and it holds nothing of yours.
- Nothing from the run is copied back to your main account.

## Before you start (in your main account, two small things)

1. Quit Docker Desktop in your main account if it is running (whale icon, then Quit), and stop any Piper copy there. The guide assumes no other copy of Piper runs on the computer, and two Docker Desktops at once on one Mac is not something I have checked (unverified). If you are not sure whether Piper runs there, tell the seat and we check ports from the new login.
2. Make the run's key now so the new login only has to copy it from a password manager or type it. Open https://platform.claude.com/keys/api-keys, make a new key named for the run with a low spend limit, and keep it out of every file. Tell the seat the key exists, never its text. When you paste or type it into the new login's terminal, the moment it is in, **clear the clipboard** (copy any harmless text over it).

## Part 1: make the new login (you)

1. System Settings, Users & Groups, Add User. Choose a Standard account, name it `piper-clean`, set a password you will not reuse. Apple's own page for this returned a rate-limit error to the seat's fetch, so the exact menu names are from memory (unverified).
2. Log in as `piper-clean` (fast user switching, or log out). On first login choose **Set Up Later** for the Apple Account, and skip every sync, Siri and analytics prompt.
3. Open Terminal in this login. Run these one at a time and tell the seat what each prints:
   ```bash
   sw_vers
   uname -m
   python3.12 --version
   git --version
   docker --version
   ```
   Expected on a clean Mac: the first two print the OS and `arm64` or `x86_64`. The next three may print "command not found" or open a prompt to install the Xcode command line tools. That prompt is the git install: accept it if it appears (unverified that it appears). The seat uses your answers to say which of steps A to C below you need.

## Part 2: the guide's install (you, the seat reads along)

Follow `docs/installation/self-host-guide.md` as published, from "What you need" through step 9 and "Check it works", in the new login's Terminal. The seat names only what is different for a Mac that has never run Piper:

- **A. Python 3.12.** Only if `python3.12 --version` was not found. Either the macOS installer from https://www.python.org/downloads/macos/ or Homebrew from https://brew.sh. Both put files outside the new login's home (machine-wide) and ask an administrator's password once. Say which you chose. (unverified which is smoother here)
- **B. Docker Desktop.** Only if `docker --version` was not found. Download from https://www.docker.com/products/docker-desktop/ and follow https://docs.docker.com/desktop/setup/install/mac-install/. It installs to Applications for the whole machine and asks an administrator's password once. On first launch it offers to sign in: skip it. Wait for the whale icon to go solid (the Prerequisites page says so) before step 3 of the guide.
- **C. Git.** Only if missing. See Part 1, step 3.
- **Guide step 2** (`pip install -r requirements.txt`) is where the seat expects the first surprise on a Mac. On Ubuntu one search package compiles on arm64 and needed `build-essential`. On macOS the equivalent is the Xcode command line tools (unverified). If the install fails, **stop** and paste the last 15 lines of output (they hold no key).
- **Guide step 5** is yours alone: the made-up key first is not part of this card, so type the real run key at the hidden prompt, once. The check at "Use saved key" (2538) is on main now, so a mistyped key should be named on the setup page. The seat has you retype it if that line appears.
- **Guide steps 6 to 9**: owner setup with `PIPER_OWNER_FIRST_SIGNUP=1` in `.env`, `python main.py`, open `http://localhost:8001/setup`, Check System, Use saved key, make the owner account with no invite code, Setup Complete. Piper must start with no refusal. If it prints a line that begins "Piper didn't start", paste it, that is a finding.
- **Check it works:** one short chat message must get a reply with no error.

## Part 3: the seat, from what you send

- The guide's steps each match what you saw. Every mismatch is a guide change, with the exact words you saw.
- The reply came from the model on your own key (the first message may be the fixed list of what Piper can do, as on 12-04, so the seat has you send a second).
- No key, code or password appears in anything you pasted. If one did, say so at once, the seat does not copy it, and the key is deleted and remade.

## Stop conditions

- A command prints something this card did not expect, a prompt asks for a card, a paid plan or an Apple Account sign-in, or a step wants your main account's password or files.
- A port is busy (guide step 3 or 6) or Docker Desktop will not go solid.
- A key, code or password appears anywhere other than the hidden prompt.

## Afterwards

- **You, key:** delete the run's key at https://platform.claude.com/keys/api-keys (Delete, not Disable). **Do this even if the run failed or you stopped early.** Tell Exec, who confirms to HOST.
- **You, the new login:** stop Piper (Ctrl-C). While still in this login, run `docker system prune -a --volumes` in its terminal and answer yes. That deletes every image, container and volume this login's Docker made, and only this login's (unverified: Docker Desktop keeps each user's data in that user's own home, which the deleted home folder would take anyway). Then quit Docker Desktop and log out. From your main account: System Settings, Users & Groups, remove `piper-clean` and choose **Delete the home folder**. That removes the clone, the virtual environment, `.env` (it holds this install's encryption key), the database volumes and every browser file the login made.
- **Machine-wide leftovers, on purpose:** the installs below stay on the laptop deliberately, because they belong to the machine and not to the login. Nothing the run made (the clone, the virtual environment, the `.env`, the database volume, the browser files) lives outside the deleted login's home. Docker Desktop (if you installed it for this run), Python 3.12 or Homebrew (if you installed them for this run) and the command line tools stay on the laptop after the user is deleted, because they install for the whole machine. They hold nothing of the run. Remove them or keep them, your call. The seat has not verified each vendor's uninstall steps, so the seat gets them from the vendor's own page before telling you to run any.
- **Seat:** removes nothing on the laptop (it never touches it). Records the run in the guide, with your date, the Mac's OS version, the chip, and what changed.
