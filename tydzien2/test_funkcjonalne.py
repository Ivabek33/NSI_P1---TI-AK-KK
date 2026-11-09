"""
Testy funkcjonalne (czarnoskrzynkowe) dla wybranych metod SUT.

Zakres metod:
* wplac,
* wyplac,
* przelew.

Przypadki wynikaja z klas rownowaznosci, wartosci brzegowych oraz
tablicy decyzyjnej dla wyplaty.
"""

from decimal import Decimal
from pathlib import Path
import sys

import pytest

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from zespol_F import (
    KontoNieIstnieje,
    KontoZablokowane,
    LIMIT_DZIENNY_WYPLAT,
    LIMIT_PRZELEWU,
    BankSystem,
    poprawny_numer,
)


NR_ZRODLOWE = poprawny_numer("123456789")
NR_DOCELOWE = poprawny_numer("000000001")
NR_PUSTE = poprawny_numer("000000002")
NR_NIEISTNIEJACE = poprawny_numer("999999999")


@pytest.fixture
def bank():
    system = BankSystem()
    system.utworz_konto(NR_ZRODLOWE, "Klient zrodlowy", Decimal("10000"))
    system.utworz_konto(NR_DOCELOWE, "Klient docelowy", Decimal("500"))
    system.utworz_konto(NR_PUSTE, "Konto puste", Decimal("0"))
    return system


# Klasy rownowaznosci i wartosci brzegowe: wplac

@pytest.mark.parametrize(
    "kwota, oczekiwane_saldo",
    [
        (Decimal("0.01"), Decimal("10000.01")),
        (Decimal("250"), Decimal("10250")),
        (Decimal("100000000000000000000"), Decimal("100000000000000010000")),
    ],
)
def test_wplac_kwota_z_dodatniej_klasy_rownowaznosci(
    bank, kwota, oczekiwane_saldo
):
    assert bank.wplac(NR_ZRODLOWE, kwota) == oczekiwane_saldo


@pytest.mark.parametrize("kwota", [Decimal("0"), Decimal("-0.01")])
def test_wplac_kwota_niedodatnia_jest_odrzucana(bank, kwota):
    with pytest.raises(ValueError, match="Kwota wplaty musi byc dodatnia"):
        bank.wplac(NR_ZRODLOWE, kwota)


@pytest.mark.parametrize("kwota", ["abc", float("inf")])
def test_wplac_kwota_nieliczbowa_lub_nieskonczona_jest_odrzucana(
    bank, kwota
):
    with pytest.raises(ValueError):
        bank.wplac(NR_ZRODLOWE, kwota)


def test_wplac_na_nieistniejace_konto_jest_odrzucana(bank):
    with pytest.raises(KontoNieIstnieje):
        bank.wplac(NR_NIEISTNIEJACE, Decimal("10"))


# Tablica decyzyjna dla wyplac:
# Z = konto zablokowane, D = kwota dodatnia, S = wystarczajace srodki,
# L = kwota miesci sie w pozostajacym limicie dziennym.

@pytest.mark.parametrize(
    "zablokowane, kwota, oczekiwany_tekst",
    [
        (True, Decimal("100"), str(NR_ZRODLOWE)),
        (False, Decimal("0"), "Kwota wyplaty musi byc dodatnia"),
        (False, Decimal("-1"), "Kwota wyplaty musi byc dodatnia"),
        (False, Decimal("10001"), "Niewystarczajace srodki"),
        (False, LIMIT_DZIENNY_WYPLAT + Decimal("1"),
         "Przekroczono dzienny limit wyplat"),
    ],
)
def test_wyplac_tablica_decyzyjna_odrzuca_nieprawidlowe_kombinacje(
    bank, zablokowane, kwota, oczekiwany_tekst
):
    if zablokowane:
        bank.zablokuj_konto(NR_ZRODLOWE)
        oczekiwany_wyjatek = KontoZablokowane
    else:
        oczekiwany_wyjatek = ValueError

    with pytest.raises(oczekiwany_wyjatek, match=oczekiwany_tekst):
        bank.wyplac(NR_ZRODLOWE, kwota)

    assert bank.konta[NR_ZRODLOWE].saldo == Decimal("10000")


@pytest.mark.parametrize(
    "kwota, oczekiwane_saldo",
    [
        (Decimal("0.01"), Decimal("9999.99")),
        (LIMIT_DZIENNY_WYPLAT, Decimal("5000")),
    ],
)
def test_wyplac_wartosci_graniczne_i_poprawna_kwota(
    bank, kwota, oczekiwane_saldo
):
    assert bank.wyplac(NR_ZRODLOWE, kwota) == oczekiwane_saldo


def test_wyplac_dokladnie_cale_saldo_gdy_miesci_sie_w_limicie(bank):
    bank.konta[NR_ZRODLOWE].saldo = LIMIT_DZIENNY_WYPLAT

    assert bank.wyplac(NR_ZRODLOWE, LIMIT_DZIENNY_WYPLAT) == Decimal("0")


def test_wyplac_odrzuca_nieistniejace_konto(bank):
    with pytest.raises(KontoNieIstnieje):
        bank.wyplac(NR_NIEISTNIEJACE, Decimal("10"))


def test_wyplac_uwzglednia_wczesniejsza_operacje_w_limicie(bank):
    bank.wyplac(NR_ZRODLOWE, Decimal("4999.99"))

    with pytest.raises(ValueError, match="Przekroczono dzienny limit wyplat"):
        bank.wyplac(NR_ZRODLOWE, Decimal("0.02"))


# Klasy rownowaznosci i wartosci brzegowe: przelew

def test_przelew_poprawny_przenosi_srodki(bank):
    assert bank.przelew(NR_ZRODLOWE, NR_DOCELOWE, Decimal("150")) == Decimal(
        "9850"
    )
    assert bank.konta[NR_ZRODLOWE].saldo == Decimal("9850")
    assert bank.konta[NR_DOCELOWE].saldo == Decimal("650")


@pytest.mark.parametrize("kwota", [Decimal("0"), Decimal("-0.01")])
def test_przelew_kwota_niedodatnia_jest_odrzucana(bank, kwota):
    with pytest.raises(ValueError, match="Kwota przelewu musi byc dodatnia"):
        bank.przelew(NR_ZRODLOWE, NR_DOCELOWE, kwota)


def test_przelew_dokladnie_na_granicy_limitu_jest_poprawny(bank):
    konto = bank.konta[NR_ZRODLOWE]
    konto.saldo = LIMIT_DZIENNY_WYPLAT

    bank.przelew(NR_ZRODLOWE, NR_DOCELOWE, LIMIT_DZIENNY_WYPLAT)

    assert konto.saldo == Decimal("0")
    assert bank.konta[NR_DOCELOWE].saldo == Decimal("5500")


def test_przelew_powyzej_limitu_dziennego_jest_odrzucany(bank):
    with pytest.raises(ValueError, match="Przekroczono dzienny limit"):
        bank.przelew(
            NR_ZRODLOWE,
            NR_DOCELOWE,
            LIMIT_DZIENNY_WYPLAT + Decimal("0.01"),
        )


def test_przelew_powyzej_limitu_systemowego_jest_odrzucany(bank):
    konto = bank.konta[NR_ZRODLOWE]
    konto.saldo = LIMIT_PRZELEWU + Decimal("1")

    with pytest.raises(
        ValueError, match="Przelew przekracza dzienny limit systemowy"
    ):
        bank.przelew(
            NR_ZRODLOWE,
            NR_DOCELOWE,
            LIMIT_PRZELEWU + Decimal("0.01"),
        )


@pytest.mark.parametrize(
    "numer_z, numer_do, oczekiwany_tekst",
    [
        (NR_PUSTE, NR_DOCELOWE, "Niewystarczajace srodki"),
        (NR_ZRODLOWE, NR_NIEISTNIEJACE, "Konto"),
        (NR_ZRODLOWE, NR_ZRODLOWE, "to samo konto"),
    ],
)
def test_przelew_klasy_blednych_kont_i_srodkow(
    bank, numer_z, numer_do, oczekiwany_tekst
):
    with pytest.raises((ValueError, KontoNieIstnieje), match=oczekiwany_tekst):
        bank.przelew(numer_z, numer_do, Decimal("10"))


def test_przelew_zablokowane_konto_zrodlowe_jest_odrzucane(bank):
    bank.zablokuj_konto(NR_ZRODLOWE)

    with pytest.raises(KontoZablokowane):
        bank.przelew(NR_ZRODLOWE, NR_DOCELOWE, Decimal("10"))
