"""The v1.0.0 dashboard presentation tokens."""
import streamlit as st

VERSION = "1.0.0"
BLUE = "#0058A3"
YELLOW = "#FFDA1A"
INK = "#172B4D"
MUTED = "#64748B"
POSITIVE = "#16803C"
NEGATIVE = "#C62828"

_STYLE = """
<style>
.st-key-release_header {
  background: #0058A3;
  border-top: 5px solid #FFDA1A;
  border-radius: 0.75rem;
  padding: clamp(0.65rem, 1.2vw, 1rem);
  gap: 0.25rem !important;
}
.st-key-release_header h1 {
  font-size: clamp(1.55rem, 3.2vw, 2.45rem);
  line-height: 1.12;
  padding: 0;
  margin: 0;
}
.st-key-release_header p {
  margin: 0;
}
.st-key-release_header h1, .st-key-release_header p,
.st-key-release_header [data-testid="stCaptionContainer"] {
  color: #FFFFFF;
}
.st-key-retail_kpis [data-testid="stMetric"] {
  background: #FFFFFF;
  border: 1px solid #DCE5EF;
  border-left: 4px solid #0058A3;
  border-radius: 0.65rem;
  padding: 0.65rem 0.8rem;
}
.st-key-retail_kpis [data-testid="stMetricValue"] {
  font-size: clamp(1.05rem, 2vw, 1.65rem);
  font-variant-numeric: tabular-nums;
}
.st-key-retail_kpis [data-testid="stMetricLabel"] p {
  color: #64748B;
}
@media (max-width: 720px) {
  .st-key-retail_kpis [data-testid="stHorizontalBlock"] {
    flex-wrap: wrap;
  }
  .st-key-retail_kpis [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    flex: 1 1 12rem;
    min-width: 0;
  }
}
</style>
"""


def apply_release_style():
    """Apply scoped static CSS without interpolating upload data."""
    st.html(_STYLE)


def release_header(title: str, context: str):
    """Render a consistent product heading and active context."""
    with st.container(key="release_header"):
        if title == "Retail & Services Analytics":
            st.caption(f"Version {VERSION}")
        st.title(title)
        st.write(context)


def demo_notice():
    """Keep the upload warning visible in local and hosted demonstrations."""
    st.warning("Use synthetic or anonymized data in the public demo. Do not upload personal or confidential information.")
