# 27Tweaks

The package repo for tweaks by 27Studios. It is a plain static site: any web host that
serves these files as they are (GitHub Pages, for instance) makes it a source that Sileo
and Zebra can add.

## Add this repo

    https://27tweaks.github.io/

Open that address on the phone for one-tap **Add to Sileo** and **Add to Zebra** buttons,
or add it by hand under Sources in your package manager.

## Layout

| Path | What it is |
| --- | --- |
| `debs/` | The packages themselves |
| `depictions/<package id>/` | Each package's icon, screenshots and `meta.json` (the text of its page) |
| `Packages`, `Packages.*`, `Release` | The index package managers read. Generated; do not edit |
| `index.html` | A landing page with "Add to Sileo / Zebra" buttons. Generated |
| `CydiaIcon.png` | The repo's icon |
| `repo.json` | Repo name, description and public address |

## Adding or updating a package

    tools/add_package.sh path/to/package.deb

This copies the file into `debs/`, rebuilds the index and checks it. To give a package a
page, add `depictions/<package id>/meta.json` (see SiriClassic's for the shape), an
`icon.png` and screenshots.

## Publishing

1. Put the public address in `repo.json` as `base_url`, without a trailing slash.
2. Run `tools/build_repo.py --check`.
3. Upload the whole folder to that address.

Until `base_url` is set the index is valid but carries no icons or package pages,
because package managers need absolute URLs for those.

## Packages

- **SiriClassic** — the iOS 6 Siri interface on modern Siri. Rootless, iOS 17.

### SiriClassic

**Latest: 1.0.4** (December 2, 2026): every kind of answer now looks like iOS 6, with new classic cards for the week's
weather, world clocks, alarms, stocks, sums and translations, and Siri's other results dressed as iOS 6 cards.
Fixes answers disappearing after Siri speaks, doubled questions and stray tones. The full changelog is on the
package's page in Sileo.

Captured on an iPhone 12 Pro Max, iOS 17.1.2.

| The tray | Things you can say | Settings |
| --- | --- | --- |
| <img src="depictions/com.27studios.siriclassic/screenshots/tray.jpg" width="240" alt="Siri rising over the home screen with the classic linen tray"> | <img src="depictions/com.27studios.siriclassic/screenshots/help.jpg" width="240" alt="The classic list of things you can say"> | <img src="depictions/com.27studios.siriclassic/screenshots/settings.jpg" width="240" alt="The SiriClassic settings pane"> |
| <img src="depictions/com.27studios.siriclassic/screenshots/weather.jpg" width="240" alt="The iOS 6 weather card with the week ahead"> | <img src="depictions/com.27studios.siriclassic/screenshots/clock.jpg" width="240" alt="The classic world clock"> | <img src="depictions/com.27studios.siriclassic/screenshots/translate.jpg" width="240" alt="A translation as a classic card"> |
