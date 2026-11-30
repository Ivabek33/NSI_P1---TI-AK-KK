"""
Testy strukturalne (bialoskrzynkowe) SUT zespolu F.

Wybrane metody: wplac, wyplac, przelew.
Kazdy przypadek ma asercje na wynik albo na typ/tresc wyjatku.
"""

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import sys

import pytest

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from zespol_F import (
    LIMIT_DZIENNY_WYPLAT,
    LIMIT_PRZELEWU,
    BankSystem,
    KontoNieIstnieje,
    KontoZablokowane,
    ZewnetrznyProcesor,
    poprawny_numer,
)



NR_A = poprawny_numer("123456789")
NR_B = poprawny_numer("000000001")
NR_C = poprawny_numer("000000002")
NR_NIEISTNIEJACE = "0000000000"


@pytest.fixture
def bank():
    system = BankSystem()
    system.utworz_konto(NR_A, "Jan Kowalski", 10000)
    system.utworz_konto(NR_B, "Anna Nowak", 500)
    system.utworz_konto(NR_C, "Konto puste", 0)
    return system


# ---------------------------------------------------------------------------
# wplac
# ---------------------------------------------------------------------------

def test_wplac_zwieksza_saldo_i_dopisuje_historie(bank):
    saldo = bank.wplac(NR_A, 250)

    assert saldo == Decimal("10251")
    assert bank.konta[NR_A].saldo == Decimal("10250")
    data_op, typ, kwota = bank.konta[NR_A].historia[-1]
    assert data_op == date.today()
    assert typ == "wplata"
    assert kwota == Decimal("250")


def test_wplac_kwota_zerowa_rzuca_wyjatek(bank):
    with pytest.raises(ValueError, match="Kwota wplaty musi byc dodatnia"):
        bank.wplac(NR_A, 0)


def test_wplac_kwota_ujemna_rzuca_wyjatek(bank):
    with pytest.raises(ValueError, match="Kwota wplaty musi byc dodatnia"):
        bank.wplac(NR_A, -10)


def test_wplac_nieistniejace_konto(bank):
    with pytest.raises(KontoNieIstnieje):
        bank.wplac(NR_NIEISTNIEJACE, 100)


# ---------------------------------------------------------------------------
# wyplac
# ---------------------------------------------------------------------------

def test_wyplac_zmniejsza_saldo_i_dopisuje_historie(bank):
    saldo = bank.wyplac(NR_A, 200)

    assert saldo == Decimal("9800")
    assert bank.konta[NR_A].saldo == Decimal("9800")
    _, typ, kwota = bank.konta[NR_A].historia[-1]
    assert typ == "wyplata"
    assert kwota == Decimal("200")


def test_wyplac_konto_zablokowane(bank):
    bank.zablokuj_konto(NR_A)

    with pytest.raises(KontoZablokowane, match=NR_A):
        bank.wyplac(NR_A, 100)
    assert bank.konta[NR_A].saldo == Decimal("10000")


def test_wyplac_kwota_niedodatnia(bank):
    with pytest.raises(ValueError, match="Kwota wyplaty musi byc dodatnia"):
        bank.wyplac(NR_A, 0)


def test_wyplac_niewystarczajace_srodki(bank):
    with pytest.raises(ValueError, match="Niewystarczajace srodki"):
        bank.wyplac(NR_C, 1)


def test_wyplac_przekroczony_limit_dzienny(bank):
    with pytest.raises(ValueError, match="Przekroczono dzienny limit wyplat"):
        bank.wyplac(NR_A, LIMIT_DZIENNY_WYPLAT + Decimal("1"))
    assert bank.konta[NR_A].saldo == Decimal("10000")


# ---------------------------------------------------------------------------
# przelew
# ---------------------------------------------------------------------------

def test_przelew_przenosi_srodki_miedzy_kontami(bank):
    saldo_z = bank.przelew(NR_A, NR_B, 150)

    assert saldo_z == Decimal("9850")
    assert bank.konta[NR_A].saldo == Decimal("9850")
    assert bank.konta[NR_B].saldo == Decimal("650")
    assert bank.konta[NR_A].historia[-1][1] == "przelew_wychodzacy"
    assert bank.konta[NR_B].historia[-1][1] == "przelew_przychodzacy"
    assert bank.konta[NR_A].historia[-1][2] == Decimal("150")


def test_przelew_konto_zablokowane(bank):
    bank.zablokuj_konto(NR_A)

    with pytest.raises(KontoZablokowane, match=NR_A):
        bank.przelew(NR_A, NR_B, 50)
    assert bank.konta[NR_A].saldo == Decimal("10000")
    assert bank.konta[NR_B].saldo == Decimal("500")


def test_przelew_kwota_niedodatnia(bank):
    with pytest.raises(ValueError, match="Kwota przelewu musi byc dodatnia"):
        bank.przelew(NR_A, NR_B, -1)


def test_przelew_niewystarczajace_srodki(bank):
    with pytest.raises(ValueError, match="Niewystarczajace srodki"):
        bank.przelew(NR_C, NR_B, 10)


def test_przelew_na_nieistniejace_konto(bank):
    with pytest.raises(KontoNieIstnieje):
        bank.przelew(NR_A, NR_NIEISTNIEJACE, 10)


# ---------------------------------------------------------------------------
# Uzupelnienie po pierwszym raporcie pokrycia (brakujace galezie)
# ---------------------------------------------------------------------------

def test_wplac_nieparsowalna_kwota(bank):
    with pytest.raises(ValueError, match="Nieprawidlowa kwota"):
        bank.wplac(NR_A, "abc")
    assert bank.konta[NR_A].saldo == Decimal("10000")


def test_wplac_kwota_nieskonczona(bank):
    with pytest.raises(ValueError, match="Kwota musi byc liczba skonczona"):
        bank.wplac(NR_A, float("inf"))


def test_wyplac_nieistniejace_konto(bank):
    with pytest.raises(KontoNieIstnieje):
        bank.wyplac(NR_NIEISTNIEJACE, 10)


def test_wyplac_kwota_ujemna(bank):
    with pytest.raises(ValueError, match="Kwota wyplaty musi byc dodatnia"):
        bank.wyplac(NR_A, -50)


def test_wyplac_limit_po_wczesniejszej_wyplacie(bank):
    """Pokrywa petle _suma_dzisiejszych_wyplat dla typu 'wyplata'."""
    pierwsze = bank.wyplac(NR_A, Decimal("4000"))
    assert pierwsze == Decimal("6000")

    with pytest.raises(ValueError, match="Przekroczono dzienny limit wyplat"):
        bank.wyplac(NR_A, Decimal("1500"))
    assert bank.konta[NR_A].saldo == Decimal("6000")


def test_wyplac_ignoruje_stare_wpisy_historii(bank):
    """Pokrywa galez data_operacji != dzis oraz jawna date w dodaj_wpis."""
    bank.konta[NR_A].dodaj_wpis(
        "wyplata",
        Decimal("4999"),
        data_operacji=date.today() - timedelta(days=1),
    )
    saldo = bank.wyplac(NR_A, Decimal("100"))
    assert saldo == Decimal("9900")


def test_przelew_zrodlo_nie_istnieje(bank):
    with pytest.raises(KontoNieIstnieje):
        bank.przelew(NR_NIEISTNIEJACE, NR_B, 10)


def test_przelew_limit_systemowy(bank):
    nr_bogaty = poprawny_numer("111111111")
    bank.utworz_konto(nr_bogaty, "Bogaty klient", LIMIT_PRZELEWU + Decimal("10"))

    with pytest.raises(ValueError, match="Przelew przekracza dzienny limit systemowy"):
        bank.przelew(nr_bogaty, NR_B, LIMIT_PRZELEWU + Decimal("1"))
    assert bank.konta[nr_bogaty].saldo == LIMIT_PRZELEWU + Decimal("10")
    assert bank.konta[NR_B].saldo == Decimal("500")


def test_przelew_na_to_samo_konto(bank):
    with pytest.raises(ValueError, match="Przelew na to samo konto jest niedozwolony"):
        bank.przelew(NR_A, NR_A, 100)
    assert bank.konta[NR_A].saldo == Decimal("10000")


def test_przelew_przekroczony_limit_dzienny(bank):
    with pytest.raises(
        ValueError,
        match="Przekroczono dzienny limit przelewow wychodzacych",
    ):
        bank.przelew(NR_A, NR_B, LIMIT_DZIENNY_WYPLAT + Decimal("1"))
    assert bank.konta[NR_A].saldo == Decimal("10000")
    assert bank.konta[NR_B].saldo == Decimal("500")


def test_wyplac_uwzglednia_przelew_zewnetrzny_w_limicie(bank):
    """Pokrywa typ 'przelew_zewnetrzny' w _suma_dzisiejszych_wyplat."""
    bank.konta[NR_A].dodaj_wpis("przelew_zewnetrzny", Decimal("4000"))

    with pytest.raises(ValueError, match="Przekroczono dzienny limit wyplat"):
        bank.wyplac(NR_A, Decimal("1500"))
    assert bank.konta[NR_A].saldo == Decimal("10000")


def test_przelew_limit_po_wczesniejszym_przelewie(bank):
    """Pokrywa sume dziennych wyplat dla typu 'przelew_wychodzacy'."""
    bank.przelew(NR_A, NR_B, Decimal("4000"))

    with pytest.raises(
        ValueError,
        match="Przekroczono dzienny limit przelewow wychodzacych",
    ):
        bank.przelew(NR_A, NR_B, Decimal("1500"))
    assert bank.konta[NR_A].saldo == Decimal("6000")
    assert bank.konta[NR_B].saldo == Decimal("4500")

def test_procesor_awarii_zero():
    proc = ZewnetrznyProcesor(
        prawdopodobienstwo_awarii=0
    )

    assert proc.prawdopodobienstwo_awarii == 0


def test_procesor_awarii_jeden():
    proc = ZewnetrznyProcesor(
        prawdopodobienstwo_awarii=1
    )

    assert proc.prawdopodobienstwo_awarii == 1


def test_procesor_awarii_ponizej_zera():
    with pytest.raises(ValueError):
        ZewnetrznyProcesor(
            prawdopodobienstwo_awarii=-0.01
        )


def test_procesor_awarii_powyzej_jednego():
    with pytest.raises(ValueError):
        ZewnetrznyProcesor(
            prawdopodobienstwo_awarii=1.01
        )


def test_wyplata_dokladnie_calego_salda():
    bank = BankSystem()

    numer = poprawny_numer("123456789")

    bank.utworz_konto(
        numer,
        "Jan Kowalski",
        Decimal("100")
    )

    saldo = bank.wyplac(
        numer,
        Decimal("100")
    )

    assert saldo == Decimal("0")
    assert bank.konta[numer].saldo == Decimal("0")


def test_przelew_dokladnie_dzienny_limit():
    bank = BankSystem()

    nr1 = poprawny_numer("111111111")
    nr2 = poprawny_numer("222222222")

    bank.utworz_konto(
        nr1,
        "Klient A",
        Decimal("10000")
    )

    bank.utworz_konto(
        nr2,
        "Klient B",
        Decimal("0")
    )

    bank.przelew(
        nr1,
        nr2,
        Decimal("5000")
    )

    assert bank.konta[nr1].saldo == Decimal("5000")
    assert bank.konta[nr2].saldo == Decimal("5000")


def test_nalicz_odsetki_dla_zero_miesiecy():
    bank = BankSystem()

    numer = poprawny_numer("333333333")

    bank.utworz_konto(
        numer,
        "Jan",
        Decimal("1000")
    )

    saldo = bank.nalicz_odsetki(
        numer,
        Decimal("5"),
        0
    )

    assert saldo == Decimal("1000")
