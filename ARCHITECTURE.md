# Architecture

## Tech Stack

| Layer | Choice | Why |
|-------|--------|-----|
| Frontend + Backend | Streamlit | Single Python file ships a full interactive web app; no frontend/backend split needed for this tool's complexity |
| Visualization | Plotly (graph_objects) | Native image overlay support for minimap background; interactive zoom/pan; heatmap contours built-in |
| Data | pandas + pyarrow | Parquet reading is first-class; vectorized operations for coordinate conversion |
| Image processing | Pillow | Resize 4320×4320 minimap images to 1024×1024 and encode as base64 for Plotly |
| Hosting | Streamlit Community Cloud | Free tier, deploys directly from GitHub, no infra to manage |

## Data Flow

```
player_data/
  February_10/ ... February_14/
    {user_id}_{match_id}.nakama-0   ← parquet files
         │
         ▼
  pd.read_parquet()
  decode event bytes → str
  detect is_bot (numeric user_id = bot)
  tag date from folder name
         │
         ▼
  _add_pixel_coords()
    for each map_id group:
      u = (x - origin_x) / scale
      v = (z - origin_z) / scale
      px = u × 1024
      py = (1 - v) × 1024        ← Y-flip
         │
         ▼
  @st.cache_data DataFrame (all 89k rows in memory)
         │
         ▼
  Sidebar filters → sliced DataFrame
         │
         ▼
  build_figure()
    layout_image (minimap as base64 PNG)
    + Scatter traces (human lines / bot lines / event markers)
    + Histogram2dContour (heatmap overlay)
         │
         ▼
  st.plotly_chart() → browser
```

## Coordinate Mapping

The README documents exact conversion parameters per map:

```
u = (world_x - origin_x) / scale        # 0–1 UV space
v = (world_z - origin_z) / scale

pixel_x = u × img_width
pixel_y = (1 - v) × img_height          # Y flipped: image origin is top-left
```

| Map | Scale | Origin X | Origin Z |
|-----|-------|----------|----------|
| AmbroseValley | 900 | -370 | -473 |
| GrandRift | 581 | -290 | -290 |
| Lockdown | 1000 | -500 | -500 |

The minimap images are 4320×4320px on disk; we resize to 1024×1024 before embedding to keep page load fast. The UV formula is resolution-independent so accuracy is preserved.

## Assumptions Made

| Ambiguity | Decision |
|-----------|----------|
| `ts` column represents match-elapsed milliseconds stored as epoch timestamp | Sort and diff within a match_id for relative timeline; do not interpret as wall-clock time |
| Bot detection | README says numeric user_id = bot. Applied `str(user_id).isdigit()` check. |
| No Lockdown minimap documented size | Same 1024×1024 target; same coordinate formula |
| February 14 is partial day | Included as-is; labeled "February_14" in date filter |
| "All matches" aggregate view | Too many line traces would freeze the browser; show scatter points instead of paths |

## Major Tradeoffs

| Decision | Alternative | Why we chose this |
|----------|-------------|-------------------|
| Streamlit | React + deck.gl | Streamlit ships in hours not days; deck.gl is overkill for 89k rows |
| In-memory DataFrame (all data loaded) | Server-side filtering / DuckDB | 89k rows × 8 columns ≈ 15 MB RAM; trivially fits in memory |
| Plotly Histogram2dContour for heatmap | Scipy KDE → numpy array → go.Heatmap | Contour approach is simpler, no extra dependency, looks clean |
| Path lines only for single-match view | Lines for all views | Rendering 1000+ line traces in aggregate crashes the browser |
| Base64 minimap in Plotly layout_image | Serving images as static files | Avoids separate static server; works on Streamlit Cloud out of the box |
