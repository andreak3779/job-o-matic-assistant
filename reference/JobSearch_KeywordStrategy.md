# Job Search Keyword Strategy — template

Your own keyword strategy is personal, so it lives in the vault at
`profile/JobSearch_KeywordStrategy.md`. Copy this file there and fill it in.
`demo-vault/profile/JobSearch_KeywordStrategy.md` is a filled-in fictional example.

---

## Who to Target

Write what stays true for weeks: which role groups to aim at and why. Do not copy counts,
certification status, market figures, leads seen on one day or tracker totals; point to
`python -m jobomatic profile show facts`, `learning lookup` and `applications list` instead.

- **Location:** where you can work, and the roles to skip because `fit-check` rates them Pass
- **Primary targets:** the titles, and one line of evidence for each
- **Secondary:** a second angle, with the limit of your experience in it
- **Broader sweeps:** one layer of the stack, for slow weeks
- **Differentiators:** see Key Differentiators in `profile show facts`
- **What to skip for now:** the rows marked **Gap** in the signals table below

---

## Role Tiers

List the search strings for each tier. Derive them from
`python -m jobomatic profile show facts`.

- **Primary targets:** the core stack is a direct match
- **Secondary:** a second angle, such as a cloud platform
- **Broader sweeps:** one layer of the stack, for slow weeks

---

## Job Alerts

### LinkedIn
Save each search from the **Jobs** search bar with an alert, and filter by location, remote and
experience level.

### Indeed
Supports quoted phrases and `AND` / `OR` with brackets. Save each search with an email alert.

### Eluta.ca
Indexes jobs posted on employer career sites. Open a search, enter your email in the **Notify Me**
box and submit; each search needs its own alert.

- Space-separated terms must all match
- `-word` excludes, `"two words"` is a phrase
- `title:`, `employer:` and `field:` restrict by job title, employer or occupation
- `location:"<city, province>"` with `km:50` searches a radius
- `/search_advanced` offers the same searches as a form

---

## Signals in Postings

This table is the one list of words to spot in postings. Mark each row **Gap** (skip), **Stretch**
(run `fit-check`) or **Match**, so "what to skip" is written once. The profile's Known Genuine Gaps
(`python -m jobomatic profile show section "Known Genuine Gaps"`) are the source for the evidence;
where a row and the profile disagree, the profile wins.

| Signal | Why |
|---|---|
| <terms to watch for> | <the evidence you have, or the gap> |

---

## Track Applications

Check each posting before applying (`python -m jobomatic applications check <jd>`), so the same job
found on two platforms is not submitted twice. Record it with `applications add` and
`applications applied`.
