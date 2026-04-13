import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import os
import base64
import io
from pathlib import Path
from PIL import Image

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="LILA BLACK — Player Journey Viewer",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# CONSTANTS
# ============================================================

# Documented in README — scale + origin for each map
MAP_CONFIG = {
    "AmbroseValley": {
        "scale": 900,
        "origin_x": -370,
        "origin_z": -473,
        "minimap": "minimaps/AmbroseValley_Minimap.png",
    },
    "GrandRift": {
        "scale": 581,
        "origin_x": -290,
        "origin_z": -290,
        "minimap": "minimaps/GrandRift_Minimap.png",
    },
    "Lockdown": {
        "scale": 1000,
        "origin_x": -500,
        "origin_z": -500,
        "minimap": "minimaps/Lockdown_Minimap.jpg",
    },
}

IMG_SIZE = 1024  # Normalize all minimaps to this size

EVENT_COLORS = {
    "Position":      "#3b82f6",   # blue
    "BotPosition":   "#f97316",   # orange
    "Kill":          "#ef4444",   # red
    "Killed":        "#a855f7",   # purple
    "BotKill":       "#10b981",   # emerald
    "BotKilled":     "#1d4ed8",   # dark blue
    "KilledByStorm": "#06b6d4",   # cyan
    "Loot":          "#facc15",   # yellow (gold)
}

EVENT_SYMBOLS = {
    "Kill":          "x",
    "Killed":        "x",
    "BotKill":       "diamond",
    "BotKilled":     "diamond",
    "KilledByStorm": "star",
    "Loot":          "square",
}

COMBAT_EVENTS = ["Kill", "Killed", "BotKill", "BotKilled", "KilledByStorm", "Loot"]

# Path to data — relative for deployment, absolute fallback for local dev
DATA_PATH = Path("data")
if not DATA_PATH.exists():
    DATA_PATH = Path(
        "/Users/aditya.suman/Library/CloudStorage/"
        "OneDrive-RelianceCorporateITParkLimited/Desktop/Personal/Lila/player_data"
    )

MINIMAP_PATH = Path("minimaps")
if not MINIMAP_PATH.exists():
    MINIMAP_PATH = DATA_PATH / "minimaps"

# ============================================================
# DATA LOADING
# ============================================================

def _load_parquet_file(filepath: Path, date_label: str) -> pd.DataFrame | None:
    try:
        df = pd.read_parquet(filepath)
        df["event"] = df["event"].apply(
            lambda x: x.decode("utf-8") if isinstance(x, bytes) else x
        )
        df["date"] = date_label
        df["is_bot"] = df["user_id"].apply(lambda x: str(x).isdigit())
        df["match_id_display"] = df["match_id"].str.replace(".nakama-0", "", regex=False)
        return df
    except Exception:
        return None


@st.cache_data(show_spinner="Loading match data...")
def load_all_data() -> pd.DataFrame:
    frames = []

    for item in sorted(DATA_PATH.iterdir()):
        if item.is_dir():
            # Date subfolder (e.g. February_11/)
            date_label = item.name
            for filepath in item.iterdir():
                result = _load_parquet_file(filepath, date_label)
                if result is not None:
                    frames.append(result)
        elif item.suffix == "" or item.name.endswith(".nakama-0"):
            # Flat parquet file directly in data/ — treat as February_10
            result = _load_parquet_file(item, "February_10")
            if result is not None:
                frames.append(result)

    combined = pd.concat(frames, ignore_index=True)
    combined = _add_pixel_coords(combined)
    return combined


def _add_pixel_coords(df: pd.DataFrame) -> pd.DataFrame:
    result_parts = []
    for map_id, group in df.groupby("map_id"):
        cfg = MAP_CONFIG.get(map_id)
        if cfg is None:
            continue
        g = group.copy()
        u = (g["x"] - cfg["origin_x"]) / cfg["scale"]
        v = (g["z"] - cfg["origin_z"]) / cfg["scale"]
        g["px"] = u * IMG_SIZE
        g["py"] = (1.0 - v) * IMG_SIZE  # Y-flip: image origin is top-left
        result_parts.append(g)
    if not result_parts:
        return df
    return pd.concat(result_parts, ignore_index=True)


@st.cache_data(show_spinner=False)
def get_minimap_b64(map_id: str) -> str:
    minimap_file = MINIMAP_PATH / Path(MAP_CONFIG[map_id]["minimap"]).name
    img = Image.open(minimap_file).convert("RGBA").resize(
        (IMG_SIZE, IMG_SIZE), Image.LANCZOS
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()

# ============================================================
# MAP FIGURE
# ============================================================

def build_figure(
    df: pd.DataFrame,
    map_id: str,
    single_match: bool,
    show_humans: bool,
    show_bots: bool,
    show_events: bool,
    heatmap_mode: str,  # "None" | "Traffic" | "Kill Zones" | "Death Zones" | "Loot Zones"
) -> go.Figure:
    fig = go.Figure()

    # --- Background minimap ---
    img_b64 = get_minimap_b64(map_id)
    fig.add_layout_image(
        dict(
            source=f"data:image/png;base64,{img_b64}",
            xref="x", yref="y",
            x=0, y=IMG_SIZE,
            sizex=IMG_SIZE, sizey=IMG_SIZE,
            sizing="stretch",
            opacity=1.0,
            layer="below",
        )
    )

    # --- Heatmap overlay ---
    if heatmap_mode != "None":
        hmap_data = _get_heatmap_data(df, heatmap_mode)
        if len(hmap_data) > 0:
            colorscale_map = {
                "Traffic":     "Blues",
                "Kill Zones":  "Reds",
                "Death Zones": "Purples",
                "Loot Zones":  "Greens",
            }
            fig.add_trace(go.Histogram2dContour(
                x=hmap_data["px"],
                y=hmap_data["py"],
                colorscale=colorscale_map.get(heatmap_mode, "Hot"),
                reversescale=False,
                showscale=False,
                opacity=0.55,
                contours=dict(coloring="fill", showlines=False),
                ncontours=25,
                name=f"{heatmap_mode} Heatmap",
                hoverinfo="skip",
            ))

    # --- Human paths ---
    if show_humans:
        humans = df[df["event"] == "Position"]
        if len(humans) > 0:
            if single_match:
                # Draw individual trajectories as lines
                for uid, traj in humans.groupby("user_id"):
                    traj = traj.sort_values("ts")
                    short_id = str(uid)[:8]
                    fig.add_trace(go.Scatter(
                        x=traj["px"], y=traj["py"],
                        mode="lines",
                        line=dict(color="rgba(99,179,255,0.85)", width=2.5),
                        name="Human Path",
                        legendgroup="human_path",
                        showlegend=False,
                        hovertemplate=f"Player {short_id}…<br>(%{{x:.0f}}, %{{y:.0f}})<extra></extra>",
                    ))
            else:
                # Aggregate: scatter only (too many lines)
                fig.add_trace(go.Scatter(
                    x=humans["px"], y=humans["py"],
                    mode="markers",
                    marker=dict(color="rgba(59,130,246,0.3)", size=3),
                    name="Human Positions",
                    legendgroup="human_path",
                    showlegend=True,
                    hoverinfo="skip",
                ))
            # Legend entry for single match lines
            if single_match:
                fig.add_trace(go.Scatter(
                    x=[None], y=[None],
                    mode="lines",
                    line=dict(color="#3b82f6", width=2),
                    name="Human Path",
                    legendgroup="human_path",
                ))

    # --- Bot paths ---
    if show_bots:
        bots = df[df["event"] == "BotPosition"]
        if len(bots) > 0:
            if single_match:
                for uid, traj in bots.groupby("user_id"):
                    traj = traj.sort_values("ts")
                    fig.add_trace(go.Scatter(
                        x=traj["px"], y=traj["py"],
                        mode="lines",
                        line=dict(color="rgba(255,140,50,0.85)", width=2),
                        name="Bot Path",
                        legendgroup="bot_path",
                        showlegend=False,
                        hovertemplate=f"Bot {uid}<br>(%{{x:.0f}}, %{{y:.0f}})<extra></extra>",
                    ))
                fig.add_trace(go.Scatter(
                    x=[None], y=[None],
                    mode="lines",
                    line=dict(color="#f97316", width=2),
                    name="Bot Path",
                    legendgroup="bot_path",
                ))
            else:
                fig.add_trace(go.Scatter(
                    x=bots["px"], y=bots["py"],
                    mode="markers",
                    marker=dict(color="rgba(249,115,22,0.25)", size=3),
                    name="Bot Positions",
                    legendgroup="bot_path",
                    hoverinfo="skip",
                ))

    # --- Combat / event markers ---
    if show_events:
        event_df = df[df["event"].isin(COMBAT_EVENTS)]
        for event_type, edf in event_df.groupby("event"):
            fig.add_trace(go.Scatter(
                x=edf["px"], y=edf["py"],
                mode="markers",
                marker=dict(
                    color=EVENT_COLORS.get(event_type, "white"),
                    size=9,
                    symbol=EVENT_SYMBOLS.get(event_type, "circle"),
                    line=dict(width=1, color="rgba(255,255,255,0.6)"),
                ),
                name=event_type,
                hovertemplate=f"{event_type}<br>(%{{x:.0f}}, %{{y:.0f}})<extra></extra>",
            ))

    fig.update_layout(
        xaxis=dict(
            range=[0, IMG_SIZE],
            showgrid=False, zeroline=False,
            showticklabels=False, constrain="domain",
        ),
        yaxis=dict(
            range=[0, IMG_SIZE],
            showgrid=False, zeroline=False,
            showticklabels=False,
            scaleanchor="x", scaleratio=1,
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="#0f172a",
        plot_bgcolor="#0f172a",
        legend=dict(
            bgcolor="rgba(15,23,42,0.85)",
            font=dict(color="white", size=12),
            bordercolor="rgba(255,255,255,0.1)",
            borderwidth=1,
        ),
        height=680,
        dragmode="pan",
    )
    return fig


def _get_heatmap_data(df: pd.DataFrame, mode: str) -> pd.DataFrame:
    mode_events = {
        "Traffic":     ["Position", "BotPosition"],
        "Kill Zones":  ["Kill", "BotKill"],
        "Death Zones": ["Killed", "BotKilled", "KilledByStorm"],
        "Loot Zones":  ["Loot"],
    }
    events = mode_events.get(mode, [])
    return df[df["event"].isin(events)]

# ============================================================
# STATS PANEL
# ============================================================

def render_stats(df: pd.DataFrame, selected_match: str):
    n_humans = df[~df["is_bot"]]["user_id"].nunique()
    n_bots   = df[df["is_bot"]]["user_id"].nunique()

    col1, col2 = st.columns(2)
    col1.metric("Human Players", n_humans)
    col2.metric("Bots", n_bots)

    event_df = df[df["event"].isin(COMBAT_EVENTS)]
    if len(event_df) == 0:
        st.caption("No combat/loot events in selection.")
        return

    counts = event_df["event"].value_counts()

    st.markdown("**Events**")
    for evt in COMBAT_EVENTS:
        if evt in counts:
            color = EVENT_COLORS[evt]
            st.markdown(
                f"<span style='color:{color}'>■</span> **{evt}**: {counts[evt]}",
                unsafe_allow_html=True,
            )

# ============================================================
# MAIN APP
# ============================================================

def main():
    # Dark theme CSS
    st.markdown("""
    <style>
      .stApp { background-color: #0f172a; color: #e2e8f0; }
      section[data-testid="stSidebar"] { background-color: #1e293b; }
      .stMetric label { color: #94a3b8 !important; }
      .stMetric div[data-testid="metric-container"] > div { color: #f1f5f9; }
      h1, h2, h3 { color: #f1f5f9; }
      .stSelectbox label, .stMultiSelect label,
      .stSlider label, .stToggle label { color: #cbd5e1 !important; }
      hr { border-color: #334155; }
    </style>
    """, unsafe_allow_html=True)

    st.title("LILA BLACK — Player Journey Viewer")
    st.caption("Explore player and bot behavior across matches, maps, and dates.")

    # Load data
    df_all = load_all_data()

    # ---- SIDEBAR ----
    with st.sidebar:
        st.header("Filters")

        # Map
        available_maps = sorted(df_all["map_id"].dropna().unique())
        selected_map = st.selectbox("Map", available_maps)

        df_map = df_all[df_all["map_id"] == selected_map]

        # Date
        available_dates = sorted(df_map["date"].unique())
        selected_dates = st.multiselect(
            "Date", available_dates, default=available_dates[:1]
        )
        df_date = df_map[df_map["date"].isin(selected_dates)] if selected_dates else df_map

        # Match
        match_options = ["All matches"] + sorted(df_date["match_id_display"].unique())
        selected_match = st.selectbox("Match", match_options)

        st.divider()

        # Layers
        st.header("Layers")
        show_humans = st.toggle("Human Paths", value=True)
        show_bots   = st.toggle("Bot Paths",   value=True)
        show_events = st.toggle("Events (kills / loot)", value=True)

        st.divider()

        # Heatmap
        st.header("Heatmap Overlay")
        heatmap_mode = st.radio(
            "Mode",
            ["None", "Traffic", "Kill Zones", "Death Zones", "Loot Zones"],
            horizontal=False,
        )

        st.divider()

        # Timeline (single match only)
        timeline_pct = 100
        if selected_match != "All matches":
            st.header("Timeline")
            timeline_pct = st.slider(
                "Match progress (%)", 0, 100, 100,
                help="Scrub to replay the match from the start"
            )

    # ---- FILTER DATA ----
    if selected_match == "All matches":
        df_view = df_date
        single_match = False
    else:
        df_view = df_date[df_date["match_id_display"] == selected_match].copy()
        single_match = True

        # Apply timeline filter
        if timeline_pct < 100 and len(df_view) > 0:
            ts_vals = df_view["ts"].astype(np.int64)
            ts_min, ts_max = ts_vals.min(), ts_vals.max()
            cutoff = ts_min + int((ts_max - ts_min) * timeline_pct / 100)
            df_view = df_view[ts_vals <= cutoff]

    # ---- MAIN CONTENT ----
    if len(df_view) == 0:
        st.warning("No data for the current selection.")
        return

    map_col, stats_col = st.columns([4, 1])

    with map_col:
        fig = build_figure(
            df_view, selected_map, single_match,
            show_humans, show_bots, show_events, heatmap_mode
        )
        st.plotly_chart(fig, use_container_width=True, config={"scrollZoom": True})

    with stats_col:
        st.subheader("Stats")

        # Timeline info
        if single_match and len(df_view) > 0:
            ts_all  = df_date[df_date["match_id_display"] == selected_match]["ts"]
            ts_view = df_view["ts"]
            total_s   = int((ts_all.max() - ts_all.min()).total_seconds())
            elapsed_s = int((ts_view.max() - ts_view.min()).total_seconds())
            st.caption(
                f"⏱ {elapsed_s // 60}m {elapsed_s % 60}s "
                f"/ {total_s // 60}m {total_s % 60}s"
            )

        render_stats(df_view, selected_match)

        # Legend
        st.divider()
        st.markdown("**Legend**")
        legend_items = [
            ("Human Path", "#3b82f6"),
            ("Bot Path",   "#f97316"),
            ("Kill",       "#ef4444"),
            ("Killed",     "#a855f7"),
            ("BotKill",    "#10b981"),
            ("BotKilled",  "#1d4ed8"),
            ("KilledByStorm", "#06b6d4"),
            ("Loot",       "#facc15"),
        ]
        for label, color in legend_items:
            st.markdown(
                f"<span style='color:{color}'>■</span> {label}",
                unsafe_allow_html=True,
            )


if __name__ == "__main__":
    main()
