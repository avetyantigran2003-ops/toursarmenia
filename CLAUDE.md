# Tours Armenia

A tour catalogue for **hotel guests** in Yerevan. Guests browse tours on their phone,
remember the tour's number ("Tour 7"), and book at the hotel **reception**.
The site deliberately has **no** contact details, prices or booking form: the owner
does not want them added. Don't suggest them again unless asked.

Live site: https://toursarmenia.netlify.app/ (the page sets `noindex`, so it is not meant for search engines).

## Hosting and deploys

- Hosted on **Netlify, free plan, by manual upload**. Netlify is not connected to this repo,
  so pushing to `main` does **not** update the live site.
- To publish: make a ZIP of `main` (`git archive --format=zip -o site.zip main`), unzip it, and drag the
  whole folder onto the site's **Deploys** page in Netlify. An upload replaces the entire site,
  so always upload everything (`index.html`, `photos/`, `vendor/`).
- There is no GitHub Pages deploy: that workflow was removed on purpose.
- Netlify injects a "Powered by Netlify" badge (`#nl-badge-frame`) that covered the mobile bottom nav.
  A CSS rule at the end of the `<style>` block hides it. Keep it.

## How the site is built

Everything is one static file, `index.html`, with no build step and no dependencies to install.

- **Data:** one JSON object, `const DATA = {...}`, inside the `<script>`, with these keys:
  - `PLACES`: 16 places. Each has `id`, `ll` (lat/lng), a Google Maps query `gq`, texts, `items` (what to see) and `det` (history, tips, best time).
  - `TOURS`: 16 tours. Each has `id`, `kind` (`short` / `half` / `full` / `multi`) and `stops` (place ids). Multi-day tours also have `days`.
    A tour's public number is its position in this array (`num(t)`), so **reordering tours changes their numbers**:
    guests and reception staff rely on those numbers.
  - `TAGS`: tag labels.
  - `T`: interface text for each language.
  - `PH`: photos for each place (`src`, `credit`, `link`).
- **Languages:** English, Russian and Armenian. Every user-facing text is an object `{en, ru, hy}`,
  and all three must be filled in. The default comes from the browser's language; the choice is saved in `localStorage`.
- **Photos:** `photos/<place>-<n>.jpg`, about 1600px wide, from Wikimedia Commons under free licences.
  Every photo is credited in `PH`. On `*.netlify.app` they are served through the Netlify Image CDN (`/.netlify/images`, WebP).
- **Map:** Leaflet (`vendor/`) with OpenStreetMap tiles. Driving routes come from the public OSRM server (`router.project-osrm.org`).
- **Tour and place details** open in a `<dialog>`, driven by the address (`#tour-t9`, `#place-garni`),
  so the phone's Back button closes them.
- **Mobile:** a fixed bottom nav (`#bnav`). Dark mode follows the system setting.

## Checking changes

Serve the folder (`python3 -m http.server`) and test with Playwright at 390px and 1440px wide, in all three languages.
Open every tour and every place, check the console for errors, and look for broken images and for "undefined" in the text.
Map tile requests ending in `ERR_ABORTED` are normal: tiles are cancelled when the map zooms or closes.
