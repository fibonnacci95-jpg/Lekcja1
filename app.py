from datetime import date, timedelta
import streamlit as st
from magazyn import (
    KATEGORIE_DOMYSLNE,
    dostawa,
    generuj_towary,
    przyjecie,
    sortuj_alfabetycznie,
    wydanie,
)

st.set_page_config(
    page_title="Magazyn spożywczy — Etap 1",
    layout="centered",
)

st.title("Magazyn towarów spożywczych")
st.caption(
    "Etap 1: dane wyłącznie w pamięci sesji (bez zapisu do pliku i bez bazy danych) — "
    "kategorie, terminy ważności oraz daty przyjęć, dostaw i wydań."
)

# Generowanie danych tylko raz na aktywną sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

# Dostępne kategorie (domyślne + te, które pojawiły się już w tabeli)
kategorie_w_tabeli = (
    st.session_state["towary"]["kategoria"].dropna().astype(str).unique().tolist()
    if "kategoria" in st.session_state["towary"].columns
    else []
)
wszystkie_kategorie = sorted(set(KATEGORIE_DOMYSLNE + kategorie_w_tabeli))

# Formularz operacji magazynowych (Przyjęcie / Wydanie)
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

    col1, col2 = st.columns(2)
    with col1:
        kategoria = st.selectbox(
            label="Kategoria produktu",
            options=wszystkie_kategorie,
            index=0,
        )
        data_operacji = st.date_input(
            label="Data przyjęcia / wydania",
            value=date.today(),
        )
    with col2:
        termin_waznosci = st.date_input(
            label="Termin ważności",
            value=date.today() + timedelta(days=180),
        )

    zatwierdz = st.form_submit_button("Zatwierdź operację")

if zatwierdz:
    try:
        if operacja == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"],
                nazwa=towar,
                n=int(ilosc),
                kategoria=kategoria,
                termin_waznosci=termin_waznosci,
                data_przyjecia=data_operacji,
            )
            st.success(
                f"Przyjęto {int(ilosc)} szt. ({towar.strip()}) | "
                f"Data: {data_operacji.isoformat()} | Ważność: {termin_waznosci.isoformat()}"
            )
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"],
                nazwa=towar,
                n=int(ilosc),
                data_wydania=data_operacji,
            )
            st.success(
                f"Wydano {int(ilosc)} szt. ({towar.strip()}) | "
                f"Data wydania: {data_operacji.isoformat()}"
            )
    except ValueError as err:
        st.error(str(err))

# Szybka dostawa zbiorcza (osobny formularz poza blokiem st.form)
with st.expander("Dostawa zbiorcza (wiele towarów naraz)"):
    with st.form(key="formularz_dostawa"):
        dostawa_tekst = st.text_area(
            label="Pozycje dostawy (po jednym w linii: Nazwa towaru; ilość; kategoria; RRRR-MM-DD ważności)",
            value=(
                "Mąka pszenna typ 500 (1 kg); 10; Zboża i mąki; "
                f"{(date.today() + timedelta(days=180)).isoformat()}\n"
                "Cukier biały kryształ (1 kg); 5; Artykuły sypkie i cukier; "
                f"{(date.today() + timedelta(days=365)).isoformat()}"
            ),
            height=100,
        )
        data_dostawy = st.date_input(
            label="Data dostawy",
            value=date.today(),
            key="data_dostawy_input",
        )
        zatwierdz_dostawe = st.form_submit_button("Zarejestruj dostawę")

        if zatwierdz_dostawy:
            try:
                pozycje_dostawy: dict[str, int] = {}
                kategorie_dostawy: dict[str, str] = {}
                terminy_dostawy: dict[str, str] = {}

                for nr_linii, linia in enumerate(dostawa_tekst.splitlines(), start=1):
                    linia_cz = linia.strip()
                    if not linia_cz:
                        continue
                    czesci = [c.strip() for c in linia_cz.split(";")]
                    if len(czesci) < 2:
                        raise ValueError(
                            f"Linia {nr_linii}: podaj co najmniej nazwę towaru i ilość po średniku."
                        )
                    nazwa_poz = czesci[0]
                    try:
                        ilosc_poz = int(czesci[1])
                    except ValueError as exc:
                        raise ValueError(
                            f"Linia {nr_linii}: ilość '{czesci[1]}' musi być liczbą całkowitą."
                        ) from exc

                    pozycje_dostawy[nazwa_poz] = ilosc_poz
                    if len(czesci) >= 3 and czesci[2]:
                        kategorie_dostawy[nazwa_poz] = czesci[2]
                    if len(czesci) >= 4 and czesci[3]:
                        terminy_dostawy[nazwa_poz] = czesci[3]

                st.session_state["towary"] = dostawa(
                    st.session_state["towary"],
                    pozycje=pozycje_dostawy,
                    kategorie=kategorie_dostawy,
                    terminy_waznosci=terminy_dostawy,
                    data_dostawy=data_dostawy,
                )
                st.success(
                    f"Zarejestrowano dostawę ({len(pozycje_dostawy)} poz.) z dnia {data_dostawy.isoformat()}."
                )
            except ValueError as err:
                st.error(str(err))

st.subheader("Aktualny stan magazynu")

# Opcje filtrowania i sortowania alfabetycznego
col_f1, col_f2, col_f3 = st.columns([2, 2, 1])
with col_f1:
    filtr_kategorii = st.selectbox(
        label="Filtruj po kategorii",
        options=["Wszystkie"] + wszystkie_kategorie,
        index=0,
    )
with col_f2:
    kolumna_sort = st.selectbox(
        label="Sortuj alfabetycznie po kolumnie",
        options=["nazwa", "kategoria", "termin_waznosci", "data_przyjecia", "data_wydania"],
        index=0,
    )
with col_f3:
    kierunek_sort = st.selectbox(
        label="Kolejność",
        options=["A → Z", "Z → A"],
        index=0,
    )

df_widok = st.session_state["towary"].copy()
if filtr_kategorii != "Wszystkie" and "kategoria" in df_widok.columns:
    df_widok = df_widok[df_widok["kategoria"] == filtr_kategorii]

df_widok = sortuj_alfabetycznie(
    df_widok,
    kolumna=kolumna_sort,
    rosnaco=(kierunek_sort == "A → Z"),
)

st.dataframe(
    df_widok,
    use_container_width=True,
    hide_index=True,
)
