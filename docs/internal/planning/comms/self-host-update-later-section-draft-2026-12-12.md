# Draft: "Update later" section of the self-host guide (issue 2532)

**Status:** DRAFT 1, Docs, 2026-12-12, for CXO's read of the words. Not in the guide yet. Written against `scripts/self_host_update.sh` as landed on main in commit `6346af22ce` (read in full today) and Arch's rulings (issue comments 7662004701 and 7662986528). The release name is `v0.9.0.1` for the first one (Arch, xian's "subdot"). Nothing here has been run: the tag-to-tag run is the gate for dropping the "not yet run" note, and it needs the first tag (due after tomorrow's promotion) and a second one.

The section below replaces the current "Update later" section, which says `git pull`. The test hook `SELF_HOST_UPDATE_REMOTE` stays out (HOST, through Lead).

---

## Update later

**(not yet run. The first release this updates to, v0.9.0.1, has not been published yet, and Docs has not run an update from one release to the next. This note comes off after that run.)**

A self-hosted copy updates to numbered releases, not to whatever is newest on the main branch. A release is a tag with a name like `v0.9.0.1`, cut only on a version the hosted beta has already served. A new one comes out about every two weeks, and sooner for a security fix.

From the `piper-morgan-product` folder, with Docker running:

```bash
scripts/self_host_update.sh
```

The script does these things in order:

1. It stops if you have changed any of Piper's own files. Your `.env`, your `venv` folder and your data are not counted. It lists the files and tells you how to undo the changes. That throws them away, so save a copy first.
2. It finds the newest release and moves forward to it only. It never moves you back to an older one.
3. If the release changes the database, it stops and shows a backup command to run first. It goes on only when you type `yes` at the prompt (or run it with `--i-have-a-backup` where there is no terminal).
4. It switches the folder to the release, installs its requirements and runs the database update.
5. It prints the release you moved from and to, and a link to the release notes.

To see what it would do without changing anything, run `scripts/self_host_update.sh --check`.

Then stop Piper with Ctrl-C and run `python main.py` again. The script does not read or change your `.env`, and your database keeps its contents apart from the database update in step 4.

**If your copy is older than the script.** A copy made before the first release has no `scripts/self_host_update.sh` yet. Run the newest release's copy of it once, without switching the folder first, from the `piper-morgan-product` folder:

```bash
git fetch --tags
newest=$(git tag --list 'v0.9.*' --sort=-v:refname | head -n 1)
git show "$newest":scripts/self_host_update.sh > ../self_host_update.sh
bash ../self_host_update.sh
```

The file goes in the folder above yours, so Piper's own files stay unchanged and the script's first check passes. After this one update the script is in your copy, and later updates use `scripts/self_host_update.sh` as above.

**If you followed the older advice (`git pull`).** Your copy is probably newer than the first release. The script says so and leaves it alone: keep using it as it is, and run the script again when the next release comes out. It moves you onto that one.

**If a step fails after the files have moved.** The script says which one and prints the exact commands to run. It does not move your files back, because undoing them after a database update has started would be worse than finishing it.
