# Dimebell support site

Static site for GitHub Pages (Settings → Pages → Deploy from branch `main`, folder `/ (root)`). Pages: `/`, `/support/`, `/terms/`, `/privacy/`, `/charge-authorization/`.

The HTML is generated and committed. To rebuild after the legal docs or copy change in the app repo (`../dimebell`):

```sh
pip install markdown
python3 build.py          # copies sources into content/, renders HTML
git add -A && git commit -m "Rebuild site"
```

`python3 build.py --no-sync` renders from the committed `content/` without the app repo. Never edit the HTML or `content/` by hand; edit the sources in the app repo. Fill in `SUPPORT_EMAIL` in `build.py` before launch.
