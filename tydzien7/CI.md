# Konfiguracja CI

Pipeline jest skonfigurowany w [.github/workflows/testy.yml](.github/workflows/testy.yml).
Uruchamia sie automatycznie przy kazdym `push` oraz `pull_request`.

## Kolejnosc krokow

1. `actions/checkout@v4` pobiera aktualna wersje repozytorium.
2. `actions/setup-python@v5` instaluje Python 3.12 i aktywuje cache Pythona.
3. `pip` instaluje zaleznosci z `requirements.txt`: `pytest`, `pytest-cov` oraz `scipy`.
4. `python -m pytest -q --cov=zespol_F --cov-report=term-missing` uruchamia wszystkie testy jednostkowe, funkcjonalne i niefunkcjonalne oraz raportuje pokrycie kodu `zespol_F.py`.

Wynik pipeline'u jest odczytywany z zakladki **Actions** w GitHub.
Wyjscie niezerowe z pytest zatrzymuje pipeline i oznacza przebieg jako nieudany.

## Weryfikacja niepowodzenia

Do celowej weryfikacji zmieniono oczekiwanie testu
`test_wplac_zwieksza_saldo_i_dopisuje_historie` z salda `10250`
na niepoprawne `10251`. Lokalne uruchomienie testu zakonczylosie niepowodzeniem:
`1 failed`, a pytest wskazal porownanie `Decimal('10250') != Decimal('10251')`.
Nastepnie poprawna wersja asercji zostala przywrocona i caly zestaw ponownie zaliczyl
wszystkie testy.
