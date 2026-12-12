import random
import pandas as pd

# Lista 7 przykładowych towarów spożywczych w magazynie
TOWARY_SPOZYWCZE: list[str] = [
    "Mąka pszenna typ 500 (1 kg)",
    "Cukier biały kryształ (1 kg)",
    "Olej rzepakowy (1 l)",
    "Ryż biały długoziarnisty (1 kg)",
    "Makaron świderki (500 g)",
    "Konserwa pomidorowa (400 g)",
    "Kawa ziarnista (1 kg)",
]


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Tworzy początkowy DataFrame ze stanami magazynowymi dla towarów spożywczych."""
    rng = random.Random(seed)
    dane = [
        {"nazwa": nazwa, "liczba": int(rng.randint(5, 40))}
        for nazwa in TOWARY_SPOZYWCZE
    ]
    return pd.DataFrame(dane, columns=["nazwa", "liczba"])


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Dodaje n sztuk towaru do kopii DataFrame (dopisywanie nowego przez pd.concat)."""
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba przyjmowanych sztuk musi być większa od 0.")

    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if maska.any():
        # Bezpieczne przypisanie w pandas 3.x bez indeksowania łańcuchowego
        obecna = int(wynik.loc[maska, "liczba"].iloc[0])
        wynik.loc[maska, "liczba"] = obecna + int(n)
        return wynik

    nowy_wiersz = pd.DataFrame(
        [{"nazwa": nazwa_czyszczona, "liczba": int(n)}],
        columns=["nazwa", "liczba"],
    )
    return pd.concat([wynik, nowy_wiersz], ignore_index=True)


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Wydaje n sztuk towaru z kopii DataFrame. Przy stanie 0 wiersz pozostaje."""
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

    wynik.loc[maska, "liczba"] = obecna - int(n)
    return wynik


def dostawa(df: pd.DataFrame, pozycje: dict[str, int]) -> pd.DataFrame:
    """Obsługuje dostawę wielu towarów naraz na kopii DataFrame."""
    wynik = df.copy()
    for nazwa, ilosc in pozycje.items():
        wynik = przyjecie(wynik, nazwa, ilosc)
    return wynik
