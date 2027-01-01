# DRAFT: the guide's "Serving it to a team" section (issue 2533)

**Status:** 2027-01-01. Lead's guard is on main (24f68be668) and the run passed on 12-27, so the section is filled in from that run and sent to CXO (words) and HOST (custody read). It goes into `docs/installation/self-host-guide.md` after their reads. Facts are HOST's nine (`docs/internal/operations/self-host-team-section-custody-lines-2533-DRAFT-2026-12-05.md`).

Placement: after "Check it works" and before "What your install offers", titled exactly `Serving it to a team`.

---

## Serving it to a team

**For**: the person who runs a copy and wants a few other people to use it. Skip this section if the copy is only for you. By default Piper listens on your own computer and nobody else can reach it.

**Read this before you invite anyone**

- **You can read everything on your copy.** You hold the database, the disk and the encryption key. Everyone you invite types into your machine. You can read their chats and to-dos and use the keys they store. Piper keeps accounts apart from each other inside the app. It does not keep them apart from the person who runs it. A backup of your copy holds everyone's keys and chats, so keep it as carefully as you keep your own keys. Tell people this before they sign up. A line you can show them: *"This copy runs on [owner]'s computer. [Owner] can read what you type here and can use any key you store here."*
- **Each person brings their own model key and their own GitHub token.** Yours is not spent for anyone else. A key a person types into your copy is stored on your machine, which means it has left their control. Say so when you invite them.
- **Your HTTPS setting is your statement, and Piper cannot check it.** You tell Piper that HTTPS ends in front of it by setting `PIPER_HTTPS_FRONT=1` (exactly `1`, any other value means off). If the front is really plain HTTP, sign-ins cross the network in the clear.
- **Not in this version:** Calendar (it needs your own Google client), a public internet address, and more than a small group of people you know.

**What you set up**

Piper stays on your computer, answering only your own machine. A front that you run serves it over HTTPS to the people you choose. The one front the team has tested is Tailscale Serve, a private-network VPN that serves HTTPS from your own machine. We tested it once, on Ubuntu 24.04. Other systems and other fronts are untested.

Set Piper up and make your own account first. Your account is the owner.

1. **Turn on HTTPS for your private network.** In the [Tailscale admin console](https://login.tailscale.com/admin/dns), make sure MagicDNS is on and enable HTTPS Certificates. Tailscale warns that machine names and your network's name go on a public certificate log. Pick names you are happy to have public.
2. **Put your machine on the network.** [Install Tailscale](https://tailscale.com/download), then run `sudo tailscale up`.
3. **Serve Piper over HTTPS to the private network only.**
   ```bash
   sudo tailscale serve --bg 8001
   tailscale serve status
   ```
   The second command prints your HTTPS address. Use Serve only. Do not use Funnel, which opens your machine to the whole internet. Nothing in Piper's sign-up is built for strangers. To stop serving, run `sudo tailscale serve reset`.
4. **Tell Piper about the address.** Put these two lines in `.env`, with your own address, then restart Piper:
   ```bash
   PIPER_BASE_URL=https://YOUR-MACHINE.YOUR-NETWORK.example
   PIPER_HTTPS_FRONT=1
   ```
   With these two lines the sign-in cookies only travel over HTTPS. `PIPER_HTTPS_FRONT` counts only when it is exactly `1`. On this setup Piper does not warn you if either line is missing or wrong, so read them over before you restart.
5. **Sign in through the HTTPS address yourself too.** With the setting on, a plain `http://localhost` sign-in will not keep its cookie.
6. **Invite each person with their own code.** Make one at Settings, Invites. A code is a bearer credential: whoever holds it can make an account. Send each code to its person alone, never in a group message. A code works once. A person without a code cannot make an account.
7. **What each person does.** They join your private network, open the HTTPS address and choose Create your account. Tell them before they start that they need the code and their own model key.

**Who can read the traffic (for the tested option)**

- Encryption ends on your machine, and the certificate is issued to and kept on your machine. Only members of your private network can reach it.
- The VPN provider coordinates the network and can see who has joined and when. By our reading of how it works, which we have not tested, it does not see what you and your people type.
- The machine's name and the network's name can appear in public certificate logs. Pick names you are happy to have public.

**Taking someone off**

The steps to remove a person from a self-hosted copy are not written yet, so don't promise anyone their data can be removed. Your own backups of the disk may still hold what that person typed.

**If you change where Piper listens**

The steps above leave Piper answering only your own machine. Do not set `PIPER_HOST` for them. If you do set it to a network address, Piper refuses to start unless the HTTPS setting is `1` and your address starts with `https://`, and prints one line that says what to do. This check does not run if you run Piper itself in a container. In that case your port publishing is the control: publish the port on 127.0.0.1 only.

---

## Notes for CXO and HOST (2027-01-01)

Seen in the 12-27 run: owner made on loopback; Piper behind `tailscale serve` with the opt-in; second account made with an invite code; that account was not offered the owner's saved key and chat replied on its own key; no-code and made-up-code sign-up refused (400); each account saw only its own chat; both session cookies Secure; plain http to the machine's network address got no answer; Funnel off.

Not seen in the run: a second human (xian made both accounts); a second use of a real code (single use rests on the code's tests); `tailscale up` on anything but the test VM; Tailscale on macOS or Windows as the serving machine; what the VPN provider can read; the three refusal lines as printed to a person (they have tests).
