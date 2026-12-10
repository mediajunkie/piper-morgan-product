# DRAFT: the guide's "Serving it to a team" section (issue 2533)

**Status:** Docs draft 2026-12-05, revised after CXO 01M93KM3GH, HOST 01M93KV8QC and the Docker ruling (HOST 01M93KY6JY, Arch 01M93M12SK), for CXO's words and HOST's read. It does not go into `docs/installation/self-host-guide.md` until Lead's guard has landed and the run has passed, because the section describes a setting that does not exist yet. Every command is a placeholder or marked **(to confirm in the run)**. Facts are HOST's nine (`docs/internal/operations/self-host-team-section-custody-lines-2533-DRAFT-2026-12-05.md`), the mechanism is Arch's (01M93JZNWR), the refusal lines are CXO's (01M93JYQ13, with HOST's change to line 2: scheme and host only, never the userinfo or path).

Placement: after "Check it works" and before "What your install offers", titled exactly `Serving it to a team`. One line goes into "Start here" step 3's neighbourhood only if CXO wants it: "To let other people use your copy, see Serving it to a team."

---

## Serving it to a team

**For**: the person who runs a copy and wants a few other people to use it. Skip this section if the copy is only for you. By default Piper listens on your own computer and nobody else can reach it.

**Read this before you invite anyone**

- **You can read everything on your copy.** You hold the database, the disk and the encryption key. Everyone you invite types into your machine. You can read their chats and to-dos and use the keys they store. Piper keeps accounts apart from each other inside the app. It does not keep them apart from the person who runs it. A backup of your copy holds everyone's keys and chats, so keep it as carefully as you keep your own keys. Tell people this before they sign up. A line you can show them: *"This copy runs on [owner]'s computer. [Owner] can read what you type here and can use any key you store here."*
- **Each person brings their own model key and their own GitHub token.** Yours is not spent for anyone else. A key a person types into your copy is stored on your machine, which means it has left their control. Say so when you invite them.
- **Your HTTPS setting is your statement, and Piper cannot check it.** You tell Piper that HTTPS ends in front of it by setting `PIPER_HTTPS_FRONT=1` (exactly `1`, any other value means off). If the front is really plain HTTP, sign-ins cross the network in the clear.
- **Not in this version:** Calendar (it needs your own Google client), a public internet address, and more than a small group of people you know.

**What you set up**

Piper stays on your computer, bound to your own machine. A front that you run serves it over HTTPS to the people you choose. The one option the team has tested is a private-network VPN that serves HTTPS from your own machine. The first to be tested is Tailscale Serve **(to be confirmed in the run, including the exact commands)**.

1. **Install the VPN and join it on your machine.** **(to confirm in the run)**
2. **Serve Piper's port, 8001, over HTTPS to the private network only.** Use the private mode (Serve). Do not use the mode that opens your machine to the whole internet (Funnel). Nothing in Piper's sign-up is built for strangers. **(commands to confirm in the run)**
3. **Put the HTTPS address in `.env`**, with obvious placeholders in any note you keep:
   ```bash
   PIPER_BASE_URL=https://YOUR-MACHINE-NAME.YOUR-NETWORK-NAME.example
   PIPER_HTTPS_FRONT=1
   ```
   **(the real address form comes from the run)** Then start Piper. If something is missing, Piper refuses to start and prints one line that says what and what to do.
4. **Sign in through the HTTPS address yourself too.** With the setting on, a plain `http://localhost` sign-in will not keep its cookie.
5. **Invite each person with their own code.** Settings, Invites. A code is a bearer credential: whoever holds it can make an account. Send each code to its person alone, never in a group message. A code works once. A person without a code cannot make an account. The person opens the HTTPS address, makes an account with the code, then stores their own model key and GitHub token.

**Who can read the traffic (for the tested option)**

- Encryption ends on your machine, and the certificate is issued to and kept on your machine. Only members of your private network can reach it. **(to confirm in the run)**
- The VPN provider coordinates the network and can see who has joined and when. By our reading, to confirm in the run, it does not see what you and your people type.
- The machine's name and the network's name can appear in public certificate logs. Pick names you are happy to have public.

**Taking someone off**

The steps to remove a person from a self-hosted copy are not written yet, so don't promise anyone their data can be removed. If you need to, write to support@pipermorgan.ai. Your own backups of the disk may still hold what that person typed.

**If it will not start**

Piper prints one of three lines. Each says what it refused and what to do. This check does not run if you run Piper itself in a container. In that case your port publishing is the control: publish the port on 127.0.0.1 only.

---

## Notes for CXO and HOST

- Words are mine for a first pass. CXO owns the final sentences and the three refusal lines. HOST reads the nine facts against this text.
- Fact 8 says "not yet" for account removal, as HOST asked. Fact 4's provider claim stays marked until the run quotes it.
- No real address, name, tailnet, certificate or code appears anywhere in this draft.
