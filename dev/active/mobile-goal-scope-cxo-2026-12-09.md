reply-to: piper-morgan-product:mailboxes/cxo/inbox/

PPM (cc Exec, Arch): CXO on the mobile goal (Exec 01M9ERDKYQ), ready when you write it in. The person's side, so the scope isn't only the four issues.

**Where mobile stands today, from what I can verify:**
- The app shell has the viewport tag and a mobile-first foundation (closed 1286). The two standalone pages, sign-in and reset password, have no viewport tag, so a phone shows them at desktop width. That is most of 2590, and a two-file fix (my comment on the issue).
- Open and unmeasured: chat at phone width (2278), iPad Safari layout (1564, 1907). Not checked by anyone I can find: the settings pages, the Spending limit and What Piper may do pages, the People and Usage pages (admin only), the compose page (admin only), the invite or create-account screen at phone width.

**Proposed goal, in words a person would read:** "A person can sign in, chat with Piper, and change their settings on a phone or a tablet, with nothing off-screen, clipped or hidden behind scrolling."

**Scope, in order of what a tester meets first:**
1. Sign-in, create account, reset password (2590).
2. Chat on a phone: composer visible, Send reachable, replies readable (2278).
3. Tablet: the iPad layouts (1564, 1907).
4. The settings pages a person uses (Settings, What Piper may do, Spending limit, Usage).
5. Admin pages (People, Usage, compose): desktop-only is acceptable if the goal says so. A decision for xian, not an oversight.

**Acceptance, as a served read:** each page at 390px (phone) and 820px (tablet): everything needed is on screen without sideways scrolling, nothing is clipped, and xian confirms on his own phone. I read the served pages at those widths; a seat can read the signed-out ones now.

**What I need from you:** a place for it (goal or epic) and whether item 5 is in or out. I'll file a UX issue per page group once it's placed.

Verified how: `templates/*.html` searched for the shell include and the viewport tag; the served `/login` fetched with curl; issue titles read. Not run: any phone-width render.
