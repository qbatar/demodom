# Forma · konfigurator domów 3D

Prywatna wersja demonstracyjna dla zespołu. Edytor obsługuje Carino i NewHouse 771 w3, zmiany bryły, stolarki i materiałów, zapis projektu do JSON oraz lokalny rendering w Blenderze. Wymiary i ceny są poglądowe.

## Uruchomienie na Windows x64

1. Po przyjęciu zaproszenia zaloguj się na GitHubie i pobierz **[Forma-Windows.zip z wydania v0.1.0](https://github.com/qbatar/demodom/releases/download/v0.1.0/Forma-Windows.zip)**. Archiwum „Source code” zawiera tylko źródła i dane testowe.
2. Rozpakuj cały plik do folderu z prawem zapisu i otwórz **Forma → START.cmd**. Pozostaw okno konsoli otwarte podczas pracy.
3. Jeżeli przeglądarka nie otworzy się automatycznie, użyj adresu z konsoli. Podgląd wymaga WebGL 2.

Gotowe kadry, obroty i edycja działają bez instalacji dodatkowych narzędzi. Do nowych renderów zainstaluj Blender 5.3 w domyślnym katalogu lub ustaw zmienną środowiskową `FORMA_BLENDER` na pełną ścieżkę do blender.exe. Szczegóły zawiera CZYTAJ.txt w paczce.

Własny wariant domu przekaż przez **Zapisz projekt** i **Wczytaj**. Plik JSON przenosi ustawienia między komputerami. Serwer nasłuchuje tylko lokalnie.

## Praca ze źródłami

W katalogu repozytorium użyj Pythona 3.11 lub nowszego, najlepiej w środowisku wirtualnym, oraz Node.js z npm. Przykład dla WSL z Pythonem 3.12.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r config/requirements.txt numpy
npm ci --prefix studio
python -B -m studio.server
```

Otwórz [edytor lokalny](http://127.0.0.1:8765/). Do podglądu modeli w czasie rzeczywistym wystarcza kod i zasoby WWW z repozytorium. Do galerii, obrotów i renderowania pobierz również paczkę Windows z powyższego linku. Zatrzymaj serwer, umieść ZIP w katalogu głównym repozytorium i wykonaj poniższe polecenie. Działa również w WSL.

```sh
python -B -m studio.restore_assets
```

Skrypt sprawdza sumę SHA-256 wydania i dodaje tylko brakujące zasoby. Nie instaluje interpretera z paczki. Po wznowieniu serwera możesz otworzyć [galerię detali](http://127.0.0.1:8765/detale/). W WSL skrypt tools/blender korzysta z Blendera 5.3 w Windows i karty HIP. Natywna wersja Windows dobiera urządzenie automatycznie.

### Testy

```sh
python -B -m unittest config.test_config pilot.test_sample pilot.test_newhouse studio.test_studio studio.test_features pilot.test_exterior
```

[Opis edytora](studio/README.md) · [Konfiguracja](config/README.md) · [Materiały](assets/README.md)

## Dostęp

Zachowaj repozytorium i pliki wydania w obrębie zespołu. Modele odtworzono na podstawie projektów Carino WOF1210 i NewHouse 771 w3 KRZ1156. Zakres praw do ich udostępniania wymaga potwierdzenia. Oryginalne materiały referencyjne z Extradomu pozostają poza repozytorium i paczką.
