"""
Testy niefunkcjonalne (obciążenie i współbieżność) SUT zespołu F.
Zajęcia projektowe nr 5, blok P3.
"""

from decimal import Decimal
from pathlib import Path
import sys
import threading
import time

import pytest

# Poprawne ustawienie ścieżki, aby testy w podkatalogu widziały główny moduł zespol_F.py
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from zespol_F import BankSystem, poprawny_numer


def test_wspolbieznosci_wplaty():
    """
    Zadanie 1: Test współbieżności dla metody wplac.
    Wiele wątków wykonuje operację równocześnie na tym samym koncie.
    """
    bank = BankSystem()
    nr_konta = poprawny_numer("1234567895")
    bank.utworz_konto(nr_konta, "Konto Współbieżne", Decimal("0"))

    liczba_watkow = 100
    kwota_wplaty = Decimal("10")

    def wykonaj_wplate():
        bank.wplac(nr_konta, kwota_wplaty)

    watki = [threading.Thread(target=wykonaj_wplate) for _ in range(liczba_watkow)]

    for w in watki:
        w.start()
    for w in watki:
        w.join()

    # Oczekiwane saldo końcowe przy pełnej spójności (zabezpieczonej RLock w SUT)
    oczekiwane_saldo = kwota_wplaty * liczba_watkow
    assert bank.konta[nr_konta].saldo == oczekiwane_saldo


def test_wspolbieznosci_wielokrotne_uruchomienie():
    """
    Zadanie 2: Wielokrotne uruchomienie testu współbieżności (20 razy)
    w celu oceny powtarzalności i stabilności wyników.
    """
    liczba_iteracji = 20
    liczba_watkow = 50

    for i in range(liczba_iteracji):
        bank = BankSystem()
        nr_konta = poprawny_numer("111111111")
        bank.utworz_konto(nr_konta, f"Konto Test {i}", Decimal("0"))

        watki = [
            threading.Thread(target=lambda: bank.wplac(nr_konta, Decimal("10")))
            for _ in range(liczba_watkow)
        ]

        for w in watki:
            w.start()
        for w in watki:
            w.join()

        assert bank.konta[nr_konta].saldo == Decimal("500")


def test_obciazeniowy_i_porownanie_wydajnosci(capsys):
    """
    Zadania 3, 4 i 5: Test obciążeniowy, porównanie czasu wykonania
    sekwencyjnie i równolegle oraz wyznaczenie przepustowości (operacje/s).
    """
    bank = BankSystem()
    nr_konta_sek = poprawny_numer("222222222")
    nr_konta_rown = poprawny_numer("333333333")
    bank.utworz_konto(nr_konta_sek, "Sekwencyjny", Decimal("0"))
    bank.utworz_konto(nr_konta_rown, "Równoległy", Decimal("0"))

    # Liczba operacji (dla 10 000 operacji można zwiększyć, 
    # 1000 zapewnia szybkie wykonanie w testach automatycznych)
    liczba_operacji = 10000
    kwota = Decimal("1")

    # 1. Wariant sekwencyjny
    start_sek = time.perf_counter()
    for _ in range(liczba_operacji):
        bank.wplac(nr_konta_sek, kwota)
    czas_sek = time.perf_counter() - start_sek
    
    przepustowosc_sek = liczba_operacji / czas_sek if czas_sek > 0 else 0

    # 2. Wariant równoległy (wieloma wątkami)
    watki = [
        threading.Thread(target=lambda: bank.wplac(nr_konta_rown, kwota))
        for _ in range(liczba_operacji)
    ]

    start_rown = time.perf_counter()
    for w in watki:
        w.start()
    for w in watki:
        w.join()
    czas_rown = time.perf_counter() - start_rown

    przepustowosc_rown = liczba_operacji / czas_rown if czas_rown > 0 else 0

    # Asercje poprawnego stanu salda
    assert bank.konta[nr_konta_sek].saldo == Decimal(str(liczba_operacji))
    assert bank.konta[nr_konta_rown].saldo == Decimal(str(liczba_operacji))

    # Wypisanie raportu konsolowego widocznego przy uruchomieniu pytest z flagą -s
    with capsys.disabled():
        print(f"\n\n--- WYNIKI TESTÓW OBCIĄŻENIOWYCH ({liczba_operacji} operacji) ---")
        print(f"Sekwencyjnie: Czas = {czas_sek:.6f} s | Przepustowość = {przepustowosc_sek:.2f} op/s")
        print(f"Równolegle:   Czas = {czas_rown:.6f} s | Przepustowość = {przepustowosc_rown:.2f} op/s")
        print("-" * 65)