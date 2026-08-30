import html
import json
import time
from datetime import date, datetime
from textwrap import dedent

import pydeck as pdk
import requests
import streamlit as st


# ============================================================
# CONFIGURATION
# ============================================================

API_BASE_URL = "http://127.0.0.1:8000"


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="FortyGuard | Thermal Risk Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def render_html(content):
    """Render custom HTML without Markdown indentation ambiguity."""
    normalized_content = " ".join(dedent(content).split())
    st.markdown(
        normalized_content,
        unsafe_allow_html=True
    )


def api_get(endpoint, timeout=10, retries=1):
    last_error = None

    for attempt in range(retries + 1):
        try:
            response = requests.get(
                f"{API_BASE_URL}{endpoint}",
                timeout=timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            last_error = error
            if attempt < retries:
                time.sleep(0.25)

    raise last_error


def api_post(endpoint, payload, timeout=370):
    """Post a user-requested live analysis and preserve useful API errors."""
    response = requests.post(
        f"{API_BASE_URL}{endpoint}",
        json=payload,
        timeout=timeout,
    )
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text or f"HTTP {response.status_code}"
        raise RuntimeError(f"HTTP {response.status_code}: {detail}")
    try:
        return response.json()
    except ValueError as error:
        raise RuntimeError("The FortyGuard API returned invalid JSON.") from error


def parse_aoi(value):
    """Validate the coordinate-ring form accepted by POST /analyze."""
    try:
        polygon = json.loads(value)
    except json.JSONDecodeError as error:
        raise ValueError("AOI must be valid JSON containing coordinate pairs.") from error
    if not isinstance(polygon, list) or len(polygon) < 4:
        raise ValueError("AOI must contain at least four coordinate pairs.")
    if any(not isinstance(point, list) or len(point) != 2 for point in polygon):
        raise ValueError("Each AOI point must be [longitude, latitude].")
    if polygon[0] != polygon[-1]:
        raise ValueError("The AOI polygon must be closed (first and last points match).")
    return polygon


def live_dashboard_data(live_result):
    """Adapt a completed reusable-pipeline result to the existing dashboard data."""
    analysis = live_result.get("analysis", {})
    if not isinstance(analysis, dict) or not analysis.get("available"):
        return None
    decisions = analysis.get("decision_analysis", {})
    decision_list = decisions.get("all_decisions", [])
    distribution = decisions.get("decision_distribution", {})
    if not isinstance(decision_list, list) or not isinstance(distribution, dict):
        return None
    return {
        "summary": {
            "tiles_processed": len(decision_list),
            "immediate_alerts": distribution.get("IMMEDIATE_ALERT", 0),
            "high_priority": distribution.get("HIGH_PRIORITY_MONITORING", 0),
            "enhanced_monitoring": distribution.get("ENHANCED_MONITORING", 0),
            "normal_monitoring": distribution.get("NORMAL_MONITORING", 0),
        },
        "tiles": decision_list,
        "top_tiles": decisions.get("top_risk_tiles", []),
        "alerts": [tile for tile in decision_list if tile.get("priority") == "CRITICAL"],
        "risk_map_data": analysis.get("enriched_geojson", {"type": "FeatureCollection", "features": []}),
        "system_info": {
            "data_source": "Live FortyGuard analysis",
            "activity_id": live_result.get("activity_id"),
        },
    }


def number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


# ============================================================
# MAP HELPERS
# ============================================================

def collect_coordinates(coordinates):
    """
    Recursively collect [longitude, latitude] pairs
    from GeoJSON coordinates.
    """

    points = []

    if not isinstance(coordinates, list):
        return points

    # A single [longitude, latitude] coordinate
    if (
        len(coordinates) >= 2
        and isinstance(coordinates[0], (int, float))
        and isinstance(coordinates[1], (int, float))
    ):
        points.append(
            (
                float(coordinates[0]),
                float(coordinates[1])
            )
        )

        return points

    # Nested Polygon / MultiPolygon coordinates
    for item in coordinates:

        points.extend(
            collect_coordinates(item)
        )

    return points


def get_map_bounds(features):
    """
    Calculate geographic bounds from all GeoJSON features.
    """

    points = []

    for feature in features:

        geometry = feature.get(
            "geometry",
            {}
        )

        coordinates = geometry.get(
            "coordinates",
            []
        )

        points.extend(
            collect_coordinates(
                coordinates
            )
        )

    if not points:

        return None

    longitudes = [
        point[0]
        for point in points
    ]

    latitudes = [
        point[1]
        for point in points
    ]

    return {
        "min_longitude": min(longitudes),
        "max_longitude": max(longitudes),
        "min_latitude": min(latitudes),
        "max_latitude": max(latitudes),
    }


def get_map_view_state(features):
    """
    Calculate a map center and zoom level from
    the actual FortyGuard GeoJSON bounds.
    """

    bounds = get_map_bounds(
        features
    )

    # Safe fallback
    if bounds is None:

        return pdk.ViewState(
            latitude=0,
            longitude=0,
            zoom=2
        )

    min_lon = bounds["min_longitude"]
    max_lon = bounds["max_longitude"]

    min_lat = bounds["min_latitude"]
    max_lat = bounds["max_latitude"]

    center_longitude = (
        min_lon + max_lon
    ) / 2

    center_latitude = (
        min_lat + max_lat
    ) / 2

    longitude_span = (
        max_lon - min_lon
    )

    latitude_span = (
        max_lat - min_lat
    )

    largest_span = max(
        longitude_span,
        latitude_span
    )

    # Choose zoom according to geographic extent.
    if largest_span < 0.01:
        zoom = 13

    elif largest_span < 0.03:
        zoom = 12

    elif largest_span < 0.08:
        zoom = 11

    elif largest_span < 0.2:
        zoom = 10

    elif largest_span < 1:
        zoom = 8

    else:
        zoom = 5

    return pdk.ViewState(
        latitude=center_latitude,
        longitude=center_longitude,
        zoom=zoom,
        pitch=0,
        bearing=0
    )

# ============================================================
# CUSTOM CSS
# ============================================================

render_html(
    """
    <style>

    .stApp {
        background: #0b0f14;
    }

    section[data-testid="stSidebar"] {
        background: #11161d;
        border-right: 1px solid #252c35;
    }

    .forty-header {
        padding: 12px 0 24px;
    }

    .forty-title {
        font-size: 38px;
        font-weight: 800;
        margin-bottom: 4px;
    }

    .forty-subtitle {
        color: #8e99a8;
        font-size: 16px;
    }

    .status-online,
    .status-offline {
        display: inline-block;
        padding: 6px 12px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 700;
    }

    .status-online {
        background: #123b2b;
        color: #42e695;
    }

    .status-offline {
        background: #451d22;
        color: #ff6b6b;
    }

    .metric-card,
    .info-box {
        background: #11161d;
        border: 1px solid #252c35;
        border-radius: 10px;
        padding: 20px;
    }

    .metric-card {
        min-height: 130px;
    }

    .metric-label {
        color: #8e99a8;
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    .metric-value {
        font-size: 34px;
        font-weight: 800;
        margin-top: 12px;
    }

    .metric-description {
        color: #687483;
        font-size: 12px;
        margin-top: 4px;
    }

    .alert-card {
        background: #15191f;
        border: 1px solid #4a272b;
        border-left: 4px solid #ff4d4d;
        border-radius: 10px;
        padding: 14px;
        margin-bottom: 10px;
    }

    .alert-title {
        font-size: 18px;
        font-weight: 700;
    }

    .critical-text {
        color: #ff5c5c;
        font-weight: 700;
    }

    .section-title {
        font-size: 23px;
        font-weight: 750;
        margin: 10px 0 18px;
    }

    .footer {
        color: #596574;
        text-align: center;
        padding: 30px 0 10px;
        font-size: 12px;
    }

    </style>
    """
)


# ============================================================
# LOAD API DATA
# ============================================================

try:

    summary = api_get("/risk-summary")

    tiles = api_get("/tiles").get(
        "tiles",
        []
    )

    top_tiles = api_get("/top-risk").get(
        "top_risk_tiles",
        []
    )

    alerts = api_get("/alerts").get(
        "alerts",
        []
    )

    system_info = api_get("/info")

    risk_map_data = api_get(
        "/risk-map"
    )

    api_online = True

except requests.RequestException as error:

    api_online = False

    st.error(
        "Unable to connect to the FortyGuard API."
    )

    st.code(
        str(error)
    )

    st.info(
        f"Start FastAPI at {API_BASE_URL} "
        "before opening the dashboard."
    )

    st.stop()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    render_html(
        """
        <div style="font-size:27px;font-weight:800;margin-bottom:5px;">
            🛡️ FortyGuard
        </div>
        """
    )

    st.caption(
        "Thermal Risk Intelligence"
    )

    st.divider()

    st.markdown("### System")

    if api_online:
        st.success("● API ONLINE")
    else:
        st.error("● API OFFLINE")

    st.divider()

    st.markdown("### Navigation")

    render_html(
        """
        <a href="#system-overview">Overview</a><br>
        <a href="#spatial-risk-map">Spatial Risk Map</a><br>
        <a href="#active-alerts">Active Alerts</a><br>
        <a href="#top-risk-areas">Top Risk Areas</a><br>
        <a href="#tile-investigation">Tile Investigation</a><br>
        <a href="#temperature-intelligence">
            Temperature Intelligence
        </a><br>
        <a href="#system-information">System Information</a>
        """
    )

    st.divider()

    st.markdown("### Data Mode")

    data_mode = st.radio(
        "Dashboard data source",
        ("Demo / Validated 8-Hour Dataset", "Live FortyGuard Analysis"),
        key="data_mode",
        label_visibility="collapsed",
    )

    if st.button(
        "🔄 Refresh Dashboard",
        use_container_width=True
    ):
        st.rerun()


# ============================================================
# HEADER
# ============================================================

render_html(
    """
    <div class="forty-header">
        <div class="forty-title">
            🛡️ FORTYGUARD
        </div>

        <div class="forty-subtitle">
            Thermal Risk Intelligence &amp;
            Monitoring Platform
        </div>
    </div>
    """
)


_, status_column = st.columns(
    [5, 1]
)

with status_column:

    render_html(
        '<div class="status-online">● SYSTEM ONLINE</div>'
    )


# ============================================================
# NEW LIVE ANALYSIS
# ============================================================

st.divider()

render_html(
    '<div class="section-title">New FortyGuard Analysis</div>'
)

st.caption(
    "Submit only when you need a new live heatmap. The validated 8-hour dataset remains available as the demo mode."
)

with st.form("live_analysis_form", clear_on_submit=False):

    default_aoi = json.dumps(
        [
            [-74.0158, 40.7057], [-74.0033, 40.7057],
            [-74.0033, 40.7181], [-74.0158, 40.7181],
            [-74.0158, 40.7057],
        ],
        indent=2,
    )

    aoi_text = st.text_area(
        "Polygon / AOI (JSON coordinate ring)",
        value=default_aoi,
        height=160,
        help="Use [longitude, latitude] pairs and repeat the first pair at the end.",
    )
    form_col1, form_col2, form_col3, form_col4 = st.columns(4)
    with form_col1:
        start_date = st.date_input("Start date", value=date(2024, 7, 15))
    with form_col2:
        start_time = st.time_input("Start time", value=datetime.strptime("17:00", "%H:%M").time())
    with form_col3:
        analytic_type = st.selectbox("Analytic type", ("tcm",))
    with form_col4:
        granularity = st.number_input("Granularity", min_value=1, value=100, step=1)
    run_live_analysis = st.form_submit_button("RUN ANALYSIS", use_container_width=True)

if run_live_analysis:
    try:
        payload = {
            "polygon_aoi": parse_aoi(aoi_text),
            "start_date": start_date.isoformat(),
            "start_time": start_time.strftime("%H:%M"),
            "analytic_type": analytic_type,
            "granularity": int(granularity),
        }
        with st.spinner("Submitting to FortyGuard and waiting for processing…"):
            result = api_post("/analyze", payload)
        if not result.get("success"):
            raise RuntimeError("The API did not confirm a successful analysis.")
        st.session_state["live_analysis_result"] = result
        st.session_state["data_mode"] = "Live FortyGuard Analysis"
        st.success(f"Completed — activity ID: {result.get('activity_id', 'unknown')}")
    except (ValueError, RuntimeError, requests.RequestException) as error:
        st.error(f"Live analysis failed: {error}")

live_result = st.session_state.get("live_analysis_result")
if data_mode == "Live FortyGuard Analysis" and live_result:
    adapted_live_data = live_dashboard_data(live_result)
    if adapted_live_data:
        summary = adapted_live_data["summary"]
        tiles = adapted_live_data["tiles"]
        top_tiles = adapted_live_data["top_tiles"]
        alerts = adapted_live_data["alerts"]
        risk_map_data = adapted_live_data["risk_map_data"]
        system_info = adapted_live_data["system_info"]
        st.info(f"Displaying live analysis {live_result.get('activity_id', '')}.")
    else:
        message = live_result.get("analysis", {}).get(
            "reason",
            "The live result could not be processed into risk data.",
        )
        st.warning(
            f"Live heatmap completed, but the dashboard remains in validated demo mode: {message}"
        )
elif data_mode == "Live FortyGuard Analysis":
    st.info("Run a new FortyGuard analysis to populate live dashboard data. The validated demo data remains displayed.")


# ============================================================
# SYSTEM OVERVIEW
# ============================================================

render_html(
    '<div id="system-overview" class="section-title">'
    'System Overview'
    '</div>'
)


tiles_processed = int(
    number(
        summary.get(
            "tiles_processed"
        )
    )
)

immediate_alerts = int(
    number(
        summary.get(
            "immediate_alerts"
        )
    )
)

high_priority = int(
    number(
        summary.get(
            "high_priority"
        )
    )
)

enhanced_monitoring = int(
    number(
        summary.get(
            "enhanced_monitoring"
        )
    )
)

normal_monitoring = int(
    number(
        summary.get(
            "normal_monitoring"
        )
    )
)


metrics = [
    (
        "Total Tiles",
        tiles_processed,
        "Thermal monitoring zones",
        "#f4f7fb"
    ),
    (
        "Critical Alerts",
        immediate_alerts,
        "Immediate intervention required",
        "#ff5c5c"
    ),
    (
        "High Risk",
        high_priority,
        "Increased monitoring required",
        "#ffb347"
    ),
    (
        "Normal",
        normal_monitoring,
        "Normal monitoring",
        "#42e695"
    ),
]


metric_columns = st.columns(4)

for column, (
    label,
    value,
    description,
    color
) in zip(
    metric_columns,
    metrics
):

    with column:

        render_html(
            f"""
            <div class="metric-card">

                <div class="metric-label">
                    {label}
                </div>

                <div class="metric-value"
                     style="color:{color};">
                    {value}
                </div>

                <div class="metric-description">
                    {description}
                </div>

            </div>
            """
        )


# ============================================================
# RISK DISTRIBUTION
# ============================================================

st.divider()

analytics_col1, analytics_col2 = st.columns(
    [3, 2]
)


with analytics_col1:

    render_html(
        '<div class="section-title">'
        'Risk Distribution'
        '</div>'
    )

    st.bar_chart(
        {
            "Critical": immediate_alerts,
            "High": high_priority,
            "Enhanced": enhanced_monitoring,
            "Normal": normal_monitoring,
        },
        height=300,
    )


with analytics_col2:

    render_html(
        '<div class="section-title">'
        'System Status'
        '</div>'
    )

    render_html(
        f"""
        <div class="info-box">

            <b>API Status</b><br>
            🟢 Connected

            <br><br>

            <b>Tiles Processed</b><br>
            {tiles_processed}

            <br><br>

            <b>Active Alerts</b><br>
            {len(alerts)}

            <br><br>

            <b>Data Source</b><br>
            {html.escape(
                str(
                    system_info.get(
                        "data_source",
                        "Unknown"
                    )
                )
            )}

        </div>
        """
    )


# ============================================================
# SPATIAL THERMAL RISK MAP
# ============================================================

st.divider()

render_html(
    '<div id="spatial-risk-map" '
    'class="section-title">'
    '🗺️ Spatial Thermal Risk Map'
    '</div>'
)

st.caption(
    "FortyGuard thermal risk classification across "
    "the monitored geographic tiles."
)


# --------------------------------------------------------
# Get GeoJSON features
# --------------------------------------------------------

map_features = risk_map_data.get(
    "features",
    []
)


if map_features:

    # --------------------------------------------------------
    # Add visualization color to each feature
    # --------------------------------------------------------

    visual_features = []

    for feature in map_features:

        properties = feature.get(
            "properties",
            {}
        )

        risk_level = str(
            properties.get(
                "risk_level",
                "LOW"
            )
        ).upper()


        # -----------------------------------------------
        # Risk-based colors
        # -----------------------------------------------

        if risk_level == "CRITICAL":

            fill_color = [
                255,
                60,
                60,
                190
            ]

            line_color = [
                255,
                40,
                40,
                230
            ]

        elif risk_level == "HIGH":

            fill_color = [
                255,
                170,
                50,
                180
            ]

            line_color = [
                255,
                145,
                30,
                220
            ]

        elif risk_level == "MEDIUM":

            fill_color = [
                255,
                220,
                60,
                170
            ]

            line_color = [
                235,
                190,
                30,
                210
            ]

        else:

            fill_color = [
                60,
                200,
                120,
                140
            ]

            line_color = [
                50,
                160,
                100,
                190
            ]


        enriched_properties = {
            **properties,

            "fill_color": fill_color,

            "line_color": line_color
        }


        visual_features.append(
            {
                "type": "Feature",

                "geometry": feature.get(
                    "geometry"
                ),

                "properties":
                    enriched_properties
            }
        )


    # --------------------------------------------------------
    # Build GeoJSON
    # --------------------------------------------------------

    visual_geojson = {
        "type": "FeatureCollection",

        "features":
            visual_features
    }


    # --------------------------------------------------------
    # Create GeoJSON layer
    # --------------------------------------------------------

    risk_layer = pdk.Layer(
        "GeoJsonLayer",

        data=visual_geojson,

        pickable=True,

        stroked=True,

        filled=True,

        extruded=False,

        wireframe=True,

        get_fill_color=
            "properties.fill_color",

        get_line_color=
            "properties.line_color",

        get_line_width=2,

        auto_highlight=True,

        highlight_color=[
            255,
            255,
            255,
            220
        ]
    )


    # --------------------------------------------------------
    # Map view
    # --------------------------------------------------------

    view_state = get_map_view_state(
        visual_features
    )


    # --------------------------------------------------------
    # Tooltip
    # --------------------------------------------------------

    tooltip = {
        "html": """
        <div style="font-family: Arial;">

            <div style="
                font-size:16px;
                font-weight:700;
                margin-bottom:8px;
            ">
                🛡️ Tile {tile_id}
            </div>

            <b>Risk Level:</b>
            {risk_level}
            <br/>

            <b>Risk Score:</b>
            {risk_score}
            <br/>

            <b>Peak Temperature:</b>
            {peak_temperature} °C
            <br/>

            <b>Temperature Change:</b>
            {temperature_change} °C
            <br/>

            <b>Decision:</b>
            {decision}
            <br/>

            <b>Priority:</b>
            {priority}

        </div>
    """,

        "style": {
            "backgroundColor": "#11161d",
            "color": "#ffffff",
            "fontSize": "13px",
            "padding": "10px"
        }
    }


    # --------------------------------------------------------
    # Display map
    # --------------------------------------------------------

    st.pydeck_chart(
        pdk.Deck(
            layers=[risk_layer],

            initial_view_state=view_state,

            tooltip=tooltip,

            map_style=None
        ),

        use_container_width=True
    )


    # --------------------------------------------------------
    # Map legend
    # --------------------------------------------------------

    st.markdown("### Risk Legend")

    legend_columns = st.columns(4)


    with legend_columns[0]:

        st.markdown(
            "🔴 **CRITICAL**"
        )


    with legend_columns[1]:

        st.markdown(
            "🟠 **HIGH**"
        )


    with legend_columns[2]:

        st.markdown(
            "🟡 **MEDIUM**"
        )


    with legend_columns[3]:

        st.markdown(
            "🟢 **LOW**"
        )


    # ============================================================
    # MAP TILE SELECTION
    # ============================================================

    st.markdown("---")

    st.markdown(
        "### 🧭 Investigate a Map Tile"
    )

    map_tile_ids = sorted(
        int(
            feature.get(
                "properties",
                {}
            ).get(
                "tile_id"
            )
        )
        for feature in map_features
        if feature.get(
            "properties",
            {}
        ).get(
            "tile_id"
        ) is not None
    )

    if map_tile_ids:

        selected_map_tile = st.selectbox(
            "Select a tile from the spatial map",
            map_tile_ids,
            key="map_tile_selector"
        )

        selected_map_feature = next(
            (
                feature
                for feature in map_features
                if feature.get(
                    "properties",
                    {}
                ).get(
                    "tile_id"
                ) == selected_map_tile
            ),
            None
        )

        if selected_map_feature:

            properties = selected_map_feature.get(
                "properties",
                {}
            )

            c1, c2, c3, c4 = st.columns(4)

            with c1:

                st.metric(
                    "Tile",
                    properties.get(
                        "tile_id",
                        "N/A"
                    )
                )

            with c2:

                st.metric(
                    "Risk",
                    properties.get(
                        "risk_level",
                        "UNKNOWN"
                    )
                )

            with c3:

                st.metric(
                    "Risk Score",
                    properties.get(
                        "risk_score",
                        0
                    )
                )

            with c4:

                st.metric(
                    "Peak Temperature",
                    f"{number(
                        properties.get(
                            "peak_temperature"
                        )
                    ):.2f} °C"
                )

    else:

        st.info(
            "No map tile IDs are available."
        )


else:

    st.warning(
        "No geographic tile data was returned "
        "by the FortyGuard API."
    )


# ============================================================
# ACTIVE ALERTS
# ============================================================

st.divider()

render_html(
    '<div id="active-alerts" class="section-title">'
    '🚨 Active Critical Alerts'
    '</div>'
)


if alerts:

    st.caption(
        f"{len(alerts)} critical alert(s) "
        "requiring immediate attention"
    )

    for alert in alerts:

        tile_id = alert.get(
            "tile_id",
            "Unknown"
        )

        risk_level = alert.get(
            "risk_level",
            "UNKNOWN"
        )

        score = alert.get(
            "risk_score",
            0
        )

        peak = number(
            alert.get(
                "peak_temperature"
            )
        )

        change = number(
            alert.get(
                "temperature_change"
            )
        )

        decision = alert.get(
            "decision",
            "UNKNOWN"
        )

        action = alert.get(
            "recommended_action",
            "No action available"
        )

        with st.container(
            border=True
        ):

            c1, c2, c3, c4, c5 = st.columns(
                [1.8, 1.0, 1.4, 1.4, 1.5]
            )

            with c1:

                st.markdown(
                    f"**🔴 Tile {tile_id}**"
                )

                st.markdown(
                    f"""
                    <span class="critical-text">
                        {html.escape(str(risk_level))}
                    </span>
                    """,
                    unsafe_allow_html=True
                )

            with c2:

                st.metric(
                    "Score",
                    score
                )

            with c3:

                st.metric(
                    "Peak",
                    f"{peak:.2f} °C"
                )

            with c4:

                st.metric(
                    "Change",
                    f"{change:+.2f} °C"
                )

            with c5:

                st.write("**Decision**")

                st.code(
                    str(decision),
                    language=None
                )

            st.caption(
                "Recommended Action: "
                + str(action)
            )

else:

    st.success(
        "No critical alerts currently detected."
    )


# ============================================================
# TOP RISK AREAS
# ============================================================

st.divider()

render_html(
    '<div id="top-risk-areas" class="section-title">'
    '🔥 Top Risk Areas'
    '</div>'
)


table_rows = [

    {
        "Rank": rank,

        "Tile": tile.get(
            "tile_id",
            "N/A"
        ),

        "Risk": tile.get(
            "risk_level",
            "UNKNOWN"
        ),

        "Score": tile.get(
            "risk_score",
            0
        ),

        "Peak °C": round(
            number(
                tile.get(
                    "peak_temperature"
                )
            ),
            2
        ),

        "Change °C": round(
            number(
                tile.get(
                    "temperature_change"
                )
            ),
            2
        ),

        "Decision": tile.get(
            "decision",
            "UNKNOWN"
        ),
    }

    for rank, tile in enumerate(
        top_tiles[:10],
        start=1
    )
]


st.dataframe(
    table_rows,
    width="stretch",
    hide_index=True
)


# ============================================================
# TILE INVESTIGATION
# ============================================================

st.divider()

render_html(
    '<div id="tile-investigation" class="section-title">'
    '🔎 Tile Investigation'
    '</div>'
)


tile_ids = sorted(
    tile.get("tile_id")
    for tile in tiles
    if tile.get("tile_id") is not None
)


if tile_ids:

    # --------------------------------------------------------
    # Automatically select the highest-risk tile
    # --------------------------------------------------------

    default_tile = None

    if top_tiles:

        default_tile = top_tiles[0].get(
            "tile_id"
        )

    if default_tile in tile_ids:

        default_index = tile_ids.index(
            default_tile
        )

    else:

        default_index = 0


    selected_tile_id = st.selectbox(
    "Select a tile",
    tile_ids,
    index=(
        tile_ids.index(selected_map_tile)
        if "selected_map_tile" in locals()
        and selected_map_tile in tile_ids
        else default_index
    )
)


    # --------------------------------------------------------
    # Fetch selected tile
    # --------------------------------------------------------

    selected_tile = next(
        (
            tile
            for tile in tiles
            if tile.get("tile_id") == selected_tile_id
        ),
        None
    )

    try:
        selected_tile = api_get(
            f"/tiles/{selected_tile_id}",
            retries=1
        )
    except requests.RequestException as error:
        if selected_tile is None:
            st.error(
                "Unable to load the selected tile from the FortyGuard API."
            )
            st.code(str(error))
        else:
            st.warning(
                "The tile detail request timed out; showing the latest loaded tile data."
            )


    if selected_tile:

        st.markdown(
            "### Tile Overview"
        )

        # ----------------------------------------------------
        # Primary metrics
        # ----------------------------------------------------

        detail_columns = st.columns(4)

        detail_metrics = [

            (
                "Risk Level",
                selected_tile.get(
                    "risk_level",
                    "UNKNOWN"
                )
            ),

            (
                "Risk Score",
                selected_tile.get(
                    "risk_score",
                    0
                )
            ),

            (
                "Peak Temperature",
                f"{number(
                    selected_tile.get(
                        "peak_temperature"
                    )
                ):.4f} °C"
            ),

            (
                "Temperature Change",
                f"{number(
                    selected_tile.get(
                        "temperature_change"
                    )
                ):+.4f} °C"
            ),
        ]


        for column, (
            label,
            value
        ) in zip(
            detail_columns,
            detail_metrics
        ):

            column.metric(
                label,
                value
            )


        # ----------------------------------------------------
        # Decision Information
        # ----------------------------------------------------

        st.markdown(
            "### Decision"
        )

        render_html(
            f"""
            <div class="info-box">

                <b>Tile ID:</b>
                {selected_tile.get("tile_id")}

                <br><br>

                <b>Decision:</b>
                {html.escape(
                    str(
                        selected_tile.get(
                            "decision",
                            "UNKNOWN"
                        )
                    )
                )}

                <br><br>

                <b>Priority:</b>
                {html.escape(
                    str(
                        selected_tile.get(
                            "priority",
                            "UNKNOWN"
                        )
                    )
                )}

                <br><br>

                <b>Recommended Action:</b>
                {html.escape(
                    str(
                        selected_tile.get(
                            "recommended_action",
                            "No action available"
                        )
                    )
                )}

            </div>
            """
        )


        # ----------------------------------------------------
        # Risk Reasons
        # ----------------------------------------------------

        reasons = selected_tile.get(
            "reasons",
            []
        )

        if reasons:

            st.markdown(
                "### Risk Reasons"
            )

            reason_values = (
                reasons
                if isinstance(
                    reasons,
                    list
                )
                else [reasons]
            )

            for reason in reason_values:

                st.write(
                    f"• {reason}"
                )


        # ====================================================
        # TEMPERATURE INTELLIGENCE
        # ====================================================

        render_html(
            '<div id="temperature-intelligence" '
            'class="section-title">'
            '🌡️ Temperature Intelligence'
            '</div>'
        )

        intelligence_columns = st.columns(5)

        intelligence = [

            (
                "Minimum",
                selected_tile.get(
                    "minimum_temperature"
                )
            ),

            (
                "Maximum",
                selected_tile.get(
                    "maximum_temperature",
                    selected_tile.get(
                        "peak_temperature"
                    )
                )
            ),

            (
                "Mean",
                selected_tile.get(
                    "mean_temperature"
                )
            ),

            (
                "Total Change",
                selected_tile.get(
                    "temperature_change",
                    selected_tile.get(
                        "total_change"
                    )
                )
            ),

            (
                "Maximum Rise",
                selected_tile.get(
                    "maximum_rise"
                )
            ),
        ]


        for column, (
            label,
            value
        ) in zip(
            intelligence_columns,
            intelligence
        ):

            numeric_value = number(
                value
            )

            if label in (
                "Total Change",
                "Maximum Rise"
            ):

                formatted = (
                    f"{numeric_value:+.4f} °C"
                )

            else:

                formatted = (
                    f"{numeric_value:.4f} °C"
                )

            column.metric(
                label,
                formatted
            )


        # ----------------------------------------------------
        # 8-HOUR TEMPERATURE TREND
        # ----------------------------------------------------

        temperatures = selected_tile.get(
            "temperatures",
            []
        )

        if temperatures:

            st.markdown(
                "### 8-Hour Temperature Trend"
            )

            st.line_chart(
                temperatures,
                height=300
            )

        else:

            st.info(
                "No hourly temperature series "
                "is available for this tile."
            )

else:

    st.info(
        "No tile data is available for investigation."
    )


# ============================================================
# SYSTEM INFORMATION
# ============================================================

st.divider()

render_html(
    '<div id="system-information" '
    'class="section-title">'
    'System Information'
    '</div>'
)


pipeline = system_info.get(
    "analysis_pipeline",
    []
)


render_html(
    f"""
    <div class="info-box">

        <b>System:</b>
        {html.escape(
            str(
                system_info.get(
                    "system",
                    "FortyGuard"
                )
            )
        )}

        <br><br>

        <b>Version:</b>
        {html.escape(
            str(
                system_info.get(
                    "version",
                    "Unknown"
                )
            )
        )}

        <br><br>

        <b>Data Source:</b>
        {html.escape(
            str(
                system_info.get(
                    "data_source",
                    "Unknown"
                )
            )
        )}

        <br><br>

        <b>Pipeline:</b>
        {html.escape(
            " → ".join(
                map(
                    str,
                    pipeline
                )
            )
        )}

    </div>
    """
)


# ============================================================
# FOOTER
# ============================================================

render_html(
    """
    <div class="footer">

        FORTYGUARD • Thermal Risk Intelligence Platform
        <br>

        Automated Thermal Monitoring •
        Risk Detection • Decision Support

    </div>
    """
)
