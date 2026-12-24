# Konfiguracja domów

## Warianty edytora

Numer formatu zapisu `schemaVersion` i numer projektu `modelVersion` są niezależne. Pierwszy format nadal obsługuje pierwotny zestaw otworów, ich przesuwanie i wykończenia. Rozszerzona edycja nadaje numer formatu 2 i dodaje obiekt `options`. Brakująca opcja oznacza domyślną wartość z [options.py](options.py). Plik `config.schema.json` sprawdza strukturę wspólną, a pełna walidacja w `validate.py` stosuje również schemat dla konkretnego domu i reguły kolizji.

Pola punktów ścianek i słupów są ułamkami szerokości oraz głębokości mierzonymi od lewego przedniego rogu. Położenie stolarki i jej wymiary zapisujemy w metrach, okap i dodatkowy balkon w centymetrach, a nachylenie w stopniach. Nowe otwory mają nazwy od `add-1` do `add-99`. Przykładowe pliki obu projektów są w [check8-loft](../pilot/out/check8-loft/config.json) i [check8-newhouse](../pilot/out/check8-newhouse/config.json).

## NewHouse 771 w3 v1

[Opis KRZ1156](newhouse.model.json), [wariant po edycji](newhouse.example.json) i [reguły planu](newhouse.py) stosują ten sam schemat i osie co Carino. Konfigurację początkową zwraca `defaults(NEWHOUSE)`. Ściany mają 13 otworów, w tym bramę o szerokości 5 m. Pole `gables` opisuje tu okładzinę podcieni, `surround` ściany garażu, a `garage` samą bramę. Stałe pozostają szerokość części garażowej, głębokość podcienia od wejścia, szerokość tarasu i odległość salonu od frontu. Głębokość podcienia przy ogrodzie zależy od długości domu. Długość kalenicy wynika z różnicy długości i szerokości rzutu.

Wysokość ściany w danych to rzędna przedłużonej linii połaci w płaszczyźnie ściany. Dla bazowych wymiarów 14,35 × 16,40 m, kąta 27° i rzędnej 3,814 m daje to 7,47 m względem podłogi i 7,79 m od terenu. Luzy, rozstawy, osadzenie okien i okap przybliżono na podstawie rysunków. Walidator odrzuca m.in. kolizje narożników, otworów i rury garażowej. Limity nie stanowią ekspertyzy konstrukcyjnej.

## Carino v2

Plik [carino.model.json](carino.model.json) opisuje model WOF1210, jego geometrię, limity, strefy i ustawienia startowe. [carino.example.json](carino.example.json) to kompletny zapis po edycji. Zamiast zapisywać współrzędne w dwóch silnikach, przechowujemy położenie otworu na konkretnej ścianie.

Do odtworzenia ustawień fabrycznych służy `defaults()`. Edytor modyfikuje kopię. Wywołuje `validate()` przed zatwierdzeniem zmiany, `save(path, config)` przy zapisie i `read(path)` podczas importu. Błąd oznacza odrzucenie zmiany z podanym powodem. Identyfikator modelu pochodzi z ustalonego katalogu. Nigdy nie używaj wartości z importu jako ścieżki do pliku.

## Uruchomienie z katalogu projektu

Wymagany jest Python 3.10+ z [jsonschema](requirements.txt). Test zgodności z JavaScript wymaga także Node.js. Do uruchomienia reguł geometrii w carino.py wystarczy biblioteka standardowa Pythona.

```sh
python3 -B -m config.validate config/carino.example.json
python3 -B -m config.validate config/newhouse.example.json
python3 -B -m unittest -v config.test_config
```

[JSON Schema](config.schema.json) sprawdza strukturę, jednostkę, wersję formatu i typy. [Walidator](validate.py) sprawdza także dokładną wersję modelu, dozwolone wartości i zbiory identyfikatorów oraz uruchamia [reguły przestrzenne](carino.py). Wersja schematu dotyczy sposobu zapisu. Zmiana znaczenia identyfikatorów, wymiarów stałych lub reguł Carino wymaga nowej wersji modelu. Nieznane wersje odrzucamy. W obiektach JSON nie wolno powtarzać kluczy.

Od etapu 3 model Carino ma wersję 2 i korzysta z obu formatów zapisu. Dla przedniego okna wymagamy 26 cm po obu stronach, a dla wejścia 26 cm od frontu ze względu na grubość prostopadłych ścian. Na prawej elewacji trzeba zostawić co najmniej 34 cm od początku odcinka i 36 cm od końca na rury, obejmy i parapety. Wcześniejsze zapisy wymagają jawnej zmiany modelVersion na 2 w kopii pliku i ponownej walidacji. Obie próbki są już zaktualizowane.

## Wymiary i osie

Początek to lewy przedni narożnik obrysu na poziomie gotowej podłogi parteru. Wymiary bryły i otworów są w metrach, kąt dachu w stopniach. Na [rzucie](../model%20domu%202/dokumentacja/parter.svg) szerokość rośnie w dół kartki, głębokość w prawo. W Blenderze X biegnie w prawo patrząc od frontu, Y w stronę ogrodu, Z w górę. Układ przeglądarki z pionem Y otrzymujemy przez (x, z, −y). Dla GLB wyeksportowanego już w układzie Y-up nie wykonuj konwersji drugi raz.

| Wielkość | Bazowa | Zakres demonstracyjny | Zapis po edycji |
|---|---:|---:|---:|
| Szerokość | 6,90 | 6,555–7,245 | 7,10 |
| Głębokość | 9,55 | 9,0725–10,0275 | 9,80 |
| Wysokość ściany do przecięcia z linią połaci | 4,07 | 3,8665–4,2735 | 4,15 |
| Kalenica od podłogi | 7,52 | wyliczana | 7,70 |
| Kalenica od terenu | 8,01 | wyliczana | 8,19 |

Z [przekroju](../model%20domu%202/dokumentacja/przekroj.jpg) odczytano teren −0,49, posadzkę poddasza +2,96, wysokość pomieszczeń parteru 2,65 i spadek 45°. Parametr wallHeight wyprowadzono z 8,01 − 0,49 − 6,90 / 2. Punkt przecięcia leży na zewnętrznym licu ściany. Krawędź wysuniętego okapu jest niżej. Kalenica biegnie wzdłuż Y w połowie szerokości, na wysokości wallHeight + width / 2 × tan(kąt). Zmiana wysokości wydłuża ściankę poddasza przy zachowaniu poziomów podłóg. Zmiana szerokości przesuwa prawą stronę z wnęką o stałej wielkości. Zmiana głębokości przesuwa tył. Nie skaluj całego obiektu.

## Otwory

Każda para punktów w walls wyznacza początek i koniec odcinka od lewej do prawej z perspektywy osoby stojącej na zewnątrz. Na froncie kierunek to +X, po prawej +Y, z tyłu −X, po lewej −Y. Parter ma osobne odcinki wnęki wejściowej, a szczyty obejmują całą szerokość domu.

- Klucze w openings są trwałe. Jedynym edytowanym polem otworu jest offset, odległość środka od początku odcinka. Pozostaje stała w metrach podczas zmiany bryły. Jeśli po zmianie brakuje miejsca, odrzuć proponowany wariant.
- Sill oznacza odległość od podłogi danej kondygnacji do dołu otworu. Funkcja opening_center zwraca środek prostokąta na zewnętrznym licu ściany. Dla bazowego okna utility to (1,96, 0, 1,88). W przykładzie okno przesunięto o 0,50 m, drzwi wejściowe o −0,20 m w osi lokalnej wnęki.
- Model zawiera pięć otworów na parterze i trzy na [poddaszu](../model%20domu%202/dokumentacja/poddasze.svg). Lewa elewacja jest pełna. Okno połaciowe oraz detale komina i balustrady są wymodelowane. W Carino wejście i okno frontowe leżą na różnych ścianach. Kolizję w jednej płaszczyźnie sprawdzamy na oknach kuchni i jadalni.
- Rozmiary otworów pochodzą z opisów rzutów. Położenia środków, forma wnęki, granica komina (od 4,95 m na tylnej ścianie do końca odcinka) i odstępy to uproszczenia pilota. Reguły sprawdzają odstęp 0,10 m od końców, 0,15 m między otworami oraz 0,25 m w pionie pod połacią. Dla drzwi tarasowych odstęp od początku ściany wynosi minimum 0,26 m. Od granicy komina zostawiamy dodatkowe 4 cm na parapet lub opaskę. Reguły nie uwzględniają instalacji ani podziału wnętrz.

## Materiały

Klucze finishes są identyfikatorami stref wspólnymi dla obu silników. Pole material wybiera pozycję z listy dla strefy, color to mnożnik sRGB #RRGGBB konwertowany do liniowego RGB przed połączeniem z kolorem bazowym. Biel zachowuje barwę materiału. Przykład zamienia tynk na jasną cegłę i dachówkę na blachę na rąbek. To robocze identyfikatory do powiązania z biblioteką w etapie 2. Skala tekstur w metrach należy do katalogu materiałów.
