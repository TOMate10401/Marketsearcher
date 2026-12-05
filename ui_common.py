import hashlib
from datetime import datetime
from io import BytesIO

import requests
import streamlit as st

from checker import price_changed
from constants import HEADERS
from favorites import add_favorite, item_key, remove_favorite, save_favorites


@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_image_bytes(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code == 200 and resp.content:
            return resp.content
    except requests.RequestException:
        pass
    return None


def load_image_bytes(url):
    if not url:
        return None
    data = _fetch_image_bytes(url)
    return BytesIO(data) if data else None


def fav_button_key(key):
    return hashlib.md5(key.encode("utf-8")).hexdigest()


def render_title_link(title, link, star=False):
    title = (title or "").strip() or "(ohne Titel)"
    safe_title = title.replace("[", "(").replace("]", ")")
    title_str = f"{'\u2b50 ' if star else ''}{safe_title}"
    if link:
        st.markdown(f"**[{title_str}]({link})**")
    else:
        st.markdown(f"**{title_str}**")


def render_item_body(item, is_favorite, gone=False):
    """Bild, Titel, Distanz, Preis und Zustand einer Item-Karte."""
    if gone:
        st.caption("Nicht mehr verf\u00fcgbar")
    img = None if gone else load_image_bytes(item.get("image_url"))
    if img:
        st.image(img)

    render_title_link(
        item.get("title"), item.get("link") if not gone else "", star=is_favorite
    )

    if item.get("distance"):
        st.caption(item["distance"])

    if gone:
        st.markdown(f"~~{item.get('price', '')}~~")
    else:
        current_price = item.get("current_price") or ""
        if current_price and price_changed(
            item.get("price_value"), item.get("current_price_value")
        ):
            st.markdown(f"\U0001f4b0 **{current_price}**")
            st.caption(f"Zuletzt gespeicherter Preis: {item.get('price', '')}")
        elif item.get("price"):
            st.markdown(f"\U0001f4b0 **{item['price']}**")

    if item.get("condition"):
        st.caption(item["condition"])


def render_fav_toggle(item, favorites):
    """Stern-Button zum (De-)Favorisieren. Liefert, ob das Item Favorit ist."""
    key = item_key(item)
    is_favorite = key in favorites
    if st.button(
        "\u2605" if is_favorite else "\u2606",
        key=f"fav-{fav_button_key(key)}",
        use_container_width=True,
    ):
        if is_favorite:
            remove_favorite(st.session_state.favorites, item)
        else:
            add_favorite(
                st.session_state.favorites,
                item,
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            )
        save_favorites(st.session_state.favorites)
        st.rerun()
    return is_favorite
