# LAWYER REVIEW REQUIRED

The documents in this folder are drafts prepared to support product design. They are not legal advice and have not been reviewed by a licensed attorney. **No real card may be charged until a lawyer licensed in [STATE] has reviewed and approved them.**

## Documents

- terms.md: Terms of Use, version 1.1
- charge-authorization.md: Charge Authorization, version 1.1, 450 words or fewer (shown on its own consent screen; unticked box plus slide-to-agree; consent version and timestamp stored). The on-screen wording is `docs/design/copy.json` → `authorization`; it must say the same things.
- privacy.md: Privacy Policy, version 1.1

Fill in before use: legal entity name, state, address, support email, effective date, county for venue, arbitration provider, and the list of service providers.

## Top items for the attorney to check

1. **Auto-charging and consent.** Whether the consent screen and Charge Authorization meet the "express informed consent" standard for merchant-initiated card charges, Stripe's off-session terms and card-network stored-credential rules. Whether the authorization is valid under E-SIGN. Whether a self-imposed accountability fee is enforceable in [STATE] or could be attacked as an unenforceable penalty (liquidated damages versus penalty doctrine).
2. **ROSCA and state automatic-renewal laws.** Whether the open-ended "charge me when I fail" arrangement is a negative-option, automatic-renewal or "continuous service" offer under ROSCA, the California Automatic Renewal Law (as amended by AB 2863) and similar state laws. Check FTC negative-option rulemaking status. Confirm the cancellation path (remove card or delete account) meets "simple mechanism" and online-cancellation rules, and that keeping the pre-revocation tab due is permitted.
3. **Regulation E (debit cards).** Whether threshold-based settlement is a "preauthorized transfer". Confirm the disclosed range ($0.50 to $7.00 per charge, D21: the $5 threshold plus at most one day's $2 cap), the 10-day notice for out-of-range charges, and the authorization copy we email.
4. **Arbitration and class waiver enforceability.** State-specific review of Section 20 of the Terms: fee allocation, home-county venue, 30-day opt-out, small-claims carve-out, mass-arbitration batching, the McGill public-injunctive-relief carve-out, and how changes to terms apply to arbitration. Choose the provider and current consumer rules.
5. **Limitation of liability, disclaimers and indemnity.** Confirm the consumer-law carve-outs are sufficient in [STATE] and in large user states (California CLRA anti-waiver, New York, others). Courts will not enforce "user responsible for everything" language for charges caused by app or OS failures, so the Terms rely on "no ring, no charge" instead. Confirm the $100 floor and the narrowed indemnity.
6. **Apple and Google payment rules.** Apple guidelines 3.1.1 and 3.1.3(e): risk is medium-high that Apple requires In-App Purchase or rejects card-on-file penalties, increased by the founder's rule that no alarm can be armed without a card (open question Q1). Book an App Review consultation. Google Play Payments policy and US billing-choice program. If the model moves to IAP prepaid balances, these documents must be rewritten (IAP balances cannot expire).
7. **Gambling characterization.** Confirm that fees for the user's own behavior, with no chance element and no prize, are not wagering under federal or [STATE] law, and that Grace (earned only by behavior, never by chance, never bought) is not a prize or sweepstakes. Any social, competitive, pooled or charity feature needs a new review.
8. **Money transmission and Grace.** Our position: **none.** Grace has no cash value, cannot be bought, sold, transferred, redeemed or refunded, and fees are paid only to the company as merchant of record, never to third parties or charities. Confirm Grace is not stored value, a gift card or unclaimed property, and that nothing triggers money-transmitter licensing.
9. **Tax (with a CPA).** Income treatment of accountability fees, and whether any state sales or use tax applies to the fees or the Service. Update the Terms if tax must be collected.
10. **Privacy.** Confirm the Privacy Policy, App Store privacy label and Google Play data-safety form match the shipped app (Stripe, Supabase, email provider, no third-party analytics in M1), CCPA/CPRA applicability, state privacy laws and consent-record retention (3 years or 1 year after closure, whichever is longer).
11. **Entity and name.** The merchant of record should be an LLC, not the individual founder, with an organization Apple developer account (open question Q3). Trademark clearance for "Dimebell" (USPTO search not yet done).
12. **Marketing and imagery.** UDAP review of store listing, onboarding copy and lifestyle imagery. No claims that the alarm "always rings" or "overrides volume" beyond what the platforms allow.

## Business-rule notes for review

- Rules come from docs/DECISIONS.md (D1 to D23), which control over the consult where they differ: weekly cap $10 (consult suggested $7), first dispute per month auto-approved (consult suggested 2 per 90 days), no free basic alarm (consult suggested one).
- Round 2 (D17 to D23) now in all three documents: every snooze is $0.10, including after the 15-minute mark (D17); at account deletion a tab of $0.50 or more is charged once and a smaller tab is forgiven, and a tab is forgiven if we close the account without cause (D18); a removed or declined card blocks arming and editing, while already-armed alarms still ring with no fees and no Grace (D19); each card charge is $0.50 to $7.00 (D21); disputes within 30 days of the fee and a reminder 24 hours before each card charge (D22); email and password sign-in only (D23).
- Still not included because they are not in the decision log: the consult's 7-day free practice week, forgiveness of tabs under $5 at deletion (D18 sets $0.50 instead), and automatic write-off of old small tabs (the Terms only say we "may" write off small balances).
- For the attorney and founder: if the one-time deletion charge fails, or no working card is on file, Terms Section 13 now says the tab is written off (matches pm-plan M16; no retries, no collections). This lets a user remove the card and then delete the account to avoid a tab of at most about $7. Confirm this is acceptable.
