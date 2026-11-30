# Raport testów funkcjonalnych - zajęcia projektowe nr 4

## Zakres

Analizie poddano trzy publiczne metody `BankSystem`:

| Metoda | Cel |
|---|---|
| `wplac(numer, kwota)` | dopisanie dodatniej kwoty do salda |
| `wyplac(numer, kwota)` | wypłata z kontrolą blokady, salda i limitu dziennego |
| `przelew(numer_z, numer_do, kwota)` | transfer środków między dwoma kontami |

Testy są czarnoskrzynkowe: wynik oceniany jest przez publiczny rezultat
metody, wyjątek i obserwowalną zmianę salda/historii.

## Klasy równoważności

### `wplac`

| Parametr | Klasy poprawne | Klasy niepoprawne |
|---|---|---|
| `numer` | istniejące konto | konto nieistniejące |
| `kwota` | dodatnia skończona liczba, w tym bardzo mała i bardzo duża | zero, liczba ujemna, tekst, nieskończoność |

Wartości brzegowe kwoty: `-0.01`, `0`, `0.01`.

### `wyplac`

| Parametr/warunek | Klasy poprawne | Klasy niepoprawne |
|---|---|---|
| status konta | aktywne | zablokowane |
| kwota | dodatnia | zero lub ujemna |
| saldo | kwota nie większa od salda | kwota większa od salda |
| limit dzienny | suma wypłat `<= 5000` | suma wypłat `> 5000` |

Wartości brzegowe: `0.01`, kwota równa całemu saldu, `5000`,
`5000.01` oraz druga wypłata przekraczająca limit o `0.01`.

### `przelew`

| Parametr/warunek | Klasy poprawne | Klasy niepoprawne |
|---|---|---|
| konta | istniejące, różne konto źródłowe i docelowe | konto nieistniejące, to samo konto |
| konto źródłowe | aktywne | zablokowane |
| kwota | dodatnia, w saldzie i w limitach | zero, ujemna, ponad saldo, ponad limit |

Wartości brzegowe: `0`, `-0.01`, `0.01`, kwota równa limitowi
dziennemu `5000`, `5000.01` oraz limit systemowy `1000000.01`.

## Tablica decyzyjna dla `wyplac`

`Z` oznacza konto zablokowane, `D` dodatnią kwotę, `S` wystarczające
saldo, a `L` kwotę mieszczącą się w pozostałym limicie.

| Reguła | Z | D | S | L | Oczekiwany wynik |
|---|---:|---:|---:|---:|---|
| W1 | tak | - | - | - | `KontoZablokowane` |
| W2 | nie | nie | - | - | `ValueError` - niedodatnia kwota |
| W3 | nie | tak | nie | - | `ValueError` - brak środków |
| W4 | nie | tak | tak | nie | `ValueError` - limit dzienny |
| W5 | nie | tak | tak | tak | wypłata wykonana |

Myślnik oznacza, że wcześniejszy warunek przesądza o wyniku. Reguły
W1-W5 są pokryte w `test_funkcjonalne.py`.

## Zestaw testów i wyniki

Plik [test_funkcjonalne.py](./test_funkcjonalne.py) zawiera testy dla
wszystkich wymienionych klas oraz wartości brzegowych. Testy obejmują
także brak konta, brak środków, blokadę konta, limity i niezmienność
salda po odrzuconej operacji.

Uruchomienie:

```text
pytest tydzien2/test_funkcjonalne.py
```

## Niezgodności z dokumentacją

Nie stwierdzono niezgodności pomiędzy obserwowanym zachowaniem a
kontraktami i komunikatami wyjątków opisanymi w kodzie SUT dla
wybranych metod.

## Testy funkcjonalne niewykryte przez testy strukturalne

Poniższe przypadki są dodatkowym pokryciem funkcjonalnym względem
istniejącego pliku `test_strukturalne.py`:

| Test funkcjonalny | Dodatkowy przypadek |
|---|---|
| `test_wplac_kwota_z_dodatniej_klasy_rownowaznosci` | dodatnia kwota graniczna `0.01` oraz bardzo duża kwota |
| `test_wyplac_wartosci_graniczne_i_poprawna_kwota` | wypłata `0.01` oraz wypłata dokładnie równa limitowi `5000` |
| `test_wyplac_dokladnie_cale_saldo_gdy_miesci_sie_w_limicie` | wypłata całego salda, gdy saldo jest równe limitowi |
| `test_wyplac_uwzglednia_wczesniejsza_operacje_w_limicie` | druga wypłata przekraczająca pozostały limit o `0.01` |
| `test_przelew_powyzej_limitu_systemowego_jest_odrzucany` | granica limitu systemowego z nadwyżką `0.01` |

Pozostałe testy funkcjonalne potwierdzają zachowanie przypadków, które
były już obecne w testach strukturalnych, ale oceniają je wyłącznie
przez publiczny interfejs SUT.
