# Job Search Keyword Strategy — template

Your own keyword strategy is personal, so it lives in the vault at
`profile/JobSearch_KeywordStrategy.md`. Copy this file there and fill it in.
`demo-vault/profile/JobSearch_KeywordStrategy.md` is a filled-in fictional example.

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

| Signal | Why |
|---|---|
| <terms to watch for> | <the evidence you have, or the gap> |

---

## Track Applications

Check each posting before applying (`python -m jobomatic applications check <jd>`), so the same job
found on two platforms is not submitted twice. Record it with `applications add` and
`applications applied`.
