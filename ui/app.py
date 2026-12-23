"""Jalankan dari folder proyek dengan python -m streamlit run ui/app.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import streamlit as st
from ui.presentation import PROJECTS, go, reset
from ui.page_input import configure
from ui.page_recommend import compare
from ui.page_simulation import simulate


def main():
    st.set_page_config(page_title="Pemilihan tim proyek · RSBP", layout="wide")
    st.html(Path(__file__).with_name("style.css"))
    brand, action = st.columns([4, 1], vertical_alignment="center")
    brand.html(
        """<div class='brand'><i class="mark" aria-hidden="true"></i><b>Pemilihan tim proyek</b><span>RSBP &nbsp; / &nbsp; Informatika ITS</span></div>"""
    )
    action.button(
        "Mulai ulang", key="reset", on_click=reset, icon=":material/restart_alt:"
    )
    step = st.session_state.get("stage", 1)
    if step == 1:
        configure()
        return
    # Tetap pertahankan pengaturan awal saat widget langkah pertama tidak terlihat.
    for key in list(st.session_state):
        if key.startswith("cfg_") or key in ("source", "custom-skills"):
            st.session_state[key] = st.session_state[key]
    case = st.session_state.case
    st.html(
        f"<div class='summary'>{PROJECTS.get(case.pid,'Proyek pilihan')} &nbsp; · &nbsp; {len(case.pool)} karyawan tersedia &nbsp; · &nbsp; Maksimal {case.limit} anggota &nbsp; · &nbsp; {case.record['source']}</div>"
    )
    if step == 2:
        compare(case)
    else:
        simulate(case)
    with st.container(horizontal=True):
        st.button(
            "Ubah proyek", key="project", on_click=go, args=(1,), icon=":material/tune:"
        )
        if step == 3:
            st.button(
                "Bandingkan tim",
                key="back",
                on_click=go,
                args=(2,),
                icon=":material/arrow_back:",
            )


if __name__ == "__main__":
    main()
