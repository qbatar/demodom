# Forma · konfigurator domów

[Otwórz prezentację obu domów](http://127.0.0.1:8765/demo) lub rozpakuj cały plik [Forma-demo.zip](../Forma-demo.zip) i otwórz index.html. Paczka zawiera gotowe wizualizacje i działa bez serwera. Utworzysz ją ponownie poleceniem `python3 -B -m studio.package_demo` po wykonaniu wszystkich renderów. Przed przekazaniem poza zespół potwierdź zakres praw do prezentacji projektów.

| Projekt | Edytor | Galeria | Obrót | Front w pełnej jakości |
|---|---|---|---|---|
| NewHouse 771 w3 | [3D](http://127.0.0.1:8765/?model=newhouse) | [Dzień i wieczór](http://127.0.0.1:8765/newhouse) | [360°](http://127.0.0.1:8765/obrot?model=newhouse) | [PNG 3840 × 2560](http://127.0.0.1:8765/poster/newhouse.png) |
| Carino | [3D](http://127.0.0.1:8765/) | [Dzień i wieczór](http://127.0.0.1:8765/carino) | [360°](http://127.0.0.1:8765/obrot) | [PNG 3840 × 2560](http://127.0.0.1:8765/poster/carino.png) |

Wersje demonstracyjne można pokazać bez uruchamiania serwera. Otwórz [galerię](../pilot/carino.html) i wybierz dom lub obrót. Zachowaj układ katalogów pilot/out oraz studio/renders. Edycja wymaga serwera.

## Porównanie dachów i stolarki

[Otwórz detale](http://127.0.0.1:8765/detale/) lub w edytorze wybierz **Start → Detale · przed i po**. Pięć pierwszych kadrów ma suwak porównawczy. W ostatnich dwóch widać nowe warianty dachu płaskiego i jednospadowego. **Otwórz wariant w 3D** przenosi konfigurację do edytora. Załadowanie wariantu można cofnąć. Samo przeglądanie galerii nie modyfikuje zapisanych projektów.

[Galeria lokalna](../pilot/out/exterior/index.html) działa po otwarciu z katalogu razem z podkatalogami zdjęć. W tym trybie dostępne są porównania i pełne obrazy. Przejście do edytora wymaga działającego serwera. Statyczna prezentacja Forma-demo.zip jest oddzielna.

Po zmianie modelu ujęcia można odtworzyć z katalogu projektu np. przez `python3 -B -m pilot.exterior_study after hip gable`. Warianty nazywają się `hip`, `gable`, `flat`, `mono` i `loft`. Tryb `review` zapisuje kopię do sprawdzenia. Ujęcia `before` dokumentują poprzedni generator. Klucze zadań studyjnych uwzględniają treść źródeł. Test przeglądarkowy to `node studio/exterior-test.mjs`, test siatek to `python3 -B -m unittest pilot.test_exterior`.

## Rozszerzony konfigurator

Na pasku etapów wybierz **Start** i przykład wybranego domu. Wariant można cofnąć strzałką nad modelem. Próbne kadry Cycles pokazują [lukarnę i balkon Carino](../pilot/out/check8-loft/front-draft.png) oraz [dwie bramy NewHouse](../pilot/out/check8-newhouse/front-draft.png). Przełącznik nad modelem otwiera rzut, rzut dachu, przekrój i schemat instalacji. Powiększenie rysunku zmienisz przyciskami − i +. Po powiększeniu przewiń rysunek do wybranego fragmentu.

- **Bryła** zawiera wymiary, konstrukcję, ocieplenie i narzędzia rzutu. Przy dodawaniu ścianki wybierz dwa punkty. Nowa ściana ma odpowiednik w 3D. Symbole schodów i drzwi wewnętrznych pozostają na rysunku. Zmiany ścianek nie dzielą automatycznie pól pomieszczeń. Powierzchnie są przybliżeniami. Piwnica wpływa na przekrój i koszty.
- **Dach** ma cztery kształty. Dachy zamienne mają stały układ połaci. Na płaskim dachu wybierasz kolor membrany, na skośnym kolor i rodzaj pokrycia. Okna dachowe tworzą grupę. Przeciągnij je na rzucie dachu, aby ją przesunąć. Lukarna dotyczy pierwotnego kształtu dachu Carino. Przy zmianie na inny kształt lukarna znika, a poddasze otrzymuje podwyższone ściany. Reguły i pozycje nie zastępują obliczeń projektowych.
- **Okna i drzwi** umożliwiają zmianę wymiarów i parapetu w centymetrach. Dodaj otwór na wybranej ścianie, potem przeciągnij go na rzucie albo na domu. W tej sekcji są też osłony oraz balustrady. **Elewacja** udostępnia wykończenie całych stref i oddzielnych ścian, profile oraz słupy.
- **Instalacje**, **Wykończenie** i **Energia i sprzęt** wpływają na specyfikację i symulację kosztów. Wybrane elementy zewnętrzne, w tym panele PV, zadaszenie i ładowarka, widać na modelu. Rysunki są poglądowe. Rozmieszczenie paneli przedstawia wariant mocy symbolicznie.
- **Podsumowanie** zawiera kwoty netto i brutto oraz wydruk do PDF. Zastosowano wymyślone stawki jednostkowe, przedział ±10% i przykładowe mnożniki podatkowe w [estimate.js](public/estimate.js). Brak powiązania z cennikiem lub systemem sprzedażowym.
- **Udostępnij** umieszcza dane w adresie po znaku #. Serwer nasłuchuje na komputerze lokalnym. Do przeniesienia wariantu między komputerami z tą aplikacją można też użyć pliku JSON. **Start** obsługuje niezależne kopie w pamięci przeglądarki. Statyczna paczka prezentacyjna pozostaje oddzielnym pokazem.

Test rozszerzenia w katalogu głównym przy działającym serwerze to `node studio/features-test.mjs`, a testy reguł i siatek to `python3 -B -m unittest studio.test_features`.

## Oglądanie i edycja

- Lista obok logo przełącza między domami. Przeglądarka zachowuje ostatni wariant każdego z nich osobno. Po przełączeniu zaczyna się nowa historia edycji. Import pliku automatycznie otwiera właściwy dom i zastępuje jego poprzednią wersję lokalną.
- NewHouse ma w ustawieniu wyjściowym 13 elementów, w tym bramę, przeszklenia tarasu i dwa niezależne okna tworzące narożnik kuchni. Zakładka **Elewacja → Garaż** zmienia obudowę, a **Okna i drzwi → Brama** wykończenie samej bramy. Świetlik i kominy są stałe. Szczegóły modelu i eksporty zawiera [opis pilota](../pilot/README.md).

- Przeciągnij tło lub ścianę, aby obrócić dom. Kółko myszy, gest szczypania i przyciski − / + zmieniają odległość kamery. Menu w lewym górnym rogu ustawia kamerę, w tym dokładny kadr Front z Blendera.
- Przeciągnij okno lub drzwi wzdłuż ściany. Możesz też wybrać element w sekcji **Okna i drzwi** i użyć suwaka. Rzeczywisty otwór przesuwa się razem z ramą. Przy kolizji zostaje ostatnie poprawne ustawienie.
- Wybierz zakładkę w sekcji elewacji, żeby zmienić materiał i kolor ścian, szczytu lub cokołu. Przycisk + obok próbek otwiera próbnik kolorów. Osobno ustawiasz dach, ramy, drzwi i szkło.
- **Zapisz projekt** pobiera JSON. **Wczytaj** przyjmuje plik w tym samym formacie, w tym [wariant z cegłą](../config/carino.example.json). Ostatnia poprawna konfiguracja jest zachowywana lokalnie w tej przeglądarce. Historia cofania dotyczy bieżącej sesji strony.
- **Wizualizacja → Kadr** pozwala wybrać porę dnia i jakość. Dopiero przycisk **Renderuj kadr** uruchamia lokalny Blender lub otwiera już obliczony obraz. Kamera i przełączniki pozostają zablokowane także po ukończeniu renderu. Kółko myszy powiększa obraz pod kursorem do 800% lub pomniejsza do 100%. Przeciąganie pozostaje zablokowane. Na ekranie dotykowym użyj przycisków − i + lub kliknij wartość procentową, aby przywrócić cały kadr.
- Cycles zwraca najpierw podgląd 750 px i 6 próbek, potem 1800 px i 56 próbek, 2880 px i 128 próbek lub 3840 px i do 160 próbek adaptacyjnych. Rozmiary dotyczą dłuższego boku. Powiększenie przetrwa wymianę podglądu na obraz końcowy. **Pobierz obraz PNG** zapisuje pełny obraz. **Anuluj** zwalnia kamerę i zamyka obraz, zachowując obliczone pliki na dysku. W trakcie pracy Blender kończy rozpoczętą klatkę.
- **Wizualizacja → Obrót 360°** otwiera serię dla bieżącego projektu. Wariant bazowy ma gotowe 36 klatek 1200 × 800 co 10° przy 20 próbkach. Drugi tryb generuje 72 klatki 1800 × 1200 co 5° przy 56 próbkach. Każda seria korzysta ze stałej orbity, niezależnej od kamery edytora. Można przewijać już przygotowane klatki, odtwarzać serię i zapisywać wybrany obraz. Po zatrzymaniu Blender kończy bieżącą klatkę. Przy ponownym wyborze identycznego projektu i jakości uzupełnia brakujące pliki.
- **Wizualizacja → Porównanie** pokazuje pod suwakiem wzorce dla wybranego domu. Zmiana wzorca nie dotyka edytowanego projektu. Po lewej jest render, po prawej geometria WWW. Wzorzec Carino z cegłą zawiera przesunięcie okna o 50 cm, drzwi o 20 cm, inne wymiary, elewację i pokrycie.

Carino ma osiem edytowalnych otworów, balkon, taras i kominek. Z menu kamery wybierz „Od ogrodu” lub „Taras”. Podgląd WWW ma uproszczone meble, roślinność, światło i odbicia. Wnętrza są umowne. Okno połaciowe ma stałe wymiary. Dopuszczalne zakresy mają charakter demonstracyjny.

## Uruchamianie w WSL

Z katalogu projektu. Zależności są już zainstalowane w bieżącym środowisku.

```sh
python3 -B -m studio.server
```

Po uruchomieniu otwórz [lokalną stronę](http://127.0.0.1:8765/) w przeglądarce z WebGL 2. Zostaw terminal otwarty. Ctrl+C zatrzymuje serwer. Przed wyłączeniem poczekaj na zakończenie renderu lub zatrzymaj go w panelu. Możesz też otworzyć plik [obrot.html](obrot.html) bez uruchamiania serwera. Zachowaj obok katalog `renders/2e191ada248aadc4b149596a` z obrazami 000.png–035.png. W tej wersji nie potrzebujesz Blendera ani WebGL.

Na nowej instalacji potrzebne są Python 3 z NumPy i jsonschema oraz Node.js z npm. Zależności strony instalujesz jednorazowo poleceniem `npm ci --prefix studio --ignore-scripts`. Do nowych renderów wymagane jest środowisko Windows, WSL i Blender z HIP zgodnie z [instrukcją projektu](../AGENTS.md). Serwer działa lokalnie dla jednej osoby. Nie wymaga MCP ani dostępu do katalogów referencyjnych Extradom w przeglądarce.

## Implementacja i kontrola

- `server.py` udostępnia wybrane pliki WWW, wzorce i gotowe obrazy. `mesh.py` po walidacji przesyła trójkąty z `pilot.geometry.make_sample(...,detail=False)` w osiach Y-up. UV w metrach są przeliczane w `public/view.js` według katalogu materiałów. Podgląd używa uproszczonego szkła, zieleni i oświetlenia. `public/app.js` obsługuje edycję i historię, a `public/visual.js` wizualizacje.
- `jobs.py` tworzy kolejkę jednej aktywnej i jednej oczekującej pracy. W katalogu `studio/renders/<id>` zapisuje konfigurację, parametry kamery, log Blendera, czasy i PNG. Te dane zostają na dysku. Po zmianie generatora, światła lub materiałów zwiększ VERSION w jobs.py, żeby ponownie obliczyć obrazy. `pilot/scene.py` z argumentem studio buduje osobną pełną scenę i wywołuje `cycles.py`. Nie zastępuje wyników pilota w pilot/out.
- Biblioteka [Three.js](node_modules/three/LICENSE) jest na licencji MIT, [Manrope](node_modules/@fontsource-variable/manrope/LICENSE) na OFL 1.1. Tło WWW powstało z panoramy [Stone Pines](https://polyhaven.com/a/stone_pines) Grega Zaala z Poly Haven na [CC0](https://polyhaven.com/license) przez `tools/blender studio/environment.py`. Źródła i skale [materiałów](../assets/README.md) są w katalogu assets.

Przy zmianie koloru edytor zachowuje istniejącą geometrię. Materiały dachu, okładzin i drzwi mogą zmienić przekroje lub kierunek UV. Wówczas serwer wysyła nową siatkę. Pamięta do 12 ostatnich geometrii i używa gzip, jeśli przeglądarka go obsługuje. Walidacja plików i zmian geometrii odbywa się przed odczytem z pamięci podręcznej.

Aby obejrzeć gotowe ujęcie w edytorze, wybierz projekt bazowy, kamerę **Kadr Cycles**, **Wizualizacja → Kadr**, **Dzień** i jakość **Prezentacja · 3840 px**. Kliknij **Renderuj kadr**. Zmiana kamery, projektu lub światła tworzy osobny render. Gotowe kadry bazowe są też w galerii. Do przygotowania plików na nowym stanowisku służą polecenia poniżej. Każde uruchamia osobny proces Blendera.

```sh
python3 -B -m studio.jobs newhouse
python3 -B -m studio.jobs carino
python3 -B -m studio.jobs newhouse --poster
python3 -B -m studio.jobs carino --poster
```

Testy Pythona działają bez uruchomionego serwera. Testy przeglądarkowe używają lokalnego Chromium z katalogu Playwright. Można nadpisać ścieżkę zmienną CHROME. Test renderu używa zapisanych klatek lub uruchamia lokalny Blender, jeśli brakuje wyników.

```sh
python3 -B -m unittest config.test_config pilot.test_sample pilot.test_newhouse studio.test_studio
node studio/smoke.mjs
node studio/test.mjs
node studio/newhouse-test.mjs
node studio/presentation-test.mjs
node studio/lock-test.mjs
node studio/render-test.mjs
node studio/offline-test.mjs
node studio/gallery-test.mjs
```

Test pełnej prezentacji obejmuje serwer i rozpakowany ZIP. Podaj ścieżkę do pliku startowego.

```sh
python3 -B -m zipfile -e Forma-demo.zip /tmp/forma-demo
node studio/demo-test.mjs /tmp/forma-demo/index.html
```
