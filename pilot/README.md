# Modele do konfiguratora

## NewHouse 771 w3

[Galeria](carino.html?model=newhouse) · [Obrót](../studio/obrot.html?model=newhouse) · [Konfigurator](http://127.0.0.1:8765/?model=newhouse)

| Wynik | Bazowy | Po edycji |
|---|---|---|
| Konfiguracja | [JSON](out/newhouse/config.json) | [JSON](out/newhouse-edited/config.json) |
| Scena z otoczeniem | [Blender](out/newhouse/newhouse.blend) | [Blender](out/newhouse-edited/newhouse.blend) |
| Model do podglądu | [GLB](out/newhouse/newhouse.glb) | [GLB](out/newhouse-edited/newhouse.glb) |
| Dzień | [Front](out/newhouse/front.png) · [Ogród](out/newhouse/garden.png) | [Front](out/newhouse-edited/front.png) · [Ogród](out/newhouse-edited/garden.png) |
| Wieczór | [Front](out/newhouse/front-evening.png) · [Ogród](out/newhouse/garden-evening.png) | — |
| Zbliżenia | [Wejście](out/newhouse/detail.png) · [Taras](out/newhouse/terrace.png) · [Dach](out/newhouse/roof.png) | — |

[Generator](newhouse.py) tworzy dach kopertowy z czterech połaci przyciętych wzdłuż naroży. W wersji Cycles dachówki są osobnymi elementami. Podgląd WWW łączy dachówki w rzędy. Alternatywne pokrycie ma profilowane rąbki. W obu wersjach pozostają dwa kominy i stały świetlik stanowiący detal zewnętrzny. W połaci pod nim nie ma otworu. Okno narożne tworzą dwa ruchome okna z wąskim słupkiem. Wariant edytowany przesuwa okno frontowe o 62 cm w prawo, a wejście o 88 cm w lewo. Zmienia okładzinę, ściany garażu, wykończenie bramy i dach. Odtworzenie bryły jest przybliżone. Wnętrza, podjazd, taras i nasadzenia służą wizualizacji. Referencje Extradom pozostają poza serwerem.

## Carino

[Porównaj dzień i wieczór, detale oraz skrajne wymiary](carino.html) · [Konfigurator i sterowanie kamerą](../studio/README.md) · [Archiwalne porównanie etapów 3 i 3.5](porownanie.html)

| Wynik | Bazowy | Po edycji |
|---|---|---|
| Konfiguracja | [JSON](out/base/config.json) | [JSON](out/edited/config.json) |
| Scena z otoczeniem | [Blender](out/base/carino.blend) | [Blender](out/edited/carino.blend) |
| Model do podglądu | [GLB](out/base/carino.glb) | [GLB](out/edited/carino.glb) |
| Bryła | [PNG](out/base/front.png) | [PNG](out/edited/front.png) |
| Elewacja ogrodowa | [PNG](out/base/garden.png) | [PNG](out/edited/garden.png) |
| Wieczór | [Front](out/base/front-evening.png) · [Ogród](out/base/garden-evening.png) | — |
| Zbliżenia | [Wejście](out/base/detail.png) · [Taras](out/base/terrace.png) | — |
| Połać i okno dachowe | [Dachówki](out/base/roof.png) | — |
| Czasy | [JSON](out/base/timing.json) | [JSON](out/edited/timing.json) |

## Model

Parter zawiera okno gospodarcze, wpuszczone drzwi z przeszkleniem i dwa okna prawej elewacji. W szczycie frontowym jest wysokie okno z balustradą. Od strony ogrodu są przesuwne drzwi tarasowe 240 × 233 cm oraz dwoje drzwi balkonowych 90 × 220 cm. Lewa elewacja pozostaje pełna zgodnie z rzutem. Zmiana konfiguracji przesuwa okno frontowe o 50 cm w prawo i wejście o 20 cm ku frontowi w osi lokalnej wnęki. Sama wnęka przesuwa się również o 20 cm w prawo wraz ze zmianą szerokości. Wymiary zewnętrzne zmieniają się z 6,90 × 9,55 na 7,10 × 9,80 m. Kalenica od terenu rośnie z 8,01 do 8,19 m. Wykończenie zmienia się z tynku i dachówek na jasną cegłę i blachę na rąbek.

[Dach](roof.py) ma rzeczywisty otwór 78 × 118 cm w prawej połaci, ramę, szybę, obróbki, kalenicę, podbitkę, rynny i rury spustowe. Rozmiar i osadzenie okna dachowego są założeniem demonstracyjnym. Środek podąża za głębokością domu i pozostaje 2,06 m od okapu wzdłuż połaci. Okna tego nie edytuje się w JSON. Dodano też uszczelki, okucia, dzwonek przy drzwiach i stopnie. Tynk ma skalę 1 m.

[Taras i balkon](terrace.py) są osłonięte przez połacie przedłużone o 2,08 m za ścianę. Słupy, balustrady, zewnętrzny kominek i nasadzenia odtworzono w przybliżeniu na podstawie rzutów i wizualizacji. [Oświetlenie i wyposażenie](outdoors.py) powstają w Cycles. Dzienna scena jest zapisana w pliku Blender. Wersję wieczorną uruchomisz w konfiguratorze lub przez --detail. Wnętrza są uproszczone. Model nie jest dokumentacją budowlaną.

## Uruchomienie

Z katalogu projektu pod WSL z zainstalowanymi zależnościami etapu 1 oraz NumPy. Blender 5.3.1 w Windows korzysta z osobnego procesu i fabrycznej sceny. Polecenia przebudowy nadpisują wyłącznie wyniki danego wariantu. Własne poprawki w Blenderze zapisz pod inną nazwą.

```sh
python3 -B -m unittest config.test_config pilot.test_sample pilot.test_newhouse
tools/blender pilot/check_blends.py
python3 -B -m pilot.build both --detail
python3 -B -m pilot.build newhouse --detail
python3 -B -m pilot.build newhouse-edited
tools/blender pilot/scene.py newhouse-min --draft --extreme
tools/blender pilot/scene.py newhouse-max --draft --extreme
python3 -B -m pilot.build custom --config config/carino.example.json --detail
```

Dostępne warianty to base, edited, both (oba warianty Carino), newhouse, newhouse-edited i custom. Ten ostatni zapisuje wynik w out/custom. Opcja --draft wykonuje próbny render 900 × 600 bez odświeżania eksportów, --cpu pozwala pominąć HIP. Plik config.json można wykorzystać do kolejnej przebudowy. Pełny przebieg zapisuje scenę, GLB i render 1800 × 1200 przy 56 próbkach Cycles. Podstawowe kadry to front i ogród. Opcja --detail dodaje zbliżenia wejścia, tarasu i dachu oraz ujęcia wieczorne. Porównanie minimum i maksimum wykorzystuje oddzielne rendery 900 × 600 z folderów out/min i out/max. Czas operacji z timing.json nie obejmuje startu Blendera, przygotowania sceny i zapisu .blend.

## Integracja

- [Generator](geometry.py) tworzy siatki ze współrzędnymi i UV w metrach, w układzie Z-up. Prostokątne fragmenty i przycięte pasy szczytu omijają otwory. Powstają prawdziwe wnęki w ścianach grubości 24 cm. Otwór i osadzenie ramy zależą od jednego wpisu konfiguracji. Przed generowaniem wywołaj pełne sprawdzenie przez config.validate.read lub validate.
- [Scena](scene.py) korzysta z dwóch poziomów szczegółowości wspólnego generatora. Cycles i .blend mają pojedyncze dachówki oraz dokładniejsze zaokrąglenia krawędzi. GLB używa `Sample(..., detail=False)` z uproszczonymi rzędami i zachowuje położenie otworów i ram. Podgląd bazowy ma 44 284 trójkąty, drugi wariant 44 344.
- GLB ma pion Y, pozycje w metrach oraz tekstury osadzone w pliku. UV w GLB są już podzielone przez rozmiar tekstury. Po podmianie materiału w WWW przelicz je przez stosunek poprzedniego rozmiaru do nowego. Właściwości węzła extras.part, extras.zone i extras.materialId identyfikują detal i strefę. Przebudowa bryły wymaga ponownego generowania geometrii. Samo przesunięcie ramy w GLB nie zmienia ściany.
- GLB pomija ogród i światło. Podgląd powinien obsługiwać EXT_texture_webp, KHR_materials_ior, KHR_materials_transmission oraz oświetlenie środowiskowe. Plik .blend ma ścieżki względne do assets. Przy przenoszeniu zachowaj układ katalogów. [Materiały](../assets/README.md) i panorama [Stone Pines 8K](https://polyhaven.com/a/stone_pines) autorstwa Grega Zaala z Poly Haven na [licencji CC0](https://polyhaven.com/license) są przechowywane lokalnie. W etapie 3 używano [Meadow 2](https://polyhaven.com/a/meadow_2) z tej samej biblioteki. [Nasadzenia](garden.py) generowane są z ustalonym ziarnem losowym.
- [Testy](test_sample.py) obejmują osiem kombinacji skrajnych wymiarów dla obu układów, pozycje i wymiary ram, ciągłość styku z dachem, skalę UV, kolizje narożników i rur oraz odczyt trójkątów i materiałów z GLB. Kontrola punktów w starym i nowym obrysie dotyczy ścian, po usunięciu z próby samej stolarki. Porównanie podglądu WWW z Cycles znajduje się w konfiguratorze.
