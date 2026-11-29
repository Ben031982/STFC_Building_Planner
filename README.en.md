<p align="center">
  <img src="docs/images/banner.png" alt="Ben's G7 STFC Progress Planner" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-5.3.0-46C2EE?style=flat-square" alt="Version 5.3.0">
  <img src="https://img.shields.io/badge/runs-offline%20in%20the%20browser-5BD2A0?style=flat-square" alt="runs offline in the browser">
  <img src="https://img.shields.io/badge/Browser-Chrome%20%7C%20Edge-F4A53A?style=flat-square" alt="Chrome or Edge">
  <img src="https://img.shields.io/badge/Language-English%20%7C%20Deutsch-93A7B9?style=flat-square" alt="English and German">
</p>

<p align="center"><a href="README.md">Deutsch</a> · <b>English</b></p>

**Ben's G7 STFC Progress Planner** shows you for *Star Trek Fleet Command* **when you will reach a goal** – a building such as Operations 76 or a G7 ship such as the Snakehead at tier 3 – and **which material is holding you back the most**. It doesn't work with estimates but with your real data from [Spock's Club](https://next.spocks.club): your resource stock from regular exports and the costs of your upgrade plan.

The planner is **a single HTML file**. No server, no sign-in, no internet needed – everything you read in stays in your browser on your PC.

<p align="center">
  <img src="docs/userguide/img/en/uebersicht.jpg" alt="Planner overview (sample data)" width="100%">
</p>

## New in version 5.3

<p align="center">
  <img src="docs/userguide/img/en/abschnitte.jpg" alt="Sections marked “probably construction” and “jump up”" width="100%">
</p>

- **Forecast based on your average income:** realistic is now the average of your last 6 weeks – event rewards count. Before, event intervals were dropped as “pack”, and the dates were far too late. Conservative and optimistic show your weak and strong weeks.
- **Record pack purchases** (Log): time, pack and quantity. The planner deducts the pack contents from your income so a bought pack doesn't look like income.
- **Spent resources only with build progress:** the planner takes out spent resources when a plan import shows more completed levels – the same for all plans. Large unexplained drops are marked “probably construction”, event jumps “jump up”.
- **Checked against real data:** the forecast was off from the actual income by a factor of 1.75 on average instead of 2.6.

## New in version 5.2

- **English:** the planner starts in your browser's language – German for a German browser, English otherwise. Switch under *Data & Import › Language*. Building and material names stay in English as in the game; share images follow the language.
- **Stuck folder access:** if the remembered backup or export folder stops responding, the planner tells you and suggests “Change folder” instead of staying silent.

All changes in detail (in German): [CHANGELOG.md](CHANGELOG.md).

---

## What the planner can do

| | |
|---|---|
| 🎯 **Completion forecast** | Realistic, conservative and optimistic – based on your average income over the last 6 weeks including events, with an indicator of how reliable the date is (preliminary, usable, stable). |
| 🧱 **Bottleneck** | The three materials that are covered last with your income – and how many days earlier a station pack gets you there. |
| 🧾 **Pack purchases** | Record bought packs; their contents are deducted from your income so the forecast stays honest. |
| 📦 **Packs to reach the goal** | How many packs you'd need – station pack for buildings, the class's ship pack for ships – including cost and “what if I buy one every week?”. |
| 🚀 **Ships** | Tier-ups or new builds of G7 ships with ship parts, forecast, bottleneck and a check of the shipyard requirement. |
| ⛓️ **Shipyard plan** | A ship is calculated after the required shipyard plan: the shipyard's costs are deducted from your stock first. |
| 🏗️ **Build order** | All required buildings grouped by OPS level, adjustable by dragging, with “Costs covered” per step. |
| 🗂️ **Several goal plans** | Any number of goals in parallel; completed steps set affected plans to “Outdated”, and an update assistant walks you through them. |
| 📅 **Weekly report** | Progress, completion and income compared with the previous week, efficiency changes, events and an outlook. |
| 🔮 **What-if** | Packs right away or per week, different pack contents, one-time gains – and a target date per plan: is your income enough by then? |
| ⚙️ **Efficiencies** | What your efficiencies save, how changes affect the date – and a calculator for extra efficiency. |
| 📈 **History** | Timeline of all goals, income per week, forecast history and forecast accuracy for goals reached. |
| 🖼️ **Share as image** | Square cards for your alliance chat: one plan, all goals, the weekly report or a goal reached. |
| 💾 **Backups** | Automatically after every import into a folder of your choice, restore with one click; storage usage with a warning before the browser storage is full. |
| 🌐 **English and German** | Starts in your browser's language, switchable under Data & Import. |

## Quick start

1. **Set up Spock's Club** – create an account on [next.spocks.club](https://next.spocks.club) and sync your game account: on PC with the [STFC Community Mod](https://github.com/netniv/stfc-mod/releases) (sync token under *Syncing › Community Mod*) or with the Spock's Club app.
2. **Download the planner** – open [`Bens_G7_STFC_Progress_Planner_v5.3.0.html`](Bens_G7_STFC_Progress_Planner_v5.3.0.html), click *Download raw file* at the top right and save the file in a fixed place (or take the file from the latest [release](https://github.com/Ben031982/STFC_Building_Planner/releases)). Open it with a double-click in **Chrome or Edge** – a short introduction and the setup in the overview guide you through the first steps.
3. **Read in an account snapshot** – in Spock's Club under *Syncing › Export Data*, download at least *Buildings* and *Resources* as **JSON** and take it over in the planner with **“Import new exports”**.
4. **Create a goal plan** – put exactly **one** goal into the Spock's upgrade planner, copy the three texts *Included upgrades*, *Total resources* and *Item costs & efficiencies* and paste them in the planner under **“Manage plan data › Import upgrade plan”**. Check, confirm – done. For a ship, choose *Ship* when creating the plan; you only need *Total resources* and *Item costs & efficiencies*.

> [!TIP]
> Export **several times a week**. For the first forecast the planner needs three intervals, each at least 20 hours long – so exports on four different days. Record bought packs under *Log › Pack purchases*.

📘 **The detailed guide with screenshots is in the [User Guide (PDF)](STFC_Planner_Userguide_EN.pdf)** – in German: [Userguide (PDF)](STFC_Planner_Userguide.pdf).

## A closer look

<table>
  <tr>
    <td width="50%"><img src="docs/userguide/img/en/schiff_anlegen.jpg" alt="Create a ship plan"><br><sub><b>Create a ship plan</b> – ship, class, tier and requirement</sub></td>
    <td width="50%"><img src="docs/userguide/img/en/schiff_uebersicht.jpg" alt="Ship after shipyard plan"><br><sub><b>Ship plan</b> – after the shipyard plan, with ship parts in the bottleneck</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/en/prognose.jpg" alt="Forecast per material"><br><sub><b>Forecast &amp; Packs</b> – three scenarios per material with data basis</sub></td>
    <td width="50%"><img src="docs/userguide/img/en/wochenbericht.jpg" alt="Weekly report"><br><sub><b>Weekly report</b> – what happened this week, with an outlook</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/en/bau_reihenfolge.jpg" alt="Build order"><br><sub><b>Build order</b> – required buildings by OPS level, with “Costs covered”</sub></td>
    <td width="50%"><img src="docs/userguide/img/en/import_seite.jpg" alt="Data and Import"><br><sub><b>Data &amp; Import</b> – snapshots, upgrade plans, language, backup, packs</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/en/import_schritt1.jpg" alt="Import upgrade plan"><br><sub><b>Import upgrade plan</b> – guided in three steps</sub></td>
    <td width="50%"><img src="docs/userguide/img/en/packkaeufe.jpg" alt="Pack purchases"><br><sub><b>Pack purchases</b> – recorded in the Log, contents deducted from income</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/userguide/img/en/zeitleiste.jpg" alt="Timeline of all goals"><br><sub><b>Timeline</b> – all goals with progress and a band from conservative to optimistic</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/userguide/img/en/teilen_karte.jpg" alt="Share card"><br><sub><b>Share as image</b> – card for your alliance chat</sub></td>
    <td width="50%"><img src="docs/userguide/img/en/teilen_woche.jpg" alt="Weekly card"><br><sub><b>Weekly card</b> – the weekly report as an image</sub></td>
  </tr>
</table>

<sub>All pictures show made-up sample data.</sub>

## Requirements

- An account at **Spock's Club** (next.spocks.club) with a synced game account
- **Chrome or Edge** on your PC – only there do reading straight from the downloads folder and automatic backups work. Other browsers work too, then by drag and drop and download.
- Nothing else: no installation, no sign-in in the planner, no internet

## Your data

- All data is stored in your **browser's storage** – not in the file and not on the internet.
- A new version of the file takes over your data automatically as long as you use the same browser.
- “Clear browsing data” also deletes the planner's data. So set up the **backup** right at the start (*Data & Import › Backup*).
- The **station pack** starts empty: enter once what your pack contains – the content depends on your OPS level.

## FAQ

<details>
<summary><b>“Values identical to the data from …” – what does that mean?</b></summary>
You exported before Spock's Club synced. Start the game (Community Mod) or run the sync in the app, check “Last sync” on the Syncing page and export again.
</details>

<details>
<summary><b>Materials are missing in the upgrade planner – is that a problem?</b></summary>
No. Spock's Club only lists materials your goal still needs. The planner treats anything missing from the text as already covered.
</details>

<details>
<summary><b>Why only one goal in the upgrade planner?</b></summary>
With several goals, “Total resources” covers all of them together, and the planner can no longer assign the costs to one plan. Create a separate plan in the planner for each goal.
</details>

<details>
<summary><b>Why doesn't the planner show a forecast yet?</b></summary>
It needs at least three intervals between exports, each at least 20 hours long. Export on several days. After that, the badge next to the date shows how reliable it is: usable from 6 intervals over 14 days, stable from 10 intervals over 28 days.
</details>

<details>
<summary><b>Do event rewards and bought packs count as income?</b></summary>
Event rewards do – they're part of what you actually get and are included in the 6-week average. Bought packs don't: record them under <i>Log › Pack purchases</i>, and the planner deducts their contents. Packs are calculated separately under “Packs to reach the goal”.
</details>

<details>
<summary><b>“Save backup now” or “Import new exports” doesn't respond.</b></summary>
The folder access remembered by the browser is stuck. The planner reports this after a few seconds. Click “Change folder” and choose the folder again.
</details>

<details>
<summary><b>Spock's Club shows percentages like “3.370 %” in my English browser – is that a problem?</b></summary>
No. Spock's Club uses a dot as the thousands separator for percentages in every language, so “3.370 %” means 3,370 %. The planner reads it correctly.
</details>

<details>
<summary><b>Why does the stock in the planner differ from the game?</b></summary>
Stock and costs come from Spock's Club. They can differ, for example if Spock's Club doesn't apply an efficiency or the last sync is older. Sync in the game before exporting and check “Last sync” on the Syncing page.
</details>

## For developers

The planner is distributed as one file but maintained as readable source code under [`src/`](src). `python tools/build.py` assembles the HTML file (only Python needed), `python tests/run_tests.py` checks it automatically in the browser (Playwright). Structure, build and tests are described in [`docs/ENTWICKLUNG.md`](docs/ENTWICKLUNG.md) (German). Texts live in `src/js/00-lang-de.js` and `src/js/00-lang-en.js`.

The user guide's source is in [`docs/userguide/`](docs/userguide): `python tools/guide/shots.py` takes the pictures from a made-up sample state (German and English), `python tools/guide/build_pdf.py` builds both PDFs.

## Thanks

- [**Spock's Club**](https://next.spocks.club) – for syncing, export and the upgrade planner this planner builds on
- [**STFC Community Mod**](https://github.com/netniv/stfc-mod) by netniV and contributors – for automatic syncing on PC

---

<sub>A private fan project. Not affiliated with Scopely, CBS Studios / Paramount or Spock's Club. *Star Trek* and *Star Trek Fleet Command* are trademarks of their respective owners. The building and ship pictures in the planner are original AI-generated graphics.</sub>
