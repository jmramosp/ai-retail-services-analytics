# Design system

| Role | Token |
| --- | --- |
| Primary blue | #0058A3 |
| Accent yellow | #FFDA1A |
| Main background | #F4F6F8 |
| Card background | #FFFFFF |
| Primary text | #172B4D |
| Secondary text | #64748B |
| Positive indicator | #16803C |
| Negative indicator | #C62828 |

The compact Retail header pairs white text with primary blue and a yellow top accent. Keep vertical spacing tight so financial indicators appear early. KPI cards use white surfaces, subtle borders and a blue edge. Use the existing sans-serif stack, consistent number formatting and clear chart titles with currency labels. Use yellow for accents and categorical contrast. Pair quality status with text, so color is supplementary.

Streamlit theme settings live in `.streamlit/config.toml`, reusable visual treatments in `components/release_style.py` and chart formatting in `components/dashboard_ui.py`. The scoped CSS uses Streamlit widget selectors, so confirm card rendering after a framework upgrade. Plotly provides charts and their interactive hover details.

The product is independent and unaffiliated with IKEA. Use no IKEA trademarks as product branding and no official logo.

Use 20–28 px internal header padding, a 1.2 title line height and a separate secondary context line. Suppress the heading anchor in the release header. Keep the context text as plain text.
