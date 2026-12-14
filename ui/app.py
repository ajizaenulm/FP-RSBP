"""Jalankan dari root dengan streamlit run ui/app.py atau streamlit run app.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
from ui.page_input import inputs
from ui.page_recommend import recommend
from ui.page_explain import show_team
from ui.page_simulation import render_simulation_page
from src.neo4j_client import snapshot


def main():
    st.set_page_config(page_title="RSBP · Tim proyek", layout="wide")
    st.title("Pembentukan tim proyek")
    st.caption(
        "Profil sintetis. Cakupan kompetensi tidak menjamin keberhasilan proyek."
    )
    try:
        with st.sidebar:
            ds, p, limit, absent = inputs()
        snap = snapshot(ds, p.id, absent, limit)
        search, ev, sim = st.tabs(
            ["Rekomendasi", "Evaluasi dan graf", "Simulasi absensi"]
        )
        with search:
            recommend(ds, p, limit, absent)
        with ev:
            options = [
                k
                for k, v in ds.teams.items()
                if v.project == p.id and len(v.members) <= limit
            ]
            choice = st.selectbox(
                "Tim contoh",
                options + ["manual"],
                format_func=lambda k: (
                    "Pilih sendiri" if k == "manual" else ds.teams[k].name
                ),
            )
            default = [] if choice == "manual" else list(ds.teams[choice].members)
            team = st.multiselect(
                "Anggota",
                p.eligible,
                default=default,
                max_selections=limit,
                key=f"eval:{p.id}:{limit}:{choice}",
            )
            if len(team) > limit:
                st.error("Tim melampaui batas anggota.")
            elif team:
                show_team(ds, p, team, absent, snap)
            else:
                st.info("Pilih satu tim untuk melihat dukungan.")
        with sim:
            members = st.multiselect(
                "Anggota tim",
                p.eligible,
                default=team[:limit],
                max_selections=limit,
                key=f"sim:{p.id}:{limit}:{tuple(team)}",
            )
            if members:
                render_simulation_page(snap, members)
            else:
                st.info("Pilih anggota yang ingin disimulasikan.")
    except ValueError as exc:
        st.error(str(exc))


if __name__ == "__main__":
    main()
