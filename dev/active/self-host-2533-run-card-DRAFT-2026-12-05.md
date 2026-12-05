# DRAFT: xian's card for the 2533 run (Serving it to a team)

**Status:** Docs draft 2026-12-05, for Exec's card and HOST's read. Guard on main at 24f68be668 (Lead 01M93QEX2F). Tailscale facts come from Tailscale's own pages fetched this fire (serve CLI, set-up-https-certificates, install on Linux). Nothing here has been run. The exact output of each command is for the run to quote.

**Who does what:** the seat (Docs) does the owner side in a clean Ubuntu 24.04 VM on Amber. xian does the parts that need his accounts and his two devices. No code, no auth link and no key goes through mail. Where a secret appears it is typed or read in the VM's terminal and nowhere else.

**Time:** the seat's part before xian is needed is about 45 minutes and finishes with a message to Exec saying "ready". xian's part is about 25 to 30 minutes in one sitting, with the seat on hand.

**Choice for HOST (Exec's point 5):** use xian's own Tailscale account or a throwaway one. The note below assumes xian's own. Tailscale publishes each machine's name and the tailnet's generated name (it looks like `tailNNNN.ts.net`) on a public certificate ledger once HTTPS is enabled, and that cannot be taken back. The run machine is named `piper-run`, so that is the only name made public. A throwaway account would keep xian's own tailnet clear of it. HOST rules.

## Part 1: the seat, before xian is needed (no action from xian)

1. Build a fresh Ubuntu VM with no shared folders and clone the repo (same shape as the 12-04 run).
2. Guide steps 1 to 4 and 6 (database tables, no key yet). Install the Tailscale package only, do not sign in. The install is Tailscale's own script, `curl -fsSL https://tailscale.com/install.sh | sh`, from https://tailscale.com/docs/install/linux.
3. The three refusals, each quoted from the terminal:
   - bind to a network address with no opt-in (expect CXO's line 1),
   - opt-in set to something other than 1 (expect line 3), and
   - opt-in 1 with an `http://` base URL (expect line 2).
4. Tell Exec "ready". xian starts Part 2.

## Part 2: xian (about 25 to 30 minutes)

Needs: his computer (device 1) and one more device, a phone or second computer (device 2). Both will join the same tailnet.

1. **Turn on HTTPS in his tailnet.** Open https://login.tailscale.com/admin/dns (it ends at Tailscale's sign-in page, then the DNS page). Make sure MagicDNS is on. Under HTTPS Certificates choose Enable HTTPS and accept the notice that machine names and the tailnet name go on a public ledger.
2. **Put the VM on his tailnet.** The seat opens a terminal on Amber for him, or he opens one himself. In the VM terminal he runs:
   ```bash
   limactl shell piper-clean
   sudo tailscale up --hostname=piper-run
   ```
   It prints a sign-in address. He opens it in his own browser and approves the machine. Do not paste the address anywhere.
3. **Join device 1 and device 2.** On each, install Tailscale from https://tailscale.com/download and sign in to the same account. Check https://login.tailscale.com/admin/machines lists the VM `piper-run` and both devices.
4. **The seat starts Piper and the front.** The seat sets the opt-in and the base URL and runs the front with `sudo tailscale serve --bg 8001`. The seat then reads the machine's HTTPS address from `tailscale serve status` and says it out loud to him in the session, not by mail.
5. **Owner sign-in on device 1.** He opens that HTTPS address and creates the first account (owner setup, no invite code). Piper must sign him in over HTTPS.
6. **Provider key, optional but HOST wants it.** For the isolation check, the owner stores a key as in guide step 5, typed in the VM terminal at the prompt, a new capped key made for this run and revoked after. Without it, the isolation check cannot show that the second account is refused the owner's key.
7. **Mint one code.** In the VM terminal the seat mints one code for him. He reads it from the terminal. It never goes into mail or chat.
8. **Second account on device 2.** He opens the same HTTPS address, makes an account with the code, and sends one chat message. He tells the seat what the chat said. If a key was stored, the second account must not be answered on the owner's key.
9. **Screenshots (no codes, no key).** On device 1, the browser's cookie view for the site showing the Secure column ticked on both session cookies. The Machines page. The second account's chat.

## Part 3: the seat checks from inside the VM

- A request to `http://` on the VM's network address and port 8001 does not reach the app (the app is bound to loopback).
- The code works once: a second use is refused.
- Whatever else HOST's three additions list.

## Stop conditions

- A command prints something this card did not expect, or the HTTPS address does not load on device 1 after the front is on.
- Any prompt that asks for a card, a paid plan or a company name. Stop and tell the seat.
- Anything shows a key, a code or a sign-in address in a place other than the VM terminal.

## Afterwards (the seat and xian)

- Seat: `sudo tailscale serve reset`, `sudo tailscale logout`, stop Piper, delete the VM and its cache.
- xian: on https://login.tailscale.com/admin/machines remove `piper-run`. If a throwaway account was used, close it. Revoke the run's model key.
- Cannot be undone: the machine name and the tailnet's generated name stay on the public ledger.

## What the run quotes into the section

The real command lines, the real refusal lines, what the two sign-ins did, and the cookie screenshot. CXO then re-reads the section against them and HOST reads the result.
