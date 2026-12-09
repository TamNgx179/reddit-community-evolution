"""Optional Streamlit bridge. Importing graph readers never imports Streamlit."""
from pathlib import Path
from functools import lru_cache


def render_explorer(payload, *, key):
    """Mount locally bundled assets with a stable key and bidirectional selection."""
    # Inline registered assets require no CDN and expose no dataset directory.
    component = _component()
    return component(data=payload, key=key, default={"selection": None},
                     on_selection_change=lambda: None)


@lru_cache(maxsize=1)
def _component():
    import streamlit as st
    assets = Path(__file__).with_name("component") / "assets"
    if not (assets / "explorer.js").is_file():
        raise ValueError("Missing local UI build. Follow docs/COMMUNITY_EXPLORER.md")
    # Streamlit deduplicates registered components by name and source. A Python
    # cache avoids re-registering in the same process after every widget change.
    return st.components.v2.component("community_explorer",
        js=(assets / "explorer.js").read_text(encoding="utf-8"),
        css=(assets / "styles.css").read_text(encoding="utf-8"))
