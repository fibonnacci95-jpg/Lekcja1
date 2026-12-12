from datetime import date, timedelta
import random
import pandas as pd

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
    """Dodaje n sztuk towaru do kopii DataFrame i aktualizuje datę przyjęcia."""
    nazwa_czyszczona
