import html
import time
from textwrap import dedent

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


def number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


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
        index=default_index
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