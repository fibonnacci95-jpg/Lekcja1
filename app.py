from datetime import date, timedelta
import streamlit as st
from magazyn import (
    KATEGORIE_DOMYSLNE,
    STAWKI_VAT,
    generuj_towary,
    przyjecie,
    sortuj_alfabetycznie,
    wydanie,
)

st.set_page_config(
    page_title="Magazyn spożywczy — Etap 1",
    layout="wide",
)

st.title("Magazyn towarów spożywczych")
st.caption(
    "Etap 1: dane wyłącznie w pamięci sesji (bez zapisu do pliku i bez bazy danych) — "
    "kategorie, terminy ważności, daty operacji, ceny hurt/sklep oraz VAT."
)

if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

df_calosc = st.session_state["towary"]

# Kafelki KPI na górze (wartość zapasu hurt netto / sklep brutto / liczba sztuk)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Liczba pozycji SKU", int(len(df_calosc)))
m2.metric("Łączna liczba sztuk", int(df_calosc["liczba"].sum()))
m3.metric("Wartość hurtowa (netto)", f"{df_calosc['wartosc_hurt_netto'].sum():.2f} zł")
m4.metric("Wartość sklepowa (brutto)", f"{df_calosc['wartosc_sklep_brutto'].sum():.2f} zł")

kategorie_w_tabeli = (
    df_calosc["kategoria"].dropna().astype(str).unique().tolist()
    if "kategoria" in df_calosc.columns
    else []
)
wszystkie_kategorie = sorted(set(KATEGORIE_DOMYSLNE + kategorie_w_tabeli))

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

    col1, col2, col3 = st.columns(3)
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
        vat = st.selectbox(
            label="Stawka VAT (%)",
            options=STAWKI_VAT,
            index=0,
        )
    with col3:
        cena_hurt = st.number_input(
            label="Cena hurtowa netto (zł)",
            min_value=0.0,
            step=0.10,
            value=4.50,
            format="%.2f",
        )
        cena_sklep = st.number_input(
            label="Cena sklepowa brutto (zł)",
            min_value=0.0,
            step=0.10,
            value=6.99,
            format="%.2f",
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
                cena_hurt=float(cena_hurt),
                vat=int(vat),
                cena_sklep=float(cena_sklep),
            )
            st.success(
                f"Przyjęto {int(ilosc)} szt. ({towar.strip()}) | "
                f"Hurt: {float(cena_hurt):.2f} zł netto | VAT {int(vat)}% | "
                f"Sklep: {float(cena_sklep):.2f} zł brutto | Data: {data_operacji.isoformat()}"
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
        st.rerun()
    except ValueError as err:
        st.error(str(err))

st.subheader("Aktualny stan magazynu")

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
        options=[
            "nazwa",
            "kategoria",
            "termin_waznosci",
            "data_przyjecia",
            "data_wydania",
            "status_waznosci",
        ],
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

# Dodatkowe podsumowanie dla prowadzącego / obrony projektu
with st.expander("Podsumowanie wartości wg kategorii"):
    if not df_widok.empty:
        podsumowanie = (
            df_widok.groupby("kategoria", as_index=False)[
                ["liczba", "wartosc_hurt_netto", "wartosc_sklep_brutto", "zysk_potencjalny_netto"]
            ]
            .sum()
            .round(2)
        )
        st.dataframe(podsumowanie, use_container_width=True, hide_index=True)
