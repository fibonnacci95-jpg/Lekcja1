from datetime import date, timedelta
import random
import pandas as pd

# 7 przykładowych towarów spożywczych wraz z kategorią i domyślnym terminem ważności (w dniach od dziś)
TOWARY_SPOZYWCZE: list[dict[str, object]] = [
    {"nazwa": "Mąka pszenna typ 500 (1 kg)", "kategoria": "Zboża i mąki", "dni_waznosci": 180},
    {"nazwa": "Cukier biały kryształ (1 kg)", "kategoria": "Artykuły sypkie i cukier", "dni_waznosci": 365},
    {"nazwa": "Olej rzepakowy (1 l)", "kategoria": "Tłuszcze", "dni_waznosci": 240},
    {"nazwa": "Ryż biały długoziarnisty (1 kg)", "kategoria": "Zboża i mąki", "dni_waznosci": 300},
    {"nazwa": "Makaron świderki (500 g)", "kategoria": "Zboża i mąki", "dni_waznosci": 330},
    {"nazwa": "Konserwa pomidorowa (400 g)", "kategoria": "Konserwy i przetwory", "dni_waznosci": 540},
    {"nazwa": "Kawa ziarnista (1 kg)", "kategoria": "Kawa i herbata", "dni_waznosci": 270},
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
    """Zamienia datę na czytelny tekst RRRR-MM-DD lub zwraca '-' gdy brak."""
    if d is None or d == "" or d == "-":
        return "-"
    if isinstance(d, date):
        return d.isoformat()
    return str(d).strip()


def sortuj_alfabetycznie(
    df: pd.DataFrame,
    kolumna: str = "nazwa",
    rosnaco: bool = True,
) -> pd.DataFrame:
    """Zwraca posortowaną alfabetycznie kopię DataFrame (bez rozróżniania wielkości liter)."""
    if kolumna not in df.columns:
        return df.copy()

    wynik = df.copy()
    # Klucz sortowania w małych literach zapewnia naturalny porządek A-Z
    klucz = wynik[kolumna].astype(str).str.lower()
    wynik = wynik.iloc[klucz.argsort(kind="mergesort")].reset_index(drop=True)
    if not rosnaco:
        wynik = wynik.iloc[::-1].reset_index(drop=True)
    return wynik


def generuj_towary(seed: int = 42, data_bazowa: date | None = None) -> pd.DataFrame:
    """Tworzy początkowy DataFrame z kategoriami, terminem ważności i datami operacji."""
    rng = random.Random(seed)
    dzis = data_bazowa if data_bazowa is not None else date.today()
    dane: list[dict[str, object]] = []

    for poz in TOWARY_SPOZYWCZE:
        nazwa = str(poz["nazwa"])
        kategoria = str(poz["kategoria"])
        dni_waz = int(poz["dni_waznosci"])
        # Losujemy przesunięcie terminu ważności, aby w magazynie były różne daty
        przesuniecie_waz = rng.randint(-15, 60)
        termin = dzis + timedelta(days=dni_waz + przesuniecie_waz)
        data_przyjecia = dzis - timedelta(days=rng.randint(1, 14))

        dane.append(
            {
                "nazwa": nazwa,
                "liczba": int(rng.randint(5, 40)),
                "kategoria": kategoria,
                "termin_waznosci": termin.isoformat(),
                "data_przyjecia": data_przyjecia.isoformat(),
                "data_wydania": "-",
            }
        )

    df = pd.DataFrame(
        dane,
        columns=[
            "nazwa",
            "liczba",
            "kategoria",
            "termin_waznosci",
            "data_przyjecia",
            "data_wydania",
        ],
    )
    return sortuj_alfabetycznie(df, kolumna="nazwa", rosnaco=True)


def przyjecie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    kategoria: str = "Pozostałe spożywcze",
    termin_waznosci: date | str | None = None,
    data_przyjecia: date | str | None = None,
) -> pd.DataFrame:
    """Dodaje n sztuk towaru do kopii DataFrame i aktualizuje datę przyjęcia/dostawy."""
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba przyjmowanych sztuk musi być większa od 0.")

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
        # Bezpieczne przypisanie w pandas 3.x bez indeksowania łańcuchowego
        wynik.loc[maska, "liczba"] = obecna + int(n)
        wynik.loc[maska, "data_przyjecia"] = data_rej
        if termin_waznosci is not None:
            wynik.loc[maska, "termin_waznosci"] = termin_str
        if kategoria:
            wynik.loc[maska, "kategoria"] = kat_czyszczona
        return wynik

    nowy_wiersz = pd.DataFrame(
        [
            {
                "nazwa": nazwa_czyszczona,
                "liczba": int(n),
                "kategoria": kat_czyszczona,
                "termin_waznosci": termin_str,
                "data_przyjecia": data_rej,
                "data_wydania": "-",
            }
        ],
        columns=[
            "nazwa",
            "liczba",
            "kategoria",
            "termin_waznosci",
            "data_przyjecia",
            "data_wydania",
        ],
    )
    return pd.concat([wynik, nowy_wiersz], ignore_index=True)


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
    return wynik


def dostawa(
    df: pd.DataFrame,
    pozycje: dict[str, int],
    kategorie: dict[str, str] | None = None,
    terminy_waznosci: dict[str, date | str] | None = None,
    data_dostawy: date | str | None = None,
) -> pd.DataFrame:
    """Obsługuje dostawę wielu towarów naraz na kopii DataFrame z datą dostawy."""
    if not pozycje:
        raise ValueError("Lista pozycji dostawy jest pusta.")

    wynik = df.copy()
    kat_map = kategorie or {}
    waz_map = terminy_waznosci or {}
    data_dost = data_dostawy if data_dostawy is not None else date.today()

    for nazwa, ilosc in pozycje.items():
        wynik = przyjecie(
            wynik,
            nazwa=nazwa,
            n=ilosc,
            kategoria=kat_map.get(nazwa, "Pozostałe spożywcze"),
            termin_waznosci=waz_map.get(nazwa),
            data_przyjecia=data_dost,
        )
    return wynik
