# Run Piper Morgan on your own computer

**For**: someone outside the team who wants Piper to run on their own machine, so their notes and projects never sit on a hosted server.
**Time**: about 30 minutes.
**Status**: DRAFT 2026-11-12. Steps 1 to 9 follow the tested list in `docs/internal/operations/canonical-ops-recipes.md` section 13. Items marked **(not yet run)** have not been checked from a clean clone. On 2026-11-16 Docs ran steps 1, 2, 3 (the three named services), 4 and 8 from a fresh clone with its own database and ports, and typed no key. On 2026-11-18 Lead's driver (`scripts/guide_keyed_steps_run.py`, issue 2404) ran steps 6, 7, 8 and 9 against a scratch database on a running local Postgres, with a stand-in model and a key seeded by the driver through the call step 5 makes. It checked HTTP replies and page text, with no browser clicks. Step 5 is not run by a seat, because it needs a person at a terminal. The chat check first failed on that path: Piper answered that it needed a key of your own (issue 2405). The fix is on main on 2026-11-18 (the first account on a local install gets the saved key as its own), and the driver's next stub run no longer hits that refusal. On 2026-11-20 at 11:26 PT the same driver ran steps 6, 7, 8 and 9 and the chat check with a real provider key (tree `b30f7387c7`, issue 2404). A seat ran them against a scratch database on a running local Postgres, with the key seeded by the driver through the call step 5 makes. The chat check got a real reply with no error in one turn. On 2026-12-04 Docs ran steps 1 to 9 and the chat check on a clean Ubuntu 24.04 virtual machine (arm64, no shared folders, a fresh clone, tree `9a0d9d7ead`). xian typed step 5 himself in the machine's terminal with a new key made for the run, and a seat did steps 6 to 9 in a browser. Two chat messages got replies and no error. Only the second came from the model, since the first got the fixed list of things Piper can do. On 2026-12-05 Lead's driver re-ran steps 6 to 9 and the chat check on main after issue 2519 (Piper reads no server-side model key) with a real key, and the first chat turn got a real reply. Not covered: a Mac that has never run Piper, Windows, and the Update and connector sections below. Docs will remove each remaining marker as it is verified.

## Start here

If this is your first time, do this much and stop:

1. Follow the steps below through "Check it works". You should end with a reply from Piper in the chat, on your own key.
2. Connect GitHub with a fine-grained personal access token. Create it at github.com/settings/personal-access-tokens/new and enter it in Settings, on the GitHub card. Scope it to selected repositories and make it read-only to start. Never paste it into a message to us. Then ask Piper to read one of your repositories.
3. Leave Calendar for later. It needs your own Google client, which Google starts in testing mode: only people you name as test users can sign in, and the connection stops working after seven days and has to be made again. That seven-day figure is from the team's own notes on Google's rules, which we have not rechecked on Google's current pages. Calendar is optional and can be added any time.

Type your provider key only at the prompt in step 5, never into a message to us. When you tell us what happened, leave out any key, token, password or invite code. Your first account is the owner and admin of your copy. If a step does not match what you see, say which step and what you saw. **(followed from start to finish on 2026-12-04 on a clean Linux virtual machine, with the extra Linux steps listed under What you need. Not yet run on a Mac that never ran Piper)**

## What you need

- A Mac or Linux computer. On Ubuntu 24.04 the Python 3.12 packages `python3.12-venv` and `python3.12-dev`, plus `build-essential`, must be installed first (one of the search packages compiles on arm64), and after adding yourself to the `docker` group you have to log out and in again. Windows has not been tested, see [windows-setup-guide.md](./windows-setup-guide.md) for the older notes.
- Python 3.12, Git and Docker Desktop. [PREREQUISITES-COMPREHENSIVE.md](./PREREQUISITES-COMPREHENSIVE.md) shows how to check each one.
- An API key from an AI provider (Anthropic or OpenAI). Piper does not supply one.
- Nothing else to request. You do not need an invite code for your own first account (step 8).

## Install

1. **Download Piper.**
   ```bash
   git clone https://github.com/mediajunkie/piper-morgan-product.git
   cd piper-morgan-product
   ```
2. **Set up Python.**
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Start the supporting services** (a database, a cache and a search index). Docker Desktop must be running. Name the three services as shown: a bare `docker compose up -d` also starts the app, which takes the port step 6 needs. This guide assumes no other copy of Piper runs on the computer. If one does, do not go on yet. The top of `docker-compose.yml` lists the lines to put in this copy's `.env` first (`PIPER_STACK`, the three port lines and `REDIS_URL`), and without them this copy would share the other one's database and re-create its cache and search index on this folder's empty data. **(the three services were checked 2026-11-16 from a fresh clone, the second-copy lines were run 2026-11-16 in a two-stack run, issue 2386)**
   ```bash
   docker compose up -d postgres redis chromadb
   ```
4. **Create the database tables.**
   ```bash
   alembic upgrade head
   ```
5. **Store your provider key.** Run this in a terminal and answer the prompts.
   ```bash
   python scripts/local_key_setup.py
   ```
   It asks which provider, then asks for your key with the typing hidden. The key is stored encrypted in your local database. The first time you run it, it also creates three settings in a file called `.env` (kept out of git). Keep that file. Its encryption key is the only thing that can read your stored keys. Keep it private to your own account.

   Enter your key only at that prompt. Do not paste it into a command, a config file or a message. The script refuses to run without a terminal, never prints the key and never contacts the provider. It also does not check that the key looks right. If you mistype it, setup can still say it is using your saved key, and the first chat then asks you to add one. If that happens, run this step again and type the key with care. **(known issue 2538, removed from this guide when the check at the prompt is served)**
6. **Turn on owner setup, then start Piper.** Add this line to the `.env` file in the same folder (step 5 created it):
   ```bash
   PIPER_OWNER_FIRST_SIGNUP=1
   ```
   The value must be exactly `1`. Any other value leaves owner setup off, and Piper says so when it starts. Owner setup works only for the path in this guide, Python on your computer with Docker for the three services. If Piper runs inside a container, it takes that for a hosted deployment, refuses to start with the line set and prints a line saying so. That is deliberate: remove the line and use the invite-code script in step 8. Piper also refuses to start with the line set if it is listening beyond your own computer. Create your account right after you start Piper: until you do, anyone using this computer could create it first. Then start Piper:
   ```bash
   python main.py
   ```
   It prints the setup address, `http://localhost:8001/setup`. Open it in your browser.
7. **Connect your AI.** On the setup page choose Check System. Under "Connect Your AI" pick your provider and press **Use saved key**. That uses the key you stored in step 5. **(an install cloned before 2026-11-12 shows the older label "Use Keychain" for the same button)**
8. **Create your account.** Open the account page from the setup page. It says this is a new copy and asks for a username, an email and a password (15 characters or more), with no invite code. Your first account is the owner and admin of this copy. From then on you mint invite codes for anyone else at Settings → Invites. After you have made the account, remove the `PIPER_OWNER_FIRST_SIGNUP` line from `.env` and restart Piper. That is tidiness, not security: once an account exists the line does nothing. If the page asks for an invite code anyway (you started Piper without the line, or the line was not exactly `1`), you can make a code yourself. Open a second terminal in the same folder, activate the environment, and run:
   ```bash
   source venv/bin/activate
   PYTHONPATH=. python3 scripts/mint_invite_tokens.py 1 --apply
   ```
   It prints one code. **(checked 2026-11-16 from a fresh clone, it added one code to the new database. The script's last line talks about handing codes to the team, which you can ignore)** Paste it into the account page. A code from the hosted beta does nothing on your machine, because your install checks codes against your own database. **(owner setup was run on a clean Linux machine on 2026-12-04: the first account was created with no invite code, and the page then said Setup Complete and signed in)**
9. **Finish.** Add a project or skip. "Setup Complete" means you are signed in. Press Open Piper.

## Check it works

Ask Piper a short question in the chat. **(checked 2026-11-20 by a seat with a real key through the chat's own call: a short reply came back with no error. Not checked in a browser)** If it answers, the key and the install are good.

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

## What your install offers

A self-hosted install offers the same connectors as the private beta, GitHub and Google Calendar. Notion and Slack are not offered in this beta, self-hosted installs included. Calendar on your own install needs your own Google OAuth client ID and secret, entered on the setup page or in Settings. GitHub on your own install works one of two ways. You can paste a fine-grained personal access token in Settings, which needs no setup beyond creating the token. Or you can register your own GitHub App with the permissions listed in ADR-081 D3 and no wider, install it on selected repositories only, and set `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET` and `GITHUB_APP_SLUG`. Keep the App's client secret in your own environment or store, never in a repository. With no App values set, the personal token is the only way in: the older classic OAuth App connect is retired, and `GITHUB_OAUTH_CLIENT_ID` and `GITHUB_OAUTH_CLIENT_SECRET` are no longer read, so you can remove them. A GitHub connection stored by an older copy that has no App marker is not revoked at GitHub when you Disconnect: Piper deletes its copy and says the access may stay valid there, so remove Piper in GitHub's settings. **(not yet run by Docs)**

## Update later

Docs has run this update once, from v0.9.0.0 to v0.9.0.1, on a clean Linux virtual machine that had one account, a to-do, a project and an uploaded document. The database update ran nine steps and Piper started on the new release. The account, the to-do, the project and the document were all still there. That run started from a copy with no update script, so it used the steps under "If you don't have the script yet" below. Back up your database before you try it on your own data anyway.

A self-hosted copy updates to numbered releases, not to whatever is newest on the main branch. A release is a tag with a name like `v0.9.0.1`, cut only on a version the hosted beta has already served. We aim for a new one about every two weeks, and sooner for a security fix.

From the `piper-morgan-product` folder, with Docker running:

```bash
scripts/self_host_update.sh
```

The script does these things in order:

1. It stops if you have changed any of Piper's own files. Your `.env`, your `venv` folder and your data are not counted. It lists the files and tells you how to undo the changes. Save a copy of anything you want to keep, then undo them. That throws the change away.
2. It finds the newest release and moves forward to it only. It never moves you back to an older one.
3. If the release changes the database, it stops and shows a backup command to run first. It goes on only when you type `yes` at the prompt (or run it with `--i-have-a-backup` where there is no terminal).
4. It switches the folder to the release, installs its requirements and runs the database update. It uses the `venv` folder's Python if you made one, as the Install section says.
5. It prints the release you moved from and to, and a link to the release notes.

To see what it would do without changing anything, run `scripts/self_host_update.sh --check`.

Then stop Piper with Ctrl-C and run `python main.py` again. The script does not read or change your `.env`, and your database keeps its contents apart from the database update in step 4.

**If you don't have the script yet.** A copy made before the first release has no `scripts/self_host_update.sh`. Run the newest release's copy of it once, without switching the folder first, from the `piper-morgan-product` folder:

```bash
git fetch --tags
newest=$(git tag --list 'v0.9.*' --sort=-v:refname | head -n 1)
git show "$newest":scripts/self_host_update.sh > ../self_host_update.sh
bash ../self_host_update.sh
```

The file goes in the folder above yours, so Piper's own files stay unchanged and the script's first check passes. After this one update the script is in your copy, and later updates use `scripts/self_host_update.sh` as above. If git says the file does not exist in that release, that release came out before the script. Wait for the next release and try again. If the script tells you your copy is newer than the newest release, nothing is wrong: that is the next paragraph.

**If you followed the older advice (`git pull`).** Your copy is probably newer than the first release. The script says: "This copy is newer than the newest release. Keep using it as it is. When the next release comes out, run this again and it will move you onto it. Nothing was changed."

**If a step fails after the files have moved.** The script says which one and prints the exact commands to run. It does not move your files back, because undoing them after a database update has started would be worse than finishing it.

## Managing your keys

Piper uses its encrypted database store by default. It touches your computer's keychain only if you set `PIPER_CREDENTIAL_STORE=keychain`, which you would do only if you already keep your provider keys there.

- `python scripts/local_key_setup.py --list` shows which providers have a key stored, never the key itself.
- `python scripts/local_key_setup.py --remove <provider>` deletes one.

## What a message costs on your key

Piper checks each message you send against its boundaries before it answers. The check is on unless you turn it off, and it is one call to your AI provider, on your own key. So most messages cost one extra call on top of the answer. A message that is only a greeting, a goodbye or a thanks ("hi", "thanks", "bye") skips the check and costs nothing. If you add anything to it, as in "hi, can you…", the check runs.

To turn the check off, add `ENABLE_ETHICS_ENFORCEMENT=false` to your `.env` and start Piper again. Only the word `false` turns it off. Any other value, including `0`, `no` or `off`, leaves it on, so a typo can't switch the check off without you meaning it to. **(checked against the code on main, 2026-11-26. Not run on an install)**

## If something goes wrong

See [troubleshooting.md](./troubleshooting.md). Tell the team what you hit. Leave out any key, password or invite code when you do.
