# LILA BLACK — Player Journey Viewer

A web-based visualization tool for Level Designers to explore player and bot behavior across maps and matches in LILA BLACK.

**Live demo:** _(add Streamlit Cloud URL after deployment)_

---

## Features

- **Map visualization** — player and bot paths overlaid on the correct minimap with accurate world-to-pixel coordinate mapping
- **Human vs bot distinction** — humans shown in blue, bots in orange, visually distinct at a glance
- **Event markers** — kills, deaths, bot kills, storm deaths, and loot pickups rendered as distinct icons
- **Filters** — filter by map, date(s), and individual match
- **Timeline playback** — scrub through a match's progression with a slider
- **Heatmap overlays** — Traffic, Kill Zones, Death Zones, and Loot Zones density maps
- **Match stats** — live player/bot counts and event breakdowns in the sidebar

---

## Tech Stack

- **Python 3.11+**
- **Streamlit** — UI framework
- **Plotly** — interactive map visualization
- **pandas + pyarrow** — parquet data loading
- **Pillow** — minimap image processing

---

## Local Setup

```bash
# 1. Clone the repo
git clone <repo-url>
cd lila-viz

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add data files
# Copy player_data/ folders into data/ and minimaps/ into minimaps/
# See "Data Setup" below

# 4. Run
streamlit run app.py
```

---

## Data Setup

The app expects:

```
lila-viz/
├── data/
│   ├── February_10/
│   ├── February_11/
│   ├── February_12/
│   ├── February_13/
│   └── February_14/
└── minimaps/
    ├── AmbroseValley_Minimap.png
    ├── GrandRift_Minimap.png
    └── Lockdown_Minimap.jpg
```

Copy from the provided `player_data.zip`:
```bash
cp -r player_data/February_* data/
cp -r player_data/minimaps/* minimaps/
```

---

## Deployment (Streamlit Community Cloud)

1. Push this repo to GitHub (include `data/` and `minimaps/`)
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub repo
4. Set main file to `app.py`
5. Deploy — no env vars needed

---

## Environment Variables

None required for local or cloud deployment.
