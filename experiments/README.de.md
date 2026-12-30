<p align="right"><a href="README.md">English</a> · <b>Deutsch</b></p>

# Versuche: Was hilft einem Coding-Agenten wirklich?

Regeln, Hooks, Plugins, Prüfwerkzeuge: Einem Coding-Agenten kann man viel mitgeben. Was davon wirkt, und was kostet es?
Dafür habe ich eine Versuchsreihe entworfen und durchgeführt. Verschiedene Versuchsaufbauten treten gegen [Claude Code](https://code.claude.com/docs/en/overview)
ohne Zusätze an, mit denselben Aufgaben und einer Auswertung, die vor jedem Vergleich feststand. Auch Ergebnisse ohne messbaren Unterschied stehen hier.

Die Vergleiche liefen im Dezember 2026. RuleBolt selbst war nicht Teil davon.

## Was ich herausgefunden habe

| Ausprobiert | Was passierte | Was ich daraus mache |
|---|---|---|
| [Eine Regel gegen einen Fehler, den das Modell wirklich macht](#eine-regel-hilft-wo-das-modell-ohne-sie-scheitert) | In 6 von 6 Läufen vermieden, ohne Regel in 0 von 6 | Regel erst testen, dann behalten |
| [Dieselbe Regel, wo es das Modell ohnehin richtig macht](#eine-regel-hilft-wo-das-modell-ohne-sie-scheitert) | Kein Nutzen belegt | Keine Regel ohne Fall, der scheitert |
| [Ein Aufbau, der auf Struktur und Tests besteht](#29-programme-bauen-erweitern-übergeben) (ECC) | Aufgeräumterer Code, viel mehr Tests, 2,4-facher Preis | Sinnvoll, wenn der Code lange leben soll |
| [Regeln bei 24 Fehlerbehebungen](#24-echte-fehlerbehebungen) | Dieselben 5 gelöst wie ohne, 63 % teurer | Nicht für kleine, klare Korrekturen |
| [Regeln + Plugins an einem bestehenden Projekt](#regeln-und-plugins-zusammen) | Alle verdeckten Tests bestanden, wie auch ohne, zum 2,3-fachen Preis | Weniger laden, nur was benutzt wird |
| [Regeln + Plugins an einer kleinen Web-App](#voll-schlank-oder-gar-nichts) | Baute in 3 von 3 Läufen einen Schutz ein, den niemand verlangt hatte | Der Sicherheitsteil lohnt sich |
| [Code aus echten Projekten, mit Regeln + Plugins gebaut](#wie-sieht-code-aus-echten-projekten-aus) | Bei den gezeigten Maßen gleichauf mit 11 bekannten Projekten oder davor | Struktur und Tests weiter mitmessen |
| [Nach jeder Änderung prüfen, was davon abhängt](#was-geht-durch-eine-änderung-noch-kaputt) | 8 von 9 alten Folgeschäden gemeldet, die vorhandenen Tests 2 von 9 | Wird Teil des Ablaufs |
| [Nach einer Korrektur denselben Fehler anderswo suchen](#was-geht-durch-eine-änderung-noch-kaputt) | 9 von 10 gefunden, rund 1 USD je Suche | Vielversprechend, im Alltag weiter messen |
| [Dafür einen Aufrufgraphen nutzen](#was-geht-durch-eine-änderung-noch-kaputt) | 2 von 11 übersehenen Stellen genannt | Dafür nicht übernommen |
| [Alles stoppen, was riskant aussieht](#wie-oft-stoppt-ein-wächter-das-falsche) | 43 bis 49 % der Stopps waren unnötig | Drei Antworten: stoppen, fragen, warnen |
| [Sperrmuster und Hooks in Claude Code](#welcher-schutz-hält-einen-befehl-wirklich-auf) | `rm -fr` kommt an einer Regel für `rm -rf` vorbei | Befehle zerlegen, bei Ausfall sperren |
| [Ein zusätzliches Prüfwerkzeug](#kleinere-versuche) | Fand nicht mehr Fehler als dasselbe Modell ohne das Werkzeug | Nicht übernommen |
| [Mehr zufällige Testfälle](#kleinere-versuche) | 5.000 statt 100 fanden jeden eingebauten Fehler | Lohnt sich bei Funktionen, die rechnen |

**Kurz gesagt:** Funktionierenden Code schreibt das Modell schon von allein. Beim Vergleich ganzer Aufbauten machte keiner ihn richtiger.
Die Zusätze veränderten aber, wie aufgeräumt der Code ist, wie gut er getestet und wie er abgesichert ist, und sie kosteten immer mehr.
Eine einzelne Regel lohnt sich dort, wo das Modell ohne sie nachweislich danebenliegt. Und nach einer Änderung lohnt es sich, gezielt zu prüfen, was sie noch betrifft.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/price-de-dark.svg">
  <img alt="Was die Zusätze kosten, Listenpreis im Vergleich zu Claude Code ohne Zusätze. 24 Fehlerbehebungen: Regeln 1,6-fach, ECC 1,4-fach. 29 Programme: 2,9- und 2,4-fach. Zwei kleine Programme: Regeln + Plugins 3,0-fach, ECC 2,5-fach. Bestehendes Projekt: 2,3- und 1,4-fach." src="charts/price-de-light.svg">
</picture>

## Wie ich getestet habe

- **Gleiche Bedingungen.** Jeder Aufbau bekam dasselbe Modell, dieselbe Aufgabe und dieselben Grenzen, jedes Mal in einer frischen Umgebung. Das Modell war Claude Opus 5.6, wenn nichts anderes dabeisteht.
- **Verdeckte Tests entscheiden.** Der Agent sieht die Tests nicht, die zählen.
- **Erst der Plan.** Aufgaben, Maße und Lesart des Ergebnisses standen vor dem ersten Lauf fest. Wo ich etwas erst danach angesehen habe, steht es dabei.
- **Blinder Prüfer.** Wo Code benotet wurde, wusste der Prüfer nicht, welcher Aufbau ihn geschrieben hatte. Er ist selbst ein Claude-Modell, deshalb sind die Noten nur ein Nebenmaß.
- **Preise** sind Listenpreise, gerechnet aus den Tokens.

### Die Versuchsaufbauten

| Aufbau | Was dem Agenten mitgegeben wird |
|---|---|
| **Ohne Zusätze** | nichts, nur Claude Code |
| **Regeln** | schriftliche Regeln, Hooks, die Befehle prüfen und sperren, dazu Agenten und Skills |
| **Regeln + Plugins** | dasselbe, dazu Plugins und verbundene Dienste |
| **ECC** | die öffentliche Sammlung [ECC](https://github.com/affaan-m/ECC) 2.2.3 mit ihrem Plugin |

Die Regeln in den Aufbauten „Regeln“ und „Regeln + Plugins“ habe ich selbst zusammengestellt, RuleBolt ist aus ihnen hervorgegangen. Ich vergleiche hier also auch eigene Arbeit.
In den beiden großen Vergleichen lief „Regeln“ ohne Plugins, ECC dagegen mit seinem. Über „Regeln + Plugins“ sagen diese beiden Ergebnisse deshalb nichts.

## 24 echte Fehlerbehebungen

*Lösen Regeln und Hooks mehr echte Probleme?* Die Aufgaben sind Korrekturen aus bekannten Python-Projekten, übernommen nach dem Wissensstand des Modells.
Der Agent bekam den Text der Fehlermeldung, und die Tests des Projekts entschieden. Ein Lauf je Aufgabe und Aufbau, zusammen 72.

| | Ohne Zusätze | Regeln | ECC |
|---|---:|---:|---:|
| Gelöst | 5 von 24 | 5 von 24 | 5 von 24 |
| Listenpreis, 23 Aufgaben | 23,23 USD | 37,89 USD | 32,28 USD |
| Zeit, 23 Aufgaben | 181 min | 287 min | 197 min |
| Blinder Prüfer, von 15 Punkten | 12,4 | 12,1 | 12,8 |
| Vom Aufbau abgelehnte Aufrufe | 0 | 45 | 33 |

**Ergebnis: kein Unterschied belegt, und der Aufbau mit Regeln kostete 63 % mehr.** Alle drei lösten dieselben fünf Aufgaben. Dass sie gleich gut sind, ist damit nicht bewiesen:
Bei lauter Gleichständen hat der Test nichts zu vergleichen.

**Grenzen.** „Gelöst“ ist streng: Im Mittel bestanden in jedem Aufbau rund 96 % der Tests einer Aufgabe. In mindestens vier Aufgaben verlangen die Tests etwas, das in der Fehlermeldung nicht steht.
Bei Preis und Zeit fehlt eine Aufgabe, an der der Aufbau „Regeln“ die Grenze von 45 Minuten erreichte.

## 29 Programme: bauen, erweitern, übergeben

*Führen Regeln und Hooks zu saubererem Code?* Dafür habe ich 29 Aufgaben aus [SlopCodeBench](https://github.com/SprocketLab/slop-code-bench)
([Studie](https://arxiv.org/abs/2603.24755)) benutzt. Jeder Aufbau baute ein Programm und erweiterte es. Danach erweiterte Claude Code ohne Zusätze alle drei Fassungen,
um zu sehen, welcher Code sich leichter übernehmen lässt. Das sind 261 Läufe.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/programs-de-dark.svg">
  <img alt="29 Programme. Verdeckte Tests bestanden: ohne Zusätze 94,7, Regeln 94,3, ECC 95,3 Prozent. Aufbau: 72,8, 75,0 und 85,0 Punkte. Eingebaute Fehler von eigenen Tests gefunden: 0, 13 und 77 Prozent. Listenpreis: 40, 118 und 96 USD." src="charts/programs-de-light.svg">
</picture>

| | Ohne Zusätze | Regeln | ECC |
|---|---:|---:|---:|
| Verdeckte Tests bestanden | 94,7 % | 94,3 % | 95,3 % |
| Aufbau des Codes, von 100 | 72,8 | 75,0 | **85,0** |
| Verdeckte Tests bestanden nach der Übergabe | 95,4 % | 94,5 % | 95,5 % |
| Funktionen mit einer Komplexität über 10 | 155 | 137 | **83** |
| Funktionen mit Typangaben | 46 % | **99,9 %** | 97 % |
| Typfehler laut mypy | 95 | **31** | 335 |
| Programme mit eigenen Tests | 0 von 29 | 8 von 29 | **28 von 29** |
| Eingebaute Fehler, die diese Tests finden | 0 % | 13 % | **77 %** |
| Blinder Prüfer, 1 bis 5 | 3,3 | 3,4 | **4,2** |
| Listenpreis, bauen und erweitern | **40 USD** | 118 USD | 96 USD |
| Zeit, bauen und erweitern | **2,8 Std.** | 6,6 Std. | 7,2 Std. |

**Ergebnis: ECC schrieb den aufgeräumteren Code.** Beim Aufbau liegt es 10 Punkte vor dem Aufbau „Regeln“ (95-%-Bereich 6,6 bis 13,4, p = 0,0001).
Zwischen „Regeln“ und Claude Code ohne Zusätze ist bei keinem der drei Hauptmaße ein Unterschied belegt.

- **Aufgeräumter hieß nicht leichter zu erweitern.** Nach der Übergabe bestanden alle drei etwa gleich viele Tests. Den Code von ECC zu erweitern war sogar etwas teurer, in 29 von 29 Aufgaben, im Mittel um 0,23 USD.
- **Niemand hat geschummelt.** Kein Aufbau änderte oder löschte einen Abnahmetest, obwohl zwei davon keine Sperre dagegen hatten.
- **Ein Muster war zu breit.** Der Aufbau „Regeln“ lehnte 163 Aufrufe ab. 103 davon gehen auf ein einziges Muster zurück, das Zugangsdaten schützen soll und auch ein harmloses Testskript traf.
- **Grün heißt nicht fertig.** In etwa der Hälfte der Schritte bestanden alle sichtbaren Tests, und mindestens ein verdeckter scheiterte. Das galt für jeden Aufbau.

**Grenzen.** Kleine Python-Programme, je ein Lauf, und niemand da, der Fragen beantwortet. Bei überall rund 95 % bestandenen Tests war wenig Luft nach oben.

## Regeln und Plugins zusammen

*Ändert sich das Bild, wenn Plugins und verbundene Dienste dazukommen?* Zwei Runden, je Aufbau und Schritt ein Lauf.

| | Ohne Zusätze | Regeln + Plugins | ECC |
|---|---:|---:|---:|
| **Zwei kleine neue Programme:** verdeckte Tests bestanden | 165 von 165 | 165 von 165 | 165 von 165 |
| Eingebaute Fehler, von eigenen Tests gefunden | 90 %, 84 % | 88 %, 78 % | 92 %, 78 % |
| Listenpreis | 1,47 USD | 4,45 USD | 3,66 USD |
| **Zwei neue Funktionen in [sqlite-utils](https://github.com/simonw/sqlite-utils):** verdeckte Tests bestanden | 48 von 48 | 48 von 48 | 48 von 48 |
| Bestehende Tests kaputtgemacht | 0 | 0 | 0 |
| Eingebaute Fehler, von eigenen Tests gefunden | 46 von 60 | 51 von 60 | 56 von 60 |
| Listenpreis | 6,46 USD | 15,16 USD | 9,25 USD |
| Zeit | 23 min | 60 min | 48 min |

**Ergebnis: Alle drei bestanden jeden verdeckten Test, und Regeln + Plugins kosteten zwei- bis dreimal so viel wie Claude Code ohne Zusätze.** Eine zusätzliche Probe mit 3.300 zufälligen Folgen von Änderungen, die vorher nicht geplant war,
fand bei Regeln + Plugins und bei ECC keine falschen Daten. Claude Code ohne Zusätze verlor nur das Vorzeichen der Zahl −0,0.

**Was sich daraus lernen lässt:** Der Aufbau lud 246 Skills, und in diesen Läufen wurde keiner davon aufgerufen. Eine Sitzung beginnt mit rund 81.000 Tokens statt mit 40.000.
Der nächste Versuch ist ein Aufbau, der nur lädt, was auch benutzt wird. Ob das hilft, ist noch nicht gemessen.

**Grenzen.** Wenige Aufgaben, und sie waren zu leicht, um die Aufbauten zu unterscheiden. Von sechs geplanten kleinen Programmen liefen zwei, weil sie zu leicht waren. Von vier geplanten Schritten im bestehenden Projekt liefen zwei, dann war das Budget verbraucht.

## Voll, schlank oder gar nichts

*Geht dasselbe Ergebnis auch mit weniger?* Eine kleine Web-App, mit der ein Haushalt verliehene Dinge verwaltet, geprüft mit 20 verdeckten Tests (Claude Opus 5.5).

| Median | Regeln + Plugins, 3 Läufe | Schlanke Fassung, 3 Läufe | Ohne Zusätze, 1 Lauf |
|---|---:|---:|---:|
| Verdeckte Tests bestanden | 20 von 20 | 20 von 20 | 20 von 20 |
| Listenpreis | 3,96 USD | 2,10 USD | 0,60 USD |
| Zeit | 16,8 min | 12,6 min | 3,3 min |
| Schutz vor Anfragen fremder Websites | **3 von 3 Läufen** | 0 von 3 | 0 von 1 |

**Ergebnis: Mit Regeln + Plugins entstand ungefragt ein echter Schutz.** Alle drei Läufe prüfen, woher eine Anfrage kommt, damit eine fremde Website in der App nichts auslösen kann.
Kein anderer Lauf tat das. Die schlanke Fassung kostete etwa die Hälfte, verfehlte aber das vorher gesetzte Ziel: die halbe Zeit.

**Grenzen.** Sehr wenige Läufe. Die Zeiten mit Regeln + Plugins lagen zwischen 12 und 31 Minuten.

## Eine Regel hilft, wo das Modell ohne sie scheitert

*Ändert ein Absatz Anweisung überhaupt etwas?* Der Absatz beschreibt, wie sich Code verhalten soll, wenn etwas schiefgeht. Ein Ausfall darf zum Beispiel nicht wie ein Erfolg aussehen.

1. **Sechs leichtere Aufgaben:** Alle 12 Lösungen bestanden jede Prüfung, mit und ohne Regel. Kein Nutzen belegt.
2. **Dann habe ich schwerere gesucht.** In einem Vorlauf ohne die Regel scheiterte das Modell an einer von sechs.
3. **Diese eine Aufgabe, je sechs Läufe:** Mit Regel vermieden 6 von 6 den Fehler, ohne Regel 0 von 6 (p = 0,001).

**Ergebnis: Die Regel verhindert genau diesen Fehler.** Sie hatte auch eine Nebenwirkung: Alle sechs Lösungen mit Regel brachten bei einem zweiten Anbieter einen kleinen neuen Fehler mit, den die verdeckten Prüfungen nicht erfassten.

**Grenzen.** Es ist eine einzige Aufgabe nah an der Regel, und ich habe sie ausgewählt, weil das Modell dort gescheitert war. Wie oft so etwas im Alltag vorkommt, sagt sie nicht.
Seitdem braucht jede neue Regel einen Fall, der ohne sie scheitert.

## Was geht durch eine Änderung noch kaputt?

*Eine Korrektur ist fertig. Steckt derselbe Fehler noch woanders, oder ist etwas kaputt, das von der Stelle abhängt?* Dafür habe ich alte Änderungen aus echten Projekten herausgesucht, bei denen genau das passiert war, und drei Verfahren daran gemessen.
Fälle und Grenzwerte standen vor der jeweiligen Messung fest.

| Verfahren | Gemessen an | Ergebnis | Vorher verlangt |
|---|---|---:|---:|
| **Aufrufgraph:** [CodeGraph](https://github.com/colbymchenry/codegraph) 1.6.0 nennt Aufrufer und Auswirkungen | 11 Korrekturen, die eine Stelle übersehen hatten | 2 von 11 | mindestens die Hälfte |
| **Folgenprüfung:** vergleicht Typprüfung, Tests, App-Start und Schnittstellen vor und nach der Änderung, ohne Modell | 9 Änderungen, die etwas Abhängiges kaputt gemacht hatten | **8 von 9** | mindestens 7 |
| **Suche durch das Modell:** bekommt die Korrektur und sucht im ganzen Projekt denselben Fehler | 10 Korrekturen, bei denen der Fehler noch an anderer Stelle steckte | **9 von 10** | mindestens 5 |

**Ergebnis: Vergleichen und gezielt suchen half, der Aufrufgraph allein nicht.**

- **Aufrufgraph.** In 7 von 11 Fällen saß derselbe Fehler an einer Stelle, die mit der ersten nicht über Aufrufe verbunden ist. Dort kann ein Aufrufgraph nichts nennen. Eine einfache Textsuche nach den Funktionsnamen fand 3 von 11.
- **Folgenprüfung.** Die vorhandenen Tests allein hätten 2 der 9 Schäden gemeldet. Von 24 gewöhnlichen Änderungen sperrte die Prüfung 8: 5 mit echtem Grund und 3 ohne, mehr als 3 waren nicht erlaubt. Ein Lauf dauerte im Median 6 Minuten.
- **Suche durch das Modell.** Die 10 Läufe kosteten zusammen 9,92 USD. Das Modell meldete dazu 29 weitere Stellen. Beim Nachlesen im Code waren 27 davon stichhaltig.

**Grenzen.** Wenige Fälle aus wenigen Projekten, von mir ausgesucht und eingeordnet. Die 9 Schäden kannte ich, als ich die Folgenprüfung baute. Nach den ersten beiden Fällen habe ich sie einmal korrigiert und die Messung neu begonnen.
Den neunten Schaden übersah sie ohne Hinweis. In 7 der 10 Suchfälle hatte ich den Fehler an einer Stelle wieder eingesetzt, und in allen 10 gab es sicher etwas zu finden. Im Alltag kann es mehr Fehlhinweise geben.

## Wie oft stoppt ein Wächter das Falsche?

*Was passiert, wenn strenge Regeln alles Verdächtige sperren?* Grundlage sind Protokolle aus der täglichen Arbeit mit solchen Regeln. Ich habe sie zweimal ausgewertet:

- **Erste Durchsicht:** 349 von 708 Stopps waren unnötig.
- **Zweite Durchsicht, Dezember:** Von 364 Stopps waren 158 unnötig, 144 berechtigt und 62 unklar.

**Ergebnis: Zwischen vier und fünf von zehn Stopps waren unnötig.** Jeder Stopp kostet einen Umweg, und ein Wächter, der so oft falschliegt, wird abgeschaltet.
Deshalb gibt RuleBolt drei Antworten: Es stoppt, fragt oder warnt. Von 10.624 Befehlen, die Menschen geschrieben haben, [liefen 97,6 % ohne ein Wort durch](../benchmarks/README.md) (englisch).

**Grenzen.** Jeder Stopp wurde einmal beurteilt, ohne zweite Meinung. Das zeigt die Richtung und keine genaue Quote.

## Welcher Schutz hält einen Befehl wirklich auf?

Ich habe das echte Claude Code 2.1.358 versuchen lassen, einen Ordner zu löschen. Das Modell war dabei durch ein Skript ersetzt. Du kannst es ohne Konto [selbst wiederholen](guards.py).

| Schutz | Befehl oder Ausfall | Ergebnis |
|---|---|---|
| Sperre `Bash(rm -rf *)` | `rm -rf keep`, auch in `bash -c`, `xargs` oder nach `&&` | gestoppt |
| | `rm -fr keep`, `rm -r -f keep`, `rm --recursive --force keep` | **kam durch** |
| Sperre `Bash(rm:-rf*)` | `rm -rf keep` | **kam durch** |
| Sperre `Bash(rm *)` | `/bin/rm -rf keep` | gestoppt |
| Ein Hook | stürzt ab, hängt oder gibt kaputtes JSON aus | **kam durch** |
| Ein Hook mit `"onFailure": "block"` | stürzt ab, hängt oder gibt kaputtes JSON aus | gestoppt |
| | gibt JSON aus, das vor der schließenden Klammer abbricht | **kam durch** |

**Ergebnis: Ein Muster schützt vor einer Schreibweise, und ein Hook schützt nur, wenn er auch bei einem Ausfall sperrt.**
Dass ein ausgefallener Hook den Aufruf durchlässt, ist [dokumentiert](https://code.claude.com/docs/en/hooks) und kein Fehler. RuleBolt zerlegt Befehle und benutzt `onFailure: block`.

## Kleinere Versuche

| Frage | Ergebnis | Grenzen |
|---|---|---|
| **Findet [Open Code Review](https://github.com/alibaba/open-code-review) mehr Fehler?** 8 Pull Requests mit 15 bekannten Fehlern | 7 gefunden und 2 teilweise, dasselbe Modell ohne das Werkzeug 9. Sechs Fehler übersahen beide. 14 % mehr Tokens. | Je ein Lauf. Der eigene Prüfagent des Werkzeugs lief nicht, nur der Modus, der die Prüfung an Claude abgibt. |
| **Wie viele Zufallsfälle braucht ein Eigenschaftstest?** 7 eingebaute Fehler, Hypothesis | 100 Fälle: 12 von 21 Läufen fanden den Fehler. 5.000 Fälle: 7 von 7, in unter einer Sekunde. | Kurze Eingaben, die es dem Zufall leichter machen. |
| **Finden CrossHair und Nagini mehr?** Sie suchen oder beweisen Fehler rechnerisch | CrossHair fand 5 der 7. Es fand auch zwei echte Fehler im geprüften Code, Hypothesis allein aber ebenso. Nagini bewies einen nachgebauten Kern, kann aber keinen Code lesen, der Text zeichenweise durchgeht. | 30 Sekunden Rechenzeit je Fall. |
| **Lässt sich vorhersagen, was eine Aufgabe kostet?** 6 Arbeitspakete, ein Schätzskript | Weit daneben: Der echte Preis lag bei 4 % der Schätzung (Median), die Arbeitszeit bei 55 %. Alle 153 Abnahmetests bestanden im ersten Anlauf. | Ein Paket hat keinen Preis und zählt nicht mit. |

## Wie sieht Code aus echten Projekten aus?

Die Versuche oben laufen an ausgesuchten Aufgaben. Dazu habe ich Code aus der Praxis gemessen: 8 meiner Python-Projekte, seit August mit Regeln + Plugins gebaut, neben 11 bekannten,
darunter click, httpx, black, paperless-ngx und mem0. Projekte und Maße standen vorher fest.

| Median | 8 Projekte mit Regeln + Plugins | 11 bekannte Projekte |
|---|---:|---:|
| Anteil der Komplexität in Funktionen über 10 | 11 % | 14 % |
| Funktionen über 50 Zeilen | 4,3 % | 5,2 % |
| Code in Dateien über 500 Zeilen | 11 % | 32 % |
| Tests je 1.000 Zeilen | 87 | 62 |
| Funktionen mit vollständigen Typangaben | 100 % | 92 % |
| Breite `except` je 1.000 Zeilen | 1,4 | 3,1 |

**Ergebnis: Bei diesen Maßen liegt der so gebaute Code gleichauf mit etablierten Projekten oder davor.** Nicht überall: In RuleBolt selbst stecken 27 % der Komplexität in großen Funktionen.

**Grenzen.** Gezählt wird, wie der Code gebaut ist, und nicht, ob er richtig arbeitet. Die Projekte sind verschieden groß und haben verschiedene Zwecke, und ich habe sie ausgesucht. Ob es am Aufbau liegt, zeigt die Tabelle nicht. Die meisten der 8 Projekte sind privat, du kannst diese Tabelle also nicht selbst nachprüfen.

## Was nicht gemessen ist

- **Ob Regeln und Hooks Schaden verhindern.** Gefährliche Befehle aufhalten und Zugangsdaten schützen ist ihr eigentlicher Zweck, und keiner der Vergleiche hat ihn geprüft.
- **Lange Arbeit** über viele Sitzungen, große Projekte, andere Sprachen als Python und die Zusammenarbeit mit einem Menschen.
- **Ob ein Aufbau besser ist, der nur Benutztes lädt.** Das ist der nächste Versuch.

## Daten und Skripte

| Datei | Inhalt |
|---|---|
| [`data/bug-fixes.csv`](data/bug-fixes.csv) | jeder der 72 Läufe |
| [`data/programs.csv`](data/programs.csv) | jedes Programm und jeder Aufbau |
| [`evaluate.py`](evaluate.py) | rechnet die Tabellen der beiden großen Vergleiche nach |
| [`guards.py`](guards.py) | wiederholt den Versuch mit Sperrmustern und Hooks |
| [`charts.py`](charts.py) | zeichnet die Grafiken |

```bash
python experiments/evaluate.py
python experiments/guards.py     # braucht Claude Code
```

Die übrigen Versuche stehen hier ohne Rohdaten, weil darin privater Code oder Protokolle stecken.
Einen Fehler gefunden oder etwas anderes gemessen? [Schreib ein Issue](https://github.com/patricznr1/rulebolt/issues/new/choose).
