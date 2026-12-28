# DRAFT v2: your card for the 2533 run (Serving it to a team)

**Status:** Docs draft v2, 2026-12-05, reordered 2026-12-26 (owner account made by you on loopback, step 2; the VM was reset to an empty database at v0.9.0.1 on 12-25), revised to HOST 01M93RB99K, Arch 01M93RD379 and CXO 01M93RH9TN. Guard on main at 24f68be668. Tailscale facts come from Tailscale's own pages, fetched 12-05 (serve CLI, set up HTTPS certificates, install on Linux, delete your tailnet). Part 1 is run by the seat before this card goes to xian. Parts 2 and 3 have not been run.

**Who does what:** the seat (Docs) does the owner side in a clean Ubuntu 24.04 VM on Amber. You do the parts that need your accounts and your two devices. No code, no sign-in address and no key goes through mail. A secret appears only in the VM's terminal or is said aloud to you in the session. No file, mail or log in this repo carries the real machine name, the tailnet's generated name or the HTTPS address. They are written here as `YOUR-MACHINE.YOUR-NETWORK`.

**Time:** about 30 minutes for you, in one sitting with the seat on hand.

**What changes on your own computer:** nothing except the Tailscale app on your two devices, which the afterwards list removes. (Docs confirms: the VM has no shared folders and everything else runs inside it.)

**If anything on your screen differs from what a step says, stop and tell the seat what you see. Do not guess and do not push on.**

## Part 1: the seat, before you are needed

The seat builds a clean VM with no shared folders and runs the guide's steps 1 to 4 and 6 in it, then quotes the three refusals from the terminal. The seat does not install Tailscale: the session's safety check refused a piped install script run from the seat, so you type that line yourself in step 2. Refusals:

- a network bind with no opt-in (CXO's line 1),
- the opt-in set to something other than 1 (line 3),
- the opt-in set to 1 with an `http://` base URL (line 2).

The seat then says "ready" to Exec.

## Part 2: you

You need your computer (device 1) and one more device, a phone or a second computer (device 2).

**Before step 1: make a throwaway Tailscale account.** You will use a new throwaway account, not your own. Turning on HTTPS makes machine names public for good, and a throwaway keeps that off your own network. Sign up with an identity that holds nothing you care about (not your own Google or GitHub sign-in, because that links your identity to the tailnet). Sign-in page: https://login.tailscale.com. You should end on the admin console for a new, empty tailnet.

1. **Type your provider key, first with a made-up one.** This step comes first because the first account on a copy gets the saved key as its own, so the key has to be saved before the owner account is made. It also checks the 2538 fix, once it has landed on main (the seat tells you whether it has). In the VM terminal:
   ```bash
   limactl shell piper-clean
   cd ~/piper-morgan-product
   source venv/bin/activate
   python scripts/local_key_setup.py
   ```
   Pick Anthropic. If the seat says 2538 has landed, type the made-up text `not-a-real-key` at the hidden prompt. The seat then shows the setup page on the VM's loopback and quotes the line it gives (it should say the key you saved doesn't look like an Anthropic key and so was not used). You should see that line and no "Using the key you already saved". Then run the same script again and type the real key: a new key made for this run in the `piper-morgan-test` workspace, with a spend cap, named for the run. Type it only at the prompt, never into a chat or mail. You should see the prompt accept it with no error.
2. **Make the owner account yourself, on the VM's own loopback.** The seat first restarts Piper so it reads the key setup you just ran (owner setup stays on) and tells you it is up. The VM's ports are not forwarded to your computer, so you open a tunnel. In a Terminal window on your computer, type this one line and leave the window open:
   ```bash
   ssh -F ~/.lima/piper-clean/ssh.config -L 18001:127.0.0.1:8001 lima-piper-clean
   ```
   Then open http://localhost:18001 in your browser and make the first account with a username and password you choose. Keep the password to yourself: the seat never needs it. The first account becomes the owner and admin and needs no code, and it takes the key saved in step 1. You should see Piper, signed in as that account, with an Invites page in its settings. Tell the seat "owner made". Close the tunnel with Ctrl-C and close the window.
3. **Turn on HTTPS.** Open https://login.tailscale.com/admin/dns. Make sure MagicDNS is on. Under HTTPS Certificates choose Enable HTTPS and accept the notice that machine names and the tailnet's name go on a public ledger. You should see HTTPS Certificates marked enabled.
4. **Put the VM on your tailnet.** In the VM terminal from step 1, type these lines one at a time. The first is Tailscale's own install script from https://tailscale.com/docs/install/linux. **That line is for this clean VM only. The VM has no shared folders and is deleted afterwards. Do not copy it onto a real machine.**
   ```bash
   curl -fsSL https://tailscale.com/install.sh | sh
   sudo tailscale up --hostname=piper-run
   ```
   The install prints that Tailscale was installed. Then the terminal prints a sign-in address. Open it in your browser and approve the machine. Do not paste the address anywhere. You should see https://login.tailscale.com/admin/machines list `piper-run` after you approve.
5. **Join your two devices.** Tailscale's fast user switching (https://tailscale.com/docs/features/client/fast-user-switching, fetched 12-26) lets a device hold only one active account at a time. While Amber is on the throwaway account it is off your own tailnet, so `ssh amber` and `ssh studio` from away stop working, and a connection made over them drops at the switch. Do this step only while you are at Amber or on the home network, or use a different second device. Do not sign out of your own account: in the Tailscale menu bar icon choose Settings, then Accounts, then Add Account, and sign in with the throwaway. On each, install Tailscale from https://tailscale.com/download and sign in to the same throwaway account. You should see both devices on the Machines page next to `piper-run`.
6. **Say "joined" to the seat.** The seat then restarts Piper without owner setup (the owner account already exists), starts `sudo tailscale serve --bg 8001`, reads the HTTPS address from `tailscale serve status`, sets it as Piper's base URL and the opt-in to 1, and starts Piper last. The seat tells you the HTTPS address aloud in the session. No password is ever told to you: it is yours.
7. **Sign in as the owner on device 1.** Open the HTTPS address the seat told you and sign in with the username and password you chose in step 2. You should land in Piper, signed in. If it asks you to sign in a second time, or shows a certificate warning, stop.
8. **Read the code.** The seat mints one invite code in the VM terminal. Read it from the terminal. It never goes into mail or chat.
9. **Make the second account on device 2.** Open the same HTTPS address and choose Create your account. Setup cannot be skipped: on Connect Your AI the page does not offer the owner's saved key to a later account (that is the check, note what it says), and Continue stays off until the account validates a key of its own. Use the run's key from the test workspace, typed into the app and never into chat. The invite code is asked for on the Create Your Account screen and spent when you press the button. Send one chat message. You should get a chat reply on the account's own key. (Corrected 12-27: this step used to expect a "no key" answer, which setup makes unreachable.)
10. **Screenshots, with no code or key in them.** On device 1, the browser's cookie view for the site, showing the Secure column ticked on both session cookies. The Machines page. The second account's chat.

## Part 3: the seat, from inside the VM and from device 2

- A request to `http://` on the VM's network address and port 8001 does not reach the app (it is bound to loopback).
- `tailscale funnel status` shows nothing is exposed to the public internet (Serve only).
- From device 2, a sign-up without a code is refused.
- From device 2, the owner route refuses (owner setup is off, since it finished on loopback before the front started).
- The second account sees none of the owner's data (the owner's chat is not visible to it) and, with the key stored, is not answered on the owner's key.
- The code works once: a second use is refused.

## Stop conditions

- A command prints something this card did not expect, or the HTTPS address does not load on device 1 after Piper is up.
- A prompt asks for a card, a paid plan or a company name.
- A key, a code or a sign-in address appears anywhere other than the VM terminal.
- The card tells you something that does not match what you see.

## Afterwards

- **Seat:** `sudo tailscale serve reset`, `sudo tailscale logout`, stop Piper, delete the VM, its disk and the lima cache. The VM's `.env` holds the install's encryption key and goes with the VM. Masks any code to its first four and last four, once.
- **You, key:** delete the run's key in the console (Delete, not Disable). Tell Exec when done, who confirms to HOST.
- **You, Tailscale:** on both devices, sign out of the throwaway account only (never your own) and remove its app profile, then switch each device back to your own account. Check `ssh studio` works before calling it done. Remove `piper-run` on https://login.tailscale.com/admin/machines. Then delete the throwaway tailnet: its General settings page in the admin console has Delete tailnet (you must be the Owner). Tailscale's page https://tailscale.com/docs/account/delete-tailnet says this permanently deletes the tailnet's node and user data from its coordination server, with some data in diagnostic logs and backups rotating out within 60 days.
- **You, both devices:** sign out of the HTTPS address and clear that site's cookies and data.
- **Cannot be undone:** the machine name and the tailnet's generated name stay on the public certificate ledger.

## What the run quotes into the section

The command lines and the refusal lines, written with the placeholders above and never the real names. What the two sign-ins did and the cookie screenshot. CXO then re-reads the section against them and HOST reads the result.
