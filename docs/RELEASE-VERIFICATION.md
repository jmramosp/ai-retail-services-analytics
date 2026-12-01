# v1.0.0 verification report

## Automated and analytical checks

The complete suite passed: **52 tests**, zero failures or skips, in 128.77 seconds on Windows with Python 3.12.14. Coverage includes the original and alternative Retail data, CSV and XLSX, schema mapping, cleaning, quality, lineage, dictionary exports, filtered KPIs, the end-to-end upload and dashboard workflow, Generic Analytics and session isolation.

A separate synthetic run matched the Phase 3 KPI and reconciliation files byte for byte. All five source CSV SHA-256 values matched before and after the run. The four operational tables contain 70,440 input rows and 69,940 accepted rows. Of 50,229 input sales lines, 49,729 were accepted, 100 were duplicates and 400 were quarantined. Earlier totals in the development documentation were corrected to match the run.

## Local deployment smoke test

Streamlit 1.67.0 started on loopback and its health endpoint returned HTTP 200. Plotly 6.5.2 loaded and pip check found no broken requirements. The observed Windows server working set was about 449 MiB during local visual testing. That observation is not a peak, a concurrency test or a Cloud resource estimate. A hosted Linux deployment remains pending approval.

## Visual acceptance

Edge was run in an isolated headless instance with actual Streamlit sessions. At 1440 × 1000, the browser visited Home, Data Upload, Executive Dashboard, Data Quality, Data Dictionary, Data Lineage and Generic Data Upload. The test exercised the no-data state, loaded the actual synthetic sample, verified the whole-dataset quality count and charts, and checked that a CSV missing required fields showed a message and blocked processing. At 390 × 844 the executive page fit the browser width. The browser reported no script exceptions during that run.

The screenshots show the blue header with a yellow accent, light background, card alignment, sidebar filters and executive context specified in [UI specification](UI-SPECIFICATION.md). There was no repository mockup for a pixel comparison. Narrow screens require more vertical scrolling and Streamlit can collapse the sidebar or abbreviate menu groups. These checks cover one browser and two viewport sizes.

### Browser captures

- [Home](design/home-desktop.png)
- [Data Upload](design/upload-desktop.png)
- [Executive Dashboard and KPI cards](design/executive-desktop.png)
- [Monthly revenue and gross profit](design/executive-charts.png)
- [Data Quality](design/data-quality-desktop.png)
- [Narrow header](design/executive-narrow.png) and [narrow KPI cards](design/executive-narrow-cards.png)

### Final navigation and spacing check

On the final UX revision, all 52 pytest cases passed in 115.98 seconds. Edge confirmed exactly four visible navigation items and opened all four Retail management pages and Generic Data Upload from Advanced Settings. An alternate-header CSV processed automatically and opened the executive view with the expected EUR 20 revenue. The executive header measured approximately 79 px at 1440 px and 77 px at 390 px, with no horizontal document overflow at 390 px. The screenshots above were refreshed for this revision. [Advanced Settings](design/advanced-settings-desktop.png) shows the secondary tools.

### Final audit rerun

53 local pytest cases passed in 141.91 seconds, including the spreadsheet-safe export check. The separate Retail pipeline run revalidated all case-study record counts, the byte-identical KPI and reconciliation files, and the five input hashes. Ubuntu CI is tracked on the PR and does not deploy. Compare [before Home](design/home-before-desktop.png) and [after Home](design/home-desktop.png), and [before Executive Dashboard](design/header-before-desktop.png) and [after Executive Dashboard](design/executive-desktop.png).

The final balanced executive header measured approximately 130 px at 1440 px and 122 px at 390 px. Edge confirmed the light subtitle color, no horizontal overflow at 390 px, the automatic CSV upload-to-dashboard flow and all five advanced destinations checked. GitHub Actions run 46611312583 completed successfully on Ubuntu with the test suite and the Streamlit health check. This did not deploy to Community Cloud.
