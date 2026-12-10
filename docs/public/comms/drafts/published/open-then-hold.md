---
image: 'open-then-hold-tiny-mark-mighty-printing-press.jpg'
alt: 'An editor grips the red stop lever of a printing press as a translucent operator points to a tiny mark on the proof, with one invitation still between the rollers.'
caption: '"Good thing we checked the fine print!"'
---

# Stop the Presses!

*November 4–7, 2026*

In the first week of beta testing, a trusted advisor who had also explored the alpha sent detailed feedback on some challenges they had run into during setup and some observations they had made. This alone was extremely valuable, and when they agreed to hop on a call with a screenshare this became even more useful.

As I walked them through connecting their Piper Morgan account to their GitHub account, I was alarmed to see my GitHub username on the green authentication button and asked that we pause the process there so I could investigate. One of the prerequisites for opening the private hosted beta was ensuring that connected accounts were isolated by tenant (user) and could not leak to others.

On review, it turned out that I was misreading the screen, and my username appeared where it did because I had set up the GitHub "app" for connecting to Piper Morgan under my personal account there, but the fact that it disconcerted me persuaded me that it might alarm or confuse an ordinary user (who's "mediajunkie"?).

Along the way we did find a potential edge case that could leak a credential, so I held up further beta invitations until we could be sure things were locked down tight and that a regular person could feel comfortable using Piper.

# The investigation

At my urging, the agents took a number of steps to check whether any page could show another user's name. To my relief, a check of every readable connection found none mapped to my login. The strict search did find some scenarios in which a failure to find a person's own credential could fall back to a server-wide default set up under my account. The lead developer agent (Lead) added a guard that "fails closed" for further protection.

I ruled that we had to complete any needed isolation work before I sent out any more beta invitations, calling these tenancy risks "must-do P0 issues" (top priority), and my chief of staff agent (Exec) recorded it as "No invitations of any kind go out until this is sorted."

We made lifting the hold a sprint goal.

# A proper attribution

The GitHub permission page names the app's owner, and the owner was my personal account (mediajunkie). To remedy this, we also agreed that I should set up a Piper Morgan organization on GitHub and remake the app for connecting under that org, so that the authentication screen would make more sense.

I created the GitHub organization, moved both connection apps into it, and updated the callback URLs (how the authentication flow redirects the user back to Piper Morgan). Along the way, my chief architect (Arch) found a real gap in how the callbacks were checked, and it went on the must-fix list too.

# In the meantime

It took until early December to fully clear all the issues and lift the hold on new beta invitations. We also retired the old alpha address (it now forwards to beta). I personally verified that one Piper account could not access the GitHub connection of another, and I did finally lift the hold just recently. The first new invitations went out two days later.

It took about a month of fixing, checking, and manually verifying before I felt OK about opening the doors again, but I'd rather take a little more time than put my users' data or privacy at risk, even in a private beta.

---

*Next on Building Piper Morgan: "Taking Out the Tripwire," in which the flawed bit of code everyone wanted gone turns out to be catching things nothing else was.*

*Have you ever had to shut off access to a new service right away after discovering a top-priority bug? How did you handle it?*
