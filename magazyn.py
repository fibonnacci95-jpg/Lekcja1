from datetime import date, timedelta
import random
import pandas as pd

# Przykładowe stawki VAT dla produktów spożywczych w Polsce (np. 5%, 8%, 23%)
STAWKI_VAT: list[int] = [5, 8, 23]

TOWARY_SPOZYWCZE: list[dict[str, object]] = [
    {
        "nazwa": "Mąka pszenna typ 500 (1 kg)",
        "kategoria": "Zboża i mąki",
        "dni_waznosci": 180,
        "cena_hurt": 2.40,
        "vat": 5,
        "cena_sklep": 3.49,
    },
    {
        "nazwa": "Cukier biały kryształ (1 kg)",
        "kategoria": "Artykuły sypkie i cukier",
        "dni_waznosci": 365,
        "cena_hurt": 2.80,
        "vat": 5,
        "cena_sklep": 3.99,
    },
    {
        "nazwa": "Olej rzepakowy (1 l)",
        "kategoria": "Tłuszcze",
        "dni_waznosci": 240,
        "cena_hurt": 6.20,
        "vat": 5,
        "cena_sklep": 8.99,
    },
    {
        "nazwa": "Ryż biały długoziarnisty (1 kg)",
        "kategoria": "Zboża i mąki",
        "dni_waznosci": 300,
        "cena_hurt": 3.50,
        "vat": 5,
        "cena_sklep": 5.29,
    },
    {
        "nazwa": "Makaron świderki (500 g)",
        "kategoria": "Zboża i mąki",
        "dni_waznosci": 330,
        "cena_hurt": 2.10,
        "vat": 5,
        "cena_sklep": 3.29,
    },
    {
        "nazwa": "Konserwa pomidorowa (400 g)",
        "kategoria": "Konserwy i przetwory",
        "dni_waznosci": 540,
        "cena_hurt": 4.90,
        "vat": 8,
        "cena_sklep": 7.49,
    },
    {
        "nazwa": "Kawa ziarnista (1 kg)",
        "kategoria": "Kawa i herbata",
        "dni_waznosci": 270,
        "cena_hurt": 38.00,
        "vat": 23,
        "cena_sklep": 59.99,
    },
]

KATEGORIE_DOMYSLNE: list[str] = [
    "Zboża i mąki",
    "Artykuły sypkie i cukier",
    "Tłuszcze",
    "Konserwy i przetwory",
    "Kawa i herbata",
    "Nabiał i chłodzone",
    "Pozostałe spożywcze",
]


def _format_daty(d: date | str | None) -> str:
    """Zamienia datę na tekst RRRR-MM-DD lub zwraca '-' gdy brak."""
    if d is None or d == "" or d == "-":
        return "-"
    if isinstance(d, date):
        return d.isoformat()
    return str(d).strip()


def przelicz_finanse(df: pd.DataFrame) -> pd.DataFrame:
    """Przelicza kolumny finansowe i status ważności na kopii DataFrame."""
    wynik = df.copy()
    if wynik.empty:
        return wynik

    liczba_s = pd.to_numeric(wynik["liczba"], errors="coerce").fillna(0).astype(int)
    hurt_s = pd.to_numeric(wynik["cena_hurt"], errors="coerce").fillna(0.0)
    vat_s = pd.to_numeric(wynik["vat"], errors="coerce").fillna(5).astype(int)
    sklep_s = pd.to_numeric(wynik["cena_sklep"], errors="coerce").fillna(0.0)

    # Cena sklepowa netto (przy założeniu, że cena_sklep to cena brutto dla klienta)
    sklep_netto_s = sklep_s / (1.0 + vat_s / 100.0)
    # Marża względem ceny hurtowej (w % na jednostce)
    marza_pct_s = ((sklep_netto_s - hurt_s) / hurt_s.replace(0, pd.NA)) * 100.0
    marza_pct_s = pd.to_numeric(marza_pct_s, errors="coerce").fillna(0.0)

    wynik["liczba"] = liczba_s
    wynik["cena_hurt"] = hurt_s.round(2)
    wynik["vat"] = vat_s
    wynik["cena_sklep"] = sklep_s.round(2)
    wynik["marza_pct"] = marza_pct_s.round(1)
    wynik["wartosc_hurt_netto"] = (liczba_s * hurt_s).round(2)
    wynik["wartosc_sklep_brutto"] = (liczba_s * sklep_s).round(2)
    wynik["zysk_potencjalny_netto"] = ((sklep_netto_s - hurt_s) * liczba_s).round(2)

    dzis = date.today()
    statusy: list[str] = []
    for val in wynik["termin_waznosci"]:
        try:
            d_waz = date.fromisoformat(str(val))
            dni_do_konca = (d_waz - dzis).days
            if dni_do_konca < 0:
                statusy.append("PRZETERMINOWANY")
            elif dni_do_konca <= 14:
                statusy.append("PILNE (<=14 dni)")
            else:
                statusy.append("OK")
        except ValueError:
            statusy.append("BRAK DATY")

    wynik["status_waznosci"] = statusy
    return wynik


def sortuj_alfabetycznie(
    df: pd.DataFrame,
    kolumna: str = "nazwa",
    rosnaco: bool = True,
) -> pd.DataFrame:
    """Zwraca posortowaną alfabetycznie kopię DataFrame."""
    if kolumna not in df.columns:
        return df.copy()

    wynik = df.copy()
    klucz = wynik[kolumna].astype(str).str.lower()
    wynik = wynik.iloc[klucz.argsort(kind="mergesort")].reset_index(drop=True)
    if not rosnaco:
        wynik = wynik.iloc[::-1].reset_index(drop=True)
    return wynik


def generuj_towary(seed: int = 42, data_bazowa: date | None = None) -> pd.DataFrame:
    """Tworzy początkowy DataFrame z kategoriami, ważnością, datami i cenami."""
    rng = random.Random(seed)
    dzis = data_bazowa if data_bazowa is not None else date.today()
    dane: list[dict[str, object]] = []

    for poz in TOWARY_SPOZYWCZE:
        nazwa = str(poz["nazwa"])
        kategoria = str(poz["kategoria"])
        dni_waz = int(poz["dni_waznosci"])
        przesuniecie_waz = rng.randint(-15, 60)
        termin = dzis + timedelta(days=dni_waz + przesuniecie_waz)
        data_przyjecia = dzis - timedelta(days=rng.randint(1, 14))

        hurt_baza = float(poz["cena_hurt"])
        sklep_baza = float(poz["cena_sklep"])
        # Lekka zmienność cen przy powtarzalnym seedzie
        wahanie = 1.0 + rng.uniform(-0.05, 0.05)
        cena_hurt = round(hurt_baza * wahanie, 2)
        cena_sklep = round(sklep_baza * wahanie, 2)

        dane.append(
            {
                "nazwa": nazwa,
                "liczba": int(rng.randint(5, 40)),
                "kategoria": kategoria,
                "termin_waznosci": termin.isoformat(),
                "data_przyjecia": data_przyjecia.isoformat(),
                "data_wydania": "-",
                "cena_hurt": cena_hurt,
                "vat": int(poz["vat"]),
                "cena_sklep": cena_sklep,
            }
        )

    df = pd.DataFrame(dane)
    df = przelicz_finanse(df)
    return sortuj_alfabetycznie(df, kolumna="nazwa", rosnaco=True)


def przyjecie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    kategoria: str = "Pozostałe spożywcze",
    termin_waznosci: date | str | None = None,
    data_przyjecia: date | str | None = None,
    cena_hurt: float = 5.0,
    vat: int = 5,
    cena_sklep: float = 7.99,
) -> pd.DataFrame:
    """Dodaje n sztuk towaru do kopii DataFrame i aktualizuje datę oraz parametry cenowe."""
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba przyjmowanych sztuk musi być większa od 0.")
    if cena_hurt < 0 or cena_sklep < 0:
        raise ValueError("Cena hurtowa i sklepowa nie mogą być ujemne.")
    if vat not in (0, 5, 8, 23):
        raise ValueError("Nieobsługiwana stawka VAT. Wybierz 0, 5, 8 lub 23%.")

    wynik = df.copy()
    data_rej = _format_daty(data_przyjecia if data_przyjecia is not None else date.today())
    termin_str = _format_daty(
        termin_waznosci
        if termin_waznosci is not None
        else (date.today() + timedelta(days=180))
    )
    kat_czyszczona = (kategoria or "Pozostałe spożywcze").strip()

    maska = wynik["nazwa"] == nazwa_czyszczona
    if maska.any():
        obecna = int(wynik.loc[maska, "liczba"].iloc[0])
        wynik.loc[maska, "liczba"] = obecna + int(n)
        wynik.loc[maska, "data_przyjecia"] = data_rej
        wynik.loc[maska, "cena_hurt"] = round(float(cena_hurt), 2)
        wynik.loc[maska, "vat"] = int(vat)
        wynik.loc[maska, "cena_sklep"] = round(float(cena_sklep), 2)
        if termin_waznosci is not None:
            wynik.loc[maska, "termin_waznosci"] = termin_str
        if kategoria:
            wynik.loc[maska, "kategoria"] = kat_czyszczona
        return przelicz_finanse(wynik)

    nowy_wiersz = pd.DataFrame(
        [
            {
                "nazwa": nazwa_czyszczona,
                "liczba": int(n),
                "kategoria": kat_czyszczona,
                "termin_waznosci": termin_str,
                "data_przyjecia": data_rej,
                "data_wydania": "-",
                "cena_hurt": round(float(cena_hurt), 2),
                "vat": int(vat),
                "cena_sklep": round(float(cena_sklep), 2),
            }
        ]
    )
    polaczone = pd.concat([wynik, nowy_wiersz], ignore_index=True)
    return przelicz_finanse(polaczone)


def wydanie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    data_wydania: date | str | None = None,
) -> pd.DataFrame:
    """Wydaje n sztuk towaru z kopii DataFrame i zapisuje datę wydania. Przy stanie 0 wiersz zostaje."""
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba wydawanych sztuk musi być większa od 0.")

    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if not maska.any():
        raise ValueError(f"Towar '{nazwa_czyszczona}' nie istnieje w magazynie.")

    obecna = int(wynik.loc[maska, "liczba"].iloc[0])
    if int(n) > obecna:
        raise ValueError(
            f"Za mało towaru '{nazwa_czyszczona}': dostępnych {obecna} szt., żądano {n} szt."
        )

    data_wyd = _format_daty(data_wydania if data_wydania is not None else date.today())
    wynik.loc[maska, "liczba"] = obecna - int(n)
    wynik.loc[maska, "data_wydania"] = data_wyd
    return przelicz_finanse(wynik)
