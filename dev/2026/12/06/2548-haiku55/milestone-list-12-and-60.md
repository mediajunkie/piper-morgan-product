# Issue 2548: the milestone list reply to `when's the milestone deadline` with 12 and with 60 milestones

Made-up milestones (`Milestone 01` is due soonest; every fifth has no due date; handed to the handler in reverse order). The handler is the app's own `_handle_list_milestones_query` with the resolver's reply forced to `none`. Layer: the handler's code-built reply. Not a served turn. Note: the GitHub read itself returns one page, so a real account with more milestones than a page holds is a case this render does not show.

## 12 milestones

```
You have **12 open milestones**.

Upcoming:
- **Milestone 01** — Due 2027-01-04. (1 open issue)
- **Milestone 02** — Due 2027-01-11. (4 open issues)
- **Milestone 03** — Due 2027-01-18. (7 open issues)
- **Milestone 04** — Due 2027-01-25. (10 open issues)
- **Milestone 06** — Due 2027-02-08. (5 open issues)

That's 5 of 12 — say the word and I'll pull the rest.
```

## 60 milestones

```
You have **60 open milestones**.

Upcoming:
- **Milestone 01** — Due 2027-01-04. (1 open issue)
- **Milestone 02** — Due 2027-01-11. (4 open issues)
- **Milestone 03** — Due 2027-01-18. (7 open issues)
- **Milestone 04** — Due 2027-01-25. (10 open issues)
- **Milestone 06** — Due 2027-02-08. (5 open issues)

That's 5 of 60 — say the word and I'll pull the rest.
```

