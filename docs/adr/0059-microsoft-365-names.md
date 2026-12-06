# 0059 — Abbreviations of Microsoft 365 and Office 365 are the same name, not each other

**Status:** Accepted. Built. Amends [0053](0053-shared-skill-links.md).

## Context

The author's profile says "SharePoint Online (O365)" and "M365 environments". A requirement for
"O365" or "M365" showed production work, but "Office 365" and "Microsoft 365" showed no evidence,
and so did "Microsoft Teams" although the profile says "MS Teams". The abbreviation and the full
name rated differently.

Office 365 and Microsoft 365 are different products. Office 365 is the subscription for the Office
apps and online services (Exchange Online, SharePoint Online, Teams). Microsoft 365 is the larger
suite, which includes Office 365 at the enterprise level together with Windows and device
management and security, and Microsoft 365 Apps is only the installed Office apps. The 2020 rename
changed some consumer and small-business plans only; the Office 365 enterprise plans kept their
names (Microsoft Learn: the Microsoft 365 and Office 365 platform service description and the
Microsoft 365 for enterprise overview). The author confirmed they are not one product.

Considered and rejected:

- **Treat Office 365 as the old name of Microsoft 365.** True for some plans only; it would let one
  product's work meet the other's requirement.
- **Let Microsoft 365 work meet an Office 365 requirement, or the reverse.** The author did not
  decide it, and the profile already says both names.

## Decision

In `skill_links.json`, three groups of names for one thing: "office 365" and "o365"; "microsoft
365" and "m365"; "microsoft teams" and "ms teams". Nothing links Office 365 to Microsoft 365, or
either to "microsoft 365 apps".

## Consequences

On 22 saved postings, one row changes ("Office 365" goes from no evidence to production, from the
SharePoint Online (O365) work) and no rating changes. Tests pin that the two products, and the
installed apps, do not meet each other.
