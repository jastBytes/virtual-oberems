# Virtual Oberems

[![Test](https://github.com/jastBytes/virtual-oberems/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/jastBytes/virtual-oberems/actions/workflows/test.yml) [![Lizenz: MIT, Daten ODbL und CC BY](https://img.shields.io/badge/Lizenz-MIT%20%2B%20offene%20Daten-blue.svg)](#lizenz)

**[▶ Jetzt im Browser spielen](https://jastbytes.github.io/virtual-oberems/)**

[Vorschau auf die nächste Version](https://jastbytes.github.io/virtual-oberems/preview/): der aktuelle Entwicklungsstand, noch unfertig und mit eigenem Spielstand

Ein Open-World-Spiel im Browser, das im echten Dorf Oberems (Gemeinde Glashütten, Taunus) spielt. Gelände, Häuser, Straßen und Bäume stammen aus öffentlichen Geodaten.

**📷 Fotos gesucht:** Hilf mit, Häuser, Bänke und Plätze genauer nachzubauen, und [schick Fotos aus Oberems per Mail](#fotos-schicken).

*A 3D open-world browser game set in the real German village of Oberems, built from open geodata. No build step, no server code, no tracking (it asks one service for the weather, see the privacy note in the game). The game is in German and English: it follows the language of your browser, and you can change it in the menu under Settings (“Einstellungen”). Code and developer docs are English.*

![Startbild: die Hauptstraße in einer Regennacht](docs/images/title.jpg)

| Hauptstraße | Regennacht |
|---|---|
| ![Hauptstraße](docs/images/main_street.jpg) | ![Regennacht](docs/images/night.jpg) |

| Winter | Herbst |
|---|---|
| ![Winter](docs/images/winter.jpg) | ![Herbst](docs/images/autumn.jpg) |

| Schafe hüten | Segelflug |
|---|---|
| ![Schafe](docs/images/sheep.jpg) | ![Segelflugzeug](docs/images/glider.jpg) |

| Deutsches Haus | Handy |
|---|---|
| ![Deutsches Haus](docs/images/house.jpg) | <img src="docs/images/phone.jpg" width="180" alt="Handy"> |

## Was drin ist

### Welt

- Das Dorf mit echten Hausformen, Grundstücken und Höhen, dazu 3 × 3 km Umgebung bis zum römischen Limes und Blick auf den Feldberg in der Ferne
- Felder, auf denen je nach Jahreszeit Getreide oder Raps wächst
- Markierte Wanderwege mit ihren Wegzeichen an den Bäumen. Wege und alte Flurnamen lassen sich auf der Karte im Menü einblenden
- Reisen zu jeder Adresse im Dorf, im Menü oder mit einem Link wie [#Hauptstraße-27c](https://jastbytes.github.io/virtual-oberems/#Hauptstraße-27c). Nach der Reise steht der Link in der Adresszeile
- Eigene Startposition: „Hier starten“ im Menü merkt sich Ort und Blick für jeden weiteren Start auf diesem Gerät. „Weiter“ auf dem Startbildschirm bringt dich dahin, wo du zuletzt warst

### Fahren und Missionen

- Neun Missionen, 22 Stempelstellen und fünf Fotoaufträge
- Autos, Geländewagen, Traktor, Kipper, Segelflugzeug und ein Löschfahrzeug der Feuerwehr
- Auch jedes parkende Auto lässt sich fahren. Vom Fahrersitz siehst du Lenkrad, Tacho und Karte (Kamera „aus den Augen“)
- Jedes zweite Auto ist ein E-Auto, erkennbar am E auf dem Kennzeichen (die Auswahl ist erfunden)
- Navigation zu Missionszielen und zu jedem Ort, den du im Menü wählst („Hinführen“): mit Pfeilen auf der Straße, der Route auf der Minikarte und Abbiegehinweisen mit Straßennamen
- Verkehr, der sich an die Tempolimits hält und hupt, wenn du vor ihm auf die Straße läufst, und die Busse 60, 81, 83, 223 und 233 nach dem echten Fahrplan, in denen du mitfahren kannst

### Tiere, Leute und Geräusche

- Leute, die mit dem Hund Gassi gehen, und Katzen in den Gärten. Die zutraulichen Tiere lassen sich streicheln (Hunde, Katzen und ihre Namen sind erfunden)
- Spatzen und Krähen, die auffliegen, wenn du näher kommst, und Bussarde und Rotmilane, die dir beim Segelfliegen den Aufwind zeigen
- Tiere, die rund um Oberems wirklich gesehen wurden: Kraniche auf dem Zug, Buntspecht, Eichhörnchen und in der Dämmerung ein Fuchs
- Echte Geräusche je nach Ort, Jahreszeit und Wetter, mit Kopfhörern räumlich: Vögel, Grillen, Brunnen, Bach, Schafe und Kirchenglocke

### Himmel, Wetter und Jahreszeiten

- Echte Uhrzeit mit Sonne, Mond, Sternen und Planeten am richtigen Platz
- Das echte Wetter von Oberems nach Daten des Deutschen Wetterdienstes, alle 15 Minuten neu. Ohne Verbindung denkt sich das Spiel ein Wetter aus. Du kannst es auch selbst einstellen
- Jahreszeiten nach Datum, auf Wunsch Schnee oder Regen mit nassen, spiegelnden Straßen
- Talnebel, aus dem der Hühnerberg herausragt und über dem das Segelflugzeug schwebt, und Gewitter mit Blitz und Donner. Wenn du im System weniger Bewegung eingestellt hast, siehst du keine Blitze
- Rauch über den Schornsteinen, wenn es kalt ist
- Feuerwerk an Silvester: ab 18 Uhr einzelne Raketen, um Mitternacht über dem ganzen Dorf (wer wo zündet, ist erfunden)
- Flugzeuge, die in Frankfurt landen oder starten, je nach Wind in die eine oder andere Richtung, mit Lichtern in der Nacht und einem Grollen, das wie in echt verzögert ankommt. Ab und zu zieht hoch oben eines mit Kondensstreifen vorbei

### Fotos

- Fotomodus: Die Welt steht still, die Kamera fliegt frei. Uhrzeit, Wetter und Zoom sind wählbar, auf „maximal“ auch Unschärfe und Schärfepunkt wie bei einer Kamera. Danach geht es genau dort weiter, wo du aufgehört hast
- Foto als Postkarte „Gruß aus Oberems“, zum Teilen am Handy oder zum Speichern. Ein erfüllter Fotoauftrag steht mit auf der Karte

### Grafik und Technik

- Drei Grafikstufen. „Maximal“ gibt es auch für starke Handys, dort wählst du es selbst im Menü
- Auf „maximal“ Bewegungsunschärfe beim Drehen und Fahren und leichte Unschärfe in der Ferne, im Menü abschaltbar. Wenn du im System weniger Bewegung eingestellt hast, ist beides zunächst aus
- Helligkeit, die sich wie das menschliche Auge an Wald, Schnee und Nacht anpasst
- Sichtweite automatisch nach Bildrate oder fest eingestellt
- Sparmodus für schwache Geräte, im Menü umschaltbar: kleine Texturen, weniger Bäume, keine Schatten und Effekte. Auf der Xbox ist er voreingestellt. Stürzt das Spiel auf einem Handy oder der Xbox beim Laden ab, startet es danach automatisch im Sparmodus
- Leistungsmessung im Menü: testet die gewählte Grafikstufe auf zehn Kamerafahrten bei verschiedenem Wetter, Tag und Nacht, und erstellt einen Bericht zum Kopieren oder Melden
- Fehler melden aus dem Menü oder dem Fotomodus: öffnet das Formular bei GitHub mit Ort, Gerät und Einstellungen und stellt ein Bild zum Einfügen bereit
- Auf Deutsch und Englisch, je nach Sprache des Browsers oder nach Wahl im Menü

## Starten

Das Spiel ist auf [GitHub Pages](https://jastbytes.github.io/virtual-oberems/) direkt im Browser verfügbar. In Chrome lässt es sich auch als App installieren (Menü → „App installieren“ bzw. „Zum Startbildschirm hinzufügen“). Eine Internetverbindung ist trotzdem nötig. Gibt es eine neue Version, während das Spiel offen ist, erscheint im Menü der Knopf „Neue Version laden“.

Es gibt nichts zu bauen. Nötig ist nur ein kleiner Webserver, weil Browser die Daten nicht direkt von der Festplatte laden:

```bash
python3 -m http.server 8000 -d game
```

Dann <http://localhost:8000> öffnen.

## Steuerung

| Taste | Wirkung |
|---|---|
| Maus | Umsehen |
| W A S D | Bewegen, Lenken |
| Umschalt / Leertaste | Rennen / Springen, Bremsen, in der Kurve driften |
| E | Aktion: einsteigen, Mission starten, ansprechen, Fahrplan lesen |
| C / H | Kamera (nah, weit, aus den Augen) / Hupe, zu Fuß rufen, im Löschfahrzeug Blaulicht und Sirene |
| Leertaste oder Maustaste halten | Mit dem Feuerwehrschlauch löschen |
| T / N | Uhrzeit / Wetter (klar, Regen, Schnee, Nebel, Gewitter) |
| F | Fotomodus: Kamera mit W A S D bewegen, mit E und Q höher und tiefer, Umschalt schneller, Maus ziehen zum Umsehen, Mausrad für den Zoom. F löst aus, Escape beendet |
| Escape, M | Pause und Menü |

Das Menü hat vier Seiten: Karte (Punkte antippen oder Adresse wählen, hinreisen oder sich hinführen lassen, Wanderwege oder Flurnamen einblenden, Startposition festlegen), Missionen (hinreisen, hinführen lassen, die laufende abbrechen oder neu starten, Liste der Stempel), Einstellungen (Spielfigur, Tempo und Richtung beim Umsehen, Uhrzeit, Wetter, Jahreszeit, Grafik) und Hilfe. Die Einstellungen gibt es auch schon auf dem Startbildschirm.

Beim ersten Spielen erklären kurze Tipps die Steuerung, einer nach dem anderen. Im Menü unter Hilfe lassen sie sich noch einmal zeigen.

Am Handy erscheinen Stick und Knöpfe auf dem Bildschirm: Auge = Kamera, Sprechblase oder Horn = rufen und hupen, Pfeil = springen (im Auto bremsen), Hand = Aktion. Ein Gamepad geht auch:

| Gamepad | Im Spiel | Im Fotomodus |
|---|---|---|
| Linker Stick | Laufen, ganz gedrückt rennen, Fahren | Kamera bewegen |
| Hintere Schultertasten (LT / RT) | Bremsen und rückwärts / Gas geben | |
| Rechter Stick | Umsehen | Umsehen |
| Taste unten | Springen, Bremsen | Höher |
| Taste rechts | Aktion | |
| Taste links | Hupe | |
| Taste oben | Kamera | Tiefer |
| Start | Pause | Beenden |
| View | Fotomodus | Auslösen |

In den Menüs wählst du mit Stick oder Steuerkreuz aus und bestätigst mit der Taste unten. Die Taste rechts geht zurück, die vorderen Schultertasten (LB / RB) blättern.

## Aufbau

```
game/            das fertige Spiel, so wie es ausgeliefert wird
tests/           Tests im echten Browser
tools/pipeline/  Skripte, die aus Geodaten die Spieldaten erzeugen
tools/models/    Skripte für die realistischen Autos und Figuren
tools/textures/  Materialien packen
tools/three/     Three.js bündeln
docs/            Technik und Datenherkunft
```

Mehr dazu in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) und [docs/DATA.md](docs/DATA.md). Hinweise für KI-Assistenten stehen in [AGENTS.md](AGENTS.md).

## Testen

```bash
make check                    # schnelle Prüfungen: Syntax, Namen, Übersetzung, Lizenzen
make test                     # alles, ohne Grafikkarte über 20 Minuten
make test CASES="start sky"   # nur einzelne
make view X=-203 Z=-1         # Bilder von einem Ort, liegen danach in tests/out
```

`make` allein listet alle Aufgaben auf. Was die Tests brauchen, landet in `.venv`.

## Bekannte Grenzen

- Fenster, Türen und Farben der meisten Häuser sind erfunden. An der Durchgangsstraße (Frankfurter Straße, Hauptstraße) folgen Farben und Materialien einer Aufnahme vom Dezember 2026, die genaue Lage der Fenster nicht. Mit [deinen Fotos](#fotos-schicken) wird es genauer.
- An engen Stellen ist die Straße schmaler gezeichnet, zum Beispiel in der Friedhofstraße.
- Der Busfahrplan hat den Stand vom Dezember 2026, mit eigenen Zeiten für Samstage und für Sonn- und Feiertage. Werktags gelten die Zeiten eines Schultags, in den Ferien weichen sie ab. Es fahren höchstens zwei Busse gleichzeitig.
- Die Flugzeuge sind keine echten Flüge. Der Realität entspricht, dass in Frankfurt meist nach Westen gestartet und gelandet wird, bei Ostwind umgekehrt, und dass von 23 bis 5 Uhr Nachtruhe herrscht. Wege, Höhen und Zeiten über Oberems sind angenommen, und die Flugzeuge sind größer gezeichnet, als du sie in echt sehen würdest.
- Die automatischen Tests laufen nur mit Software-Grafik, nicht auf echten Grafikkarten und Handys.

## Fotos schicken

Du kennst Oberems oder wohnst dort? Hilf mit, das Dorf genauer nachzubauen: Schick Fotos von Häusern, Bänken, Plätzen und anderen Dingen an **[virtual-oberems@jast-bytes.de](mailto:virtual-oberems@jast-bytes.de?subject=Fotos%20aus%20Oberems)**. Mit Hilfe von KI werden sie im Spiel nachgebaut.

- **Hilfreich:** selbst aufgenommen, in voller Größe, von vorn und schräg von der Seite. Schreib dazu, wo das ist, falls möglich mit der genauen Adresse, und ungefähr, wann das Foto entstanden ist.
- **Bitte nicht:** Personen, Kennzeichen, Bilder aus Google Maps oder Street View. Privathäuser nur, wenn es dein eigenes ist oder die Bewohner einverstanden sind.
- **Was mit den Fotos passiert:** Sie dienen nur als Vorlage und werden dafür von einem KI-Dienst ausgewertet. Sie werden nicht veröffentlicht. Mail und Fotos werden nach dem Nachbauen gelöscht.
- **Auf Wunsch wirst du genannt:** Schreib dazu, mit welchem Namen oder Spitznamen du in den Quellen stehen möchtest. Ohne Wunsch bleibst du ungenannt. Die Quellen sind öffentlich, im Spiel und auf GitHub.

Im Spiel findest du den Aufruf auf dem Startbildschirm und im Menü unter Hilfe, beide Male als „Fotos schicken“.

## Fehler melden und mitmachen

Etwas ist kaputt, sieht falsch aus oder ist im echten Oberems anders? Am einfachsten geht es aus dem Spiel: Menü → Hilfe → „Fehler melden“, oder im Fotomodus nach dem Auslösen. Ort, Gerät, Version und Einstellungen stehen dann schon im Formular, das Bild fügst du dort ein.

Du kannst den Fehler auch [direkt bei GitHub melden](https://github.com/jastBytes/virtual-oberems/issues/new/choose), die Formulare führen dich durch die nötigen Angaben. Am meisten helfen:

1. **Ein Bild:** Taste F oder der Knopf mit dem Fotoapparat, dann auslösen. Auf der Postkarte stehen Ort und Uhrzeit schon drauf. Bei Knöpfen und Menüs ein normaler Screenshot.
2. **Der Ort:** ein Screenshot der Karte im Menü mit dem Punkt „Du“.
3. **Die Schritte** bis zum Fehler, dazu Gerät, Browser und Grafikstufe.
4. **Bei Abstürzen** der Bericht von [dieser Diagnoseseite](https://jastbytes.github.io/virtual-oberems/?diagnose), bei Ruckeln der aus Menü → Einstellungen → „Leistung messen“. Beide haben am Ende den Knopf „An GitHub melden“.

Zum Melden brauchst du ein Konto bei GitHub, und alles dort ist öffentlich. Wenn du selbst etwas ändern willst, findest du den Einstieg in [CONTRIBUTING.md](CONTRIBUTING.md). Sicherheitslücken bitte nicht öffentlich melden, sondern wie in [SECURITY.md](SECURITY.md) beschrieben.

## Lizenz

| Teil | Lizenz |
|---|---|
| Programmcode, Werkzeuge, Dokumente | [MIT](LICENSE) |
| Weltdaten `game/data.json`, `game/fields.json`, `game/osm.json` | [ODbL 1.0](LICENSES/ODbL-1.0.txt) |
| Gemalte Bodenkarten `game/map.jpg`, `game/l*.jpg`, `game/n*.jpg`, `game/p*.jpg`, `game/s*.jpg`, `game/v.jpg`, Umland `game/far.*`, Tiere `game/animals.bin` | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) |
| Materialien `game/mat_*.webp`, `game/leaf.webp`, `game/sky.webp`, Bänke, Felsen und Gartensachen `game/props.bin` | [CC0 1.0](LICENSES/CC0-1.0.txt) |
| Tonaufnahmen `game/sounds.bin` | [CC0 1.0](LICENSES/CC0-1.0.txt), Martinshorn [CC BY 4.0](LICENSES/CC-BY-4.0.txt), „Hallo“ [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |
| Fahrzeuge `game/cars.bin`, `game/car_*.bin` | [MIT](LICENSE) |
| Figuren `game/people*` | [MIT](game/rocketbox-LICENSE.txt) |
| Three.js, Sternkatalog, Schrift | MIT, BSD 3-Clause, OFL 1.1 |

Alle Quellen mit den nötigen Vermerken stehen in [CREDITS.md](CREDITS.md) und im Spiel unter „Quellen und Datenschutz“. Die Zuordnung je Datei ist in [REUSE.toml](REUSE.toml) festgehalten. Wenn du das Spiel weitergibst, musst du diese Vermerke sichtbar lassen.

Das Projekt ist kein Angebot der Gemeinde Glashütten oder der genannten Stellen und nicht mit ihnen verbunden.
