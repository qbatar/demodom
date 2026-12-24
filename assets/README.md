# Materiały Carino

[Porównaj suwakiem w przeglądarce](porownanie.html) · [Tablica źródłowa](checks/master.png) · [Tablica z mapami WWW](checks/web.png)

Do publicznej aplikacji kopiuj wyłącznie zawartość `assets/web`. Jej [katalog](web/catalog.json) ma ścieżki względem siebie. Wersja do Blendera używa [katalogu źródłowego](catalog.json) i `master/`. Klucze są zgodne z [konfiguracją](../config/carino.model.json). Pliki referencyjne Extradom pozostają poza biblioteką.

## Pochodzenie, skala i dystrybucja

Pięć zestawów ambientCG pobrano jako 4K-JPG. [Oświadczenie wydawcy](https://docs.ambientcg.com/license/) potwierdza [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) oraz możliwość modyfikacji i redystrybucji samych plików, także komercyjnie. Linki do archiwów są w polach downloadUrl. Własne parametry i profil wygenerowany w projekcie nie korzystają z cudzych zasobów. Oznaczenie CC0 dotyczy materiałów ambientCG, nie dokumentacji domów.

| Identyfikator | Źródło | Jeden okres U × V | Mapy źródłowe |
|---|---|---|---|
| plaster-fine | [Plaster001](https://ambientcg.com/a/Plaster001) | 1 × 1 m, założenie | C N R H |
| brick-light | [Bricks038](https://ambientcg.com/a/Bricks038) | 1,1 × 1,1 m | C N R H AO |
| wood-oak | [Wood049](https://ambientcg.com/a/Wood049) | 0,8 × 0,8 m | C N R H |
| stone-split | [Bricks083](https://ambientcg.com/a/Bricks083) | 3 × 1,5 m | C N R H AO |
| tile-flat | [RoofingTiles015A](https://ambientcg.com/a/RoofingTiles015A) | 2,9 × 2,9 m | C N R H AO |
| metal-seam | [Własny profil](../tools/build_materials.py) | 0,5 m w U, stały w V | N H |
| metal-coated | [Własna powłoka](materials.json) | jednolita | parametry |
| glass-clear | [Własne szkło](materials.json) | tafla 6 mm | parametry |

Wymiary czterech zestawów przeliczono z centymetrów podanych przez API ambientCG. Plaster001 nie miał podanej skali. Dla tynku sprawdź wielkość ziarna na narożniku w etapie 3. Wood049 opisuje usłojenie. Szczeliny desek powstają w geometrii. Dachówka ma łagodny profil i nieregularności widoczne na tablicy. Jest wizualnym przybliżeniem płaskiej dachówki.

## Zasady dla silników

- Geometria dostarcza UV w metrach. Podziel składowe przez sizeM, ustaw powtarzanie w obu kierunkach. Zachowuj skalę podczas zmiany długości ścian. Słoje wzdłuż U, rąbki wzdłuż V w kierunku kalenicy. Na dużych płaszczyznach zmieniaj początek UV między deskami, aby ograniczyć powtarzanie wzoru.
- C to kolor sRGB. W liniowym RGB pomnóż go przez colorGain i kolor strefy po konwersji z sRGB. Wzmocnienie na dachu kompensuje ciemne albedo przy grafitowym kolorze bazowym. Dla materiałów bez mapy C przyjmij biel.
- N oznacza mapę normalnych OpenGL (+Y), R chropowatość, H wysokość, AO lokalne zacienienie. Wszystkie cztery są danymi liniowymi. Wersja WWW używa map 1024 px na dłuższym boku, bez H. Normalne przeliczono do jednostkowej długości po zmniejszeniu i zapisano bezstratnie. Wyjątkiem jest jednowymiarowy profil blachy 2048 × 8 px w PNG.
- [Adapter Blendera](../tools/blender_materials.py) używa C, N i R. AO jest opcjonalne dla podglądu. Cycles liczy zacienienie sceny. H pozostaje do przyszłych zbliżeń z podziałem siatki. heightRangeM to proponowana amplituda testowa, nie pomiar. Nie dodawaj tego samego detalu dwukrotnie.
- W lakierowanych elementach widoczną powierzchnią jest dielektryczna farba, stąd metalness równe zero. Szkło wymaga grubości i otoczenia do odbić. Rąbek ma 25 mm wysokości i rozstaw 500 mm. Na tablicy źródłowej ma uproszczony wypukły przekrój, a w podglądzie WWW tylko mapę N. W zbliżeniach obu silników zalecamy wspólną geometrię rąbka i wyłączenie imitacji przez profile_geometry=True.
- Obie tablice są renderami Cycles wykonanymi przy tej samej kamerze i świetle. Test faktycznego podglądu w przeglądarce 3D jest w etapie 4.

## Kontrola i odtworzenie

Wymagany Python z Pillow (WebP) i NumPy. Testowano z Pillow 10.2 i NumPy 1.26.4. Polecenia z katalogu projektu.

```sh
python3 -B tools/check_materials.py
python3 -B -m unittest config.test_config
```

[Raport](checks/edges.json) zawiera dla U i V po dwie liczby w skali 0–255. Pierwsza to średnia bezwzględna różnica pomiędzy brzegami. Druga to percentyl 99 analogicznych różnic między sąsiednimi liniami wewnątrz obrazu. Test odrzuca wynik powyżej 1,5 × percentyl + 2. To heurystyka wykrywania szwów. Ocenę regularności uzupełniają podglądy 2 × 2. Dla blachy oba rzędy pokazują tę samą mapę N. W pozostałych próbkach górny rząd pokazuje C, dolny N.

W mapie R dachówki skorygowano 32 skrajne kolumny z każdej strony łagodnym przejściem cosinusowym. Różnica na łączeniu U spadła z 9,55 do 0 dla źródła i z 12,85 do 5,00 dla WWW. Mapy bez zmian zachowano w oryginalnym JPG. Pliki źródłowe mają sumy SHA-256 w checksums.json.

Aby odtworzyć katalogi po zmianie materials.json, wykonaj poniższe polecenia. Pierwsze wykorzystuje lokalne mapy master i aktualizuje ich sumy. Opcjonalny argument to folder z archiwami nazwanymi np. Wood049.zip według identyfikatora źródła. Nie trzeba pobierać ich ponownie.

```sh
python3 -B tools/build_materials.py
python3 -B tools/check_materials.py --write
tools/blender tools/material_board.py
tools/blender tools/material_board.py --web
```
