# Quellen und Credits

Diese Liste und die Seite „Quellen, Lizenzen und Datenschutz“ im Spiel (`game/index.html`, `#credits`) müssen denselben Stand haben. Bezug aller Geodaten: 2026.

## Geodaten

| Quelle | Wofür | Lizenz | Vermerk |
|---|---|---|---|
| [Hessische Verwaltung für Bodenmanagement und Geoinformation (HVBG)](https://hvbg.hessen.de): DGM1 | Gelände, an den Bächen 1 m genau; Verlauf, Gefälle, Breite und Ufer der Bäche. Wassertiefe, Steine im Bach und die Form der Durchlässe mit Geländern sind erfunden | [Datenlizenz Deutschland – Zero 2.0](https://www.govdata.de/dl-de/zero-2-0) | nicht verlangt, wird trotzdem genannt |
| HVBG: DOM1 (Oberfläche mit Bäumen und Dächern) | Standort, Höhe und Kronenbreite der Bäume, 1 m genau (DOM1 minus DGM1). Im Wald steht ein Baum für zwei bis drei wirkliche. Baumart und Form sind vereinfacht, die Bäume jenseits des Kartenrands haben erfundene Höhen | Zero 2.0 | wie oben |
| HVBG: DOM1 (Oberflächenmodell) | Lage und Höhe von Hecken, Prüfung der Sträucher, Umriss und Höhe von Schuppen, Garagen und Carports, die im Gebäudemodell fehlen, Höhe der einfachen Häuser; Stützmauern aus Stufen im DGM1. Türen, Wände und Mauerwerk daran sind erfunden | Zero 2.0 | wie oben |
| HVBG: 3D-Gebäudemodell LoD2 | Form und Höhe der Häuser | Zero 2.0 | wie oben |
| HVBG: ALKIS (vereinfachtes Schema) | Grundstücksgrenzen, Straßenflächen, Hausnummern, kleine Gebäudeteile; Umrisse der Äcker (Nutzung), Flurnamen, Lage der Bäche und Gräben. Welche Frucht auf welchem Feld steht, wann sie blüht und geerntet wird, sowie die Lage der Strohballen sind erfunden | Zero 2.0 | wie oben |
| HVBG: Orthofotos DOP20 (Farbe und Infrarot) | Vorlage für die gemalten Bodenkarten; Nadel- oder Laubbaum, Hecken, Pools, Solaranlagen, Dachfenster, Schornsteine, Dachfarben; Achsen, Breiten und Einmündungen der Straßen, Gehwege, Fahrbahnmarkierungen, Laternen (nach ihrem Schatten), Einfahrten, Höfe, Parkplätze, Lücken in Zäunen, Container; Farben der Landschaft um die Karte. Von Hand abgelesen, etwa 0,4 m genau. Erfunden sind die Form der Laternen und solche ohne sichtbaren Schatten, die Art der Zäune, an welchem Pfosten ein Schild hängt, Schilder, die sich nur aus den Verkehrsregeln ergeben, und welche Parkplätze belegt sind | Zero 2.0 | wie oben |
| [Zensus 2022](https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Zensus2022/_publikationen.html), Gebäude nach Baujahr im 100-m-Gitter | Baualter der Häuser: wie viele Häuser einer Gegend aus welcher Zeit sind. Welches Haus im Feld wie alt ist, ist geschätzt; Fenster, Läden und Verkleidung sind danach erfunden, wie sie in der Zeit üblich waren | [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0) | **© Statistische Ämter des Bundes und der Länder, 2025, Daten verändert** |
| [basemap.de](https://basemap.de) Web Vektor | Straßen- und Wegenetz, Wald, Gewässer, Gebäude außerhalb der Gemeinde; Wald, Straßen und Wege um die Karte | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | **© GeoBasis-DE / [BKG](https://www.bkg.bund.de) (2026) CC BY 4.0, Daten verändert** |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Gehwege, Haltestellen, Schilder, Tempolimits, Bänke, Parkbuchten; Wegweiser, Hochsitze, Bänke und Wegkreuz an Wald- und Feldwegen; markierte Wanderwege und ihre Zeichen, Belag der Wege, Hydranten, Funkmast, Quelle, Wasserbehälter; Hochspannungsmasten und Portale des Umspannwerks; Verlauf des Emsbachs und wo er im Rohr fließt; Gebäude und Türme auf dem Großen und Kleinen Feldberg; Lage der Straßenachsen | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | **© OpenStreetMap-Mitwirkende** |
| [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (Mapzen, AWS) | Höhen am Kartenrand und der Landschaft bis 9,6 km um die Karte | [siehe Liste](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) | **Europe terrain data produced using Copernicus data and information funded by the European Union - EU-DEM layers. SRTM and GMTED2010 terrain data courtesy of the U.S. Geological Survey.** |
| naturgucker.de: NABU\|naturgucker, über GBIF.org (abgerufen am 26.12.2026), [doi.org/10.15468/uc1apo](https://doi.org/10.15468/uc1apo) | Welche Tiere rund um Oberems in welchem Monat gesehen wurden: Auswahl der Vogelstimmen, Zug der Kraniche, Rotmilan, Buntspecht, Eichhörnchen, Fuchs. Nur Anzahlen, ohne Namen, Tage und Orte; wo die Tiere im Spiel leben und was sie tun, ist erfunden | CC BY 4.0 | naturgucker.de, NABU\|naturgucker, CC BY 4.0, Daten zusammengefasst |
| [Deutscher Wetterdienst (DWD)](https://www.dwd.de), abgerufen beim Spielen über [Bright Sky](https://brightsky.dev) | Echtes Wetter: Regen und Temperatur aus Waldems-Reinborn, Sicht, Wolken und Wind aus der Vorhersage. Liegender Schnee ist daraus geschätzt, aus dem Wind auch, in welche Richtung Frankfurt startet und landet. Im Repo liegen keine Wetterdaten | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de) | **Deutscher Wetterdienst, CC BY 4.0, Daten vereinfacht** |

## Vorlagen für einzelne Orte

| Ort | Vorlage |
|---|---|
| Altes Rathaus, Brunnen | Gemeinfreie Fotos von Karsten Ratzke (Karsten11), Wikimedia Commons |
| Kirche und Baudenkmäler | Beschreibungen in [DenkXweb](https://denkxweb.denkmalpflege-hessen.de), Landesamt für Denkmalpflege Hessen |
| Feuerwehrhaus | Gemeinfreie Fotos von Karsten Ratzke (Karsten11), Wikimedia Commons, und Außenaufnahmen auf der Website der [Feuerwehr Oberems](https://www.feuerwehr-oberems.de) (abgerufen Dezember 2026); Größe und Dach nach Vermessung und Luftbild. Vereinfacht nachgebaut, die Rückseite ist erfunden |
| Löschfahrzeug, Halle und Mission „Feueralarm“ | Fahrzeug nach Fotos des LF 10 auf der Website der [Feuerwehr Oberems](https://www.feuerwehr-oberems.de) (abgerufen Dezember 2026), Maße daraus geschätzt. Einsatzkleidung nach Fotos auf der Website der [Feuerwehr Glashütten](https://feuerwehr-glashuetten.com) (abgerufen Dezember 2026). Ohne Wappen, Herstellerlogos und Kennzeichen. Halle innen bis auf das rote Band erfunden. Alle Einsätze sind erfunden, das brennende Haus wird ausgelost |
| Kindergarten | Nach je einer Außenaufnahme bei der [Kirchengemeinde](https://www.xn--lukasgemeinde-glashtten-upc.org/kita-oberems) (im Kita-Konzept) und bei [webKITA](https://www.webkita.de/glashuetten/details/einrichtung/2) (abgerufen Dezember 2026), Ostseite, Eingang und Klettergerüst nach einem Foto vom Spielplatz, das für das Spiel bereitgestellt wurde; Größe, Dächer, Schuppen und Zaun nach Vermessung und Luftbild. Vereinfacht nachgebaut. Das Schild und die Mitte der Südseite sind erfunden |
| Deutsches Haus, Fassaden, Mauern und Markierungen an der Durchgangsstraße (Frankfurter Straße, Hauptstraße) | Eigene Aufnahme aus dem fahrenden Auto, Dezember 2026; Lage nach Vermessung und Luftbild. Vereinfacht nachgebaut, Rückseiten und verdeckte Teile sind erfunden |
| Alte Schule (Frankfurter Straße 4) | Ansicht zur Straße wie oben. Baujahr 1855 und der gemauerte Anbau von 1935 nach der Beschlussvorlage 863/GV/XIX der Gemeinde Glashütten (2024). Die Rückseite ist erfunden |
| Kopfsteinpflaster auf dem Brunnenplatz, in der Gasse nach Süden und im Hof daneben | Eigene Ortskenntnis. Umriss nach den Hausfronten, das Muster ist nicht das echte |
| Kfz-Werkstatt (Eckgasse), Tagungshotel Collegium (Wüstemser Straße), Dach und Parkplatzseite des Deutschen Hauses | Nach Außenaufnahmen auf den Websites der Betriebe ([kfz-lau.de](http://www.kfz-lau.de), [collegium-glashuetten.de](https://www.collegium-glashuetten.de), [zdhs.de](https://www.zdhs.de), abgerufen Dezember 2026); Form nach Vermessung. Vereinfacht nachgebaut, ohne Logos. Nicht abgebildete Seiten und die geparkten Autos sind erfunden |
| Wohnhaus Hauptstraße 27c | Nach Bauplänen und privaten Fotos vereinfacht nachgebaut, Pläne und Fotos sind nicht im Repo. Genaue Plätze von Pflanzen und Möbeln sind geschätzt |
| Panoramatafel und Bank auf dem Hühnerberg | Erfunden, am wirklichen Ort ist keine Tafel bekannt. Sie steht am Weg nördlich des bewaldeten Gipfels, weil dort die Sicht frei ist. Skyline und sichtbare Berge sind aus offenen Höhendaten (Terrain Tiles) berechnet, ohne Bäume; Lage und Höhe der Gipfel aus [Wikidata](https://www.wikidata.org) (CC0) |
| Limes, Wachtposten „Emsbachtal“, Pfeilerbau, Glasöfen, Tafeln, Glasbank | Wall, Hügel und Öfen aus dem Geländemodell DGM1, Lage und Namen aus OpenStreetMap, Maße und Geschichte nach den Wikipedia-Artikeln „Kleinkastell Maisel“ und „Glashütte an der Emsbachschlucht“. Aussehen der Tafeln, Pavillon, Nebenöfen sowie Höhe, Dächer und Farben der römischen Bauten sind erfunden |
| Beilstein, Großer und Kleiner Zacken und weitere Felsen | Lage und Namen aus OpenStreetMap und basemap.de, Form nach dem Geländemodell DGM1 (ohne Überhänge). Schichten, Risse und Farben sind erfunden |
| Stollen „Bärenhöhle“, Sportplatz im Süden | Standort aus OpenStreetMap. Aussehen des Stolleneingangs, Tore und Linien des Platzes sind erfunden |
| Wegweiser, Hochsitze, Bänke, Rastplatz und Wegkreuz an Wald- und Feldwegen | Standorte, Ziele und Entfernungen aus OpenStreetMap, neben den Weg gerückt. Formen erfunden. Wegweiser ohne eingetragene Ziele zeigen nur Pfeile |
| Stempelstellen | Kästen und Standorte sind erfunden, Vorbild sind Stempelkästen an Wanderwegen |
| Zeichen der Wanderwege | Verlauf und Art der Zeichen aus OpenStreetMap, vereinfacht nachgezeichnet. An welchem Baum oder Pfosten sie hängen, ist erfunden |
| Funkmast, Hydranten, Quelle, Waldkindergarten | Standorte (und die Höhe des Mastes) aus OpenStreetMap, Aussehen erfunden |
| Umspannwerk und 110-kV-Leitung | Standorte der Masten und Portale aus OpenStreetMap, Lage der Geräte und des Zauns aus dem Orthofoto DOP20, Masthöhen aus den Schatten darin geschätzt. Ein Foto wurde nicht gefunden: Mastform, Einzelheiten der Geräte und die übrigen Höhen sind nach typischen Anlagen erfunden |
| Türme auf dem Großen Feldberg, Häuser auf beiden Feldbergen | Standorte und Grundmaße aus OpenStreetMap, Höhen der drei Türme aus OpenStreetMap und den Wikipedia-Artikeln [Fernmeldeturm Großer Feldberg](https://de.wikipedia.org/wiki/Fernmeldeturm_Gro%C3%9Fer_Feldberg) und [Sendeanlagen auf dem Großen Feldberg](https://de.wikipedia.org/wiki/Sendeanlagen_auf_dem_Gro%C3%9Fen_Feldberg) (nur Zahlen). Farben, Haushöhen, Dicke der Masten, die Antenne auf dem Aussichtsturm und die roten Lichter in der Nacht sind erfunden |

Von keinem dieser Orte ist ein Foto im Repo oder im Spiel enthalten.

## Texturen, Modelle, Schrift, Code

| Quelle | Was | Lizenz |
|---|---|---|
| [Poly Haven](https://polyhaven.com) | `plastered_wall`, `brown_planks_03`, `roof_slates_03`, `concrete_wall_008`, `brick_wall_10`, `clay_roof_tiles_03`, `roof_tiles_14`, `asphalt_04`, `concrete_pavers_02`, `forest_leaves_02`, `withered_grass`, `rock_face_03`, `bark_brown_02`, Zweige aus `fir_sapling_medium`, Himmel `kloofendal_48d_partly_cloudy_puresky` | CC0 1.0 |
| [ambientCG](https://ambientcg.com) | `Grass001`, `LeafSet001`, `LeafSet010`, `LeafSet024` | CC0 1.0 |
| [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) | Neun Figuren, zwei Einsatzuniformen der Feuerwehr (umgemalt) und die Bewegungen, vereinfacht | MIT, © 2020 Microsoft, Text in `game/rocketbox-LICENSE.txt` |
| [Open Robotics](https://app.gazebosim.org/OpenRobotics/fuel/models) (Gazebo Fuel) | Autos (`Hatchback`, `Prius Hybrid`), angepasst, Markenzeichen entfernt. Bus, Kastenwagen, Traktor, Schafe und Segelflugzeug sind selbst gebaut | CC0 1.0 |
| [Fox](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/Fox) von PixelMannen (Modell, CC0), tomkranis (Skelett und Bewegungen), Umwandlung AsoboStudio und scurest | Fuchs, Hunde und Katzen: Grundlage, vereinfacht, umgeformt und neu gefärbt | CC BY 4.0 |
| [Eastern Chipmunk](https://sketchfab.com/3d-models/eastern-chipmunk-1320a3d484234c19a7d825bda3071c2c) von RISD Nature Lab | Eichhörnchen: Grundlage, vereinfacht, umgeformt und neu gefärbt | CC BY 4.0 |
| [Crow](https://sketchfab.com/3d-models/crow-45a169ef98804f06a9b7a4af1a04d6f9) von zixisun02 | Krähe, Buntspecht, Beine des Spatzen: Grundlage, vereinfacht, umgeformt und neu gefärbt | CC BY 4.0 |
| [White-throated Sparrow](https://sketchfab.com/3d-models/white-throated-sparrow-b410847e9cc84531b3ac8df338486c10) von MooreLab | Spatz: Grundlage, vereinfacht, umgeformt und neu gefärbt | CC BY 4.0 |
| [stork](https://sketchfab.com/3d-models/stork-224ec84e92424611a1ba9178b663be0b) von chernyi.r | Kranich und alle Flügel: Grundlage, vereinfacht, umgeformt und neu gefärbt | CC BY 4.0 |
| [Free Eagle](https://sketchfab.com/3d-models/free-eagle-9f25e7c83840435396225970ba47b75e) von Filip | Bussard und Rotmilan: Grundlage, vereinfacht, umgeformt und neu gefärbt | CC BY 4.0 |
| [Street Lamp 01](https://polyhaven.com/a/street_lamp_01) (Poly Haven) | Laternen im alten Dorf, vereinfacht, ohne Leiterarm, neu gefärbt | CC0 1.0 |
| [LED Parking light 2](https://sketchfab.com/3d-models/led-parking-light-2-dcc7238701624cfc8b2190b7fa09dbf7) von Streetlights & ETC (daffyxxcoolxx) | Straßenlampen, vereinfacht, verkleinert, Mast schlanker, neu gefärbt | CC BY 4.0 |
| [TrafficLight](https://sketchfab.com/3d-models/trafficlight-9fc58f987ce7439eafcecc22fe44f4bd) von businessyuen | Fußgängerampel, vereinfacht, auf deutsche Maße gebracht, neu gefärbt, Männchen selbst gezeichnet, ohne Lautsprecher | CC BY 4.0 |
| [Crosswalk button for pedestrian (Prague Czechia)](https://sketchfab.com/3d-models/crosswalk-button-for-pedestrian-prague-czechia-ef73d66a962d4eed804d6e9b0f052ddd) von Goromor (gorllu) | Taster der Fußgängerampel, vereinfacht | CC BY 4.0 |
| [Modular Street Seating](https://polyhaven.com/a/modular_street_seating) (Poly Haven) | Bänke, aus Teilen zusammengesetzt, vereinfacht, neu gefärbt | CC0 1.0 |
| [Wooden Picnic Table](https://polyhaven.com/a/wooden_picnic_table) (Poly Haven) | Rasttische, vereinfacht, gekürzt, neu gefärbt | CC0 1.0 |
| [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01) (Poly Haven) | Form der Felsen und Steine, stark vereinfacht | CC0 1.0 |
| [Rock Moss Set 02](https://polyhaven.com/a/rock_moss_set_02) (Poly Haven) | Form der Felsen und Steine, stark vereinfacht | CC0 1.0 |
| [Outdoor Table Chair Set 01](https://polyhaven.com/a/outdoor_table_chair_set_01) (Poly Haven) | Gartentische und Klappstühle, vereinfacht, neu gefärbt | CC0 1.0 |
| [Plastic Monobloc Chair 01](https://polyhaven.com/a/plastic_monobloc_chair_01) (Poly Haven) | Gartenstühle, vereinfacht | CC0 1.0 |
| [Barrel 02](https://polyhaven.com/a/Barrel_02) (Poly Haven) | Regentonnen, vereinfacht, neu gefärbt | CC0 1.0 |
| [Planter Box 03](https://polyhaven.com/a/planter_box_03) (Poly Haven) | Hochbeete, vereinfacht, neu gefärbt | CC0 1.0 |
| [Planter Pot Clay](https://polyhaven.com/a/planter_pot_clay) (Poly Haven) | Blumentöpfe, vereinfacht | CC0 1.0 |
| [Garden Gnome](https://polyhaven.com/a/garden_gnome) (Poly Haven) | Gartenzwerge, vereinfacht | CC0 1.0 |
| [Watering Can Metal 01](https://polyhaven.com/a/watering_can_metal_01) (Poly Haven) | Gießkannen, vereinfacht | CC0 1.0 |
| [d3-celestial](https://github.com/ofrohn/d3-celestial) von Olaf Frohn | Sternkatalog bis 5,2 mag | BSD 3-Clause |
| E. M. Standish, JPL | Genäherte Bahnelemente der Planeten | Fakten, keine Lizenz nötig |
| [Three.js](https://threejs.org) r188 | 3D-Bibliothek | MIT |
| [Baloo 2](https://github.com/EkType/Baloo2) | Schrift, liegt im Repo | SIL OFL 1.1 |

## Busse

Fahrweg und Haltestellen entsprechen den echten Linien. Die Abfahrten der Linien 60, 81, 83, 223 und 233 stammen aus dem Datensatz „ÖPNV Deutschland“ von [gtfs.de](https://gtfs.de), Datengrundlage DELFI e. V., Stand 26.12.2026, Lizenz [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de), gekürzt auf Oberems. Ohne Gewähr, aktuelle Zeiten stehen auf rmv.de.
