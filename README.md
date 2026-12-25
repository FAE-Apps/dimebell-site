# Dimebell support site

Static site for GitHub Pages (Settings → Pages → Deploy from branch `main`, folder `/ (root)`). Pages: `/`, `/support/`, `/terms/`, `/privacy/`, `/charge-authorization/`, `/snooze-fees/`.

The HTML is generated and committed. To rebuild after the legal docs or copy change in the app repo (`../dimebell`):

```sh
pip install markdown
python3 build.py          # copies sources into content/, renders HTML
git add -A && git commit -m "Rebuild site"
```

`python3 build.py --no-sync` renders from the committed `content/` without the app repo. Never edit the HTML or `content/` by hand; edit the sources in the app repo. The home and snooze-fee page text is in `build.py`.

**The site describes the version people can get.** A plain `python3 build.py` copies whatever is checked out in `../dimebell`, so check out the released version first. Use `--no-sync` for site-only edits. The build stops if the fee examples no longer match the fee authorization; update `LATE_MINUTES` and the page text together, on the day the new terms go live.

**Launch day:** run `python3 tools/go_live.py`, then commit and push. It checks that the App Store page is public, sets `STORE_STATUS` in `build.py` to `"live"` and rebuilds. For a pre-order, set it to `"preorder"` by hand. Before or after, add `PROVIDER_TOKEN` (App Store Connect → App Analytics → Campaigns); rebuild after adding it.

**Images:** `node tools/make_images.mjs` remakes the link preview and the home page phone from the store screenshots.
