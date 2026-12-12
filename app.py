import streamlit as st
from magazyn import generuj_towary, przyjecie, wydanie

st.set_page_config(
    page_title="Magazyn spożywczy — Etap 1",
    layout="centered",
)

st.title("Magazyn towarów spożywczych")
st.caption("Etap 1: dane wyłącznie w pamięci sesji (bez pliku i bez bazy danych).")

# Generowanie danych tylko raz na aktywną sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

# Formularz operacji magazynowych (przyjęcie / wydanie)
with st.form(key="formularz_magazyn"):
    towar = st.text_input(
        label="Towar",
        placeholder="np. Mąka pszenna typ 500 (1 kg) lub Herbata czarna (100 g)",
    )
    ilosc = st.number_input(
        label="Ilość",
        min_value=1,
        step=1,
        value=1,
    )
    operacja = st.radio(
        label="Operacja",
        options=["Przyjęcie", "Wydanie"],
        horizontal=True,
    )
    zatwierdz = st.form_submit_button("Zatwierdź operację")

if zatwierdz:
    try:
        if operacja == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"], towar, int(ilosc)
            )
            st.success(f"Przyjęto {int(ilosc)} szt. towaru: {towar.strip()}")
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"], towar, int(ilosc)
            )
            st.success(f"Wydano {int(ilosc)} szt. towaru: {towar.strip()}")
    except ValueError as err:
        st.error(str(err))

st.subheader("Aktualny stan magazynu")
st.dataframe(
    st.session_state["towary"],
    use_container_width=True,
    hide_index=True,
)
