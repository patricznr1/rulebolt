<p align="right"><a href="README.md">English</a> · <b>Deutsch</b></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img alt="RuleBolt. Regeln für Coding-Agenten, die wirklich gelten." src="assets/banner-light.svg">
</picture>

RuleBolt ist ein Plugin für [Claude Code](https://code.claude.com/docs/en/overview). Es prüft jeden Shell-Befehl, jedes Lesen und jede
Änderung einer Datei, **bevor** sie passiert, und hält auf, was du bereuen würdest: überschriebene Git-Historie, verratene Schlüssel,
gelöschte Arbeit und Tests, die nur grün aussehen.

Du kannst „nie force-pushen“ in deine `CLAUDE.md` schreiben. Meistens hält sich der Agent daran. RuleBolt ist für das eine Mal, wo er es nicht tut.

<p align="center"><img alt="RuleBolt beantwortet vier Befehle: pytest läuft, pytest mit tail bekommt eine Warnung, git push --force und das Lesen von .env werden gestoppt" src="assets/demo.svg" width="900"></p>

## Installieren

In Claude Code:

```text
/plugin marketplace add patricznr1/rulebolt
/plugin install rulebolt@rulebolt
```

Mehr ist nicht nötig. Du brauchst Claude Code ab 2.1.295, Python ab 3.9 und unter Windows außerdem Git Bash. `/rulebolt:status` zeigt, welche Regeln gelten und was sie gestoppt haben.

Zum Entfernen: `/plugin uninstall rulebolt@rulebolt` und `/plugin marketplace remove rulebolt`. Einstellungen und Protokoll verschwinden mit.

## Was es tut

- **Stoppen:** Löschen von System-, Home- oder Projektordner, Force-Push, `--no-verify`, Lesen, Ausgeben oder Verschicken von Geheimnissen, echte Schlüssel in Dateien.
- **Dich fragen:** Ordner löschen, nicht gesicherte Arbeit verwerfen, direkt auf main pushen, Daten oder Infrastruktur zerstören, Skripte aus dem Internet ausführen, Tests löschen.
- **Warnen:** Testläufe, deren Fehler in einer Pipe verschwinden, neu übersprungene Tests, verschluckte Fehler, SQL aus zusammengesetzten Texten.

Jede Antwort sagt, **warum** und **was stattdessen geht**. So kann der Agent weiterarbeiten. Alle 21 Regeln stehen im [Regelkatalog](docs/rules.md) (englisch).

## Wie es funktioniert

RuleBolt sucht nicht nach Wörtern. Es zerlegt einen Befehl und schaut, welche Programme wirklich laufen, auch in `sudo`, `bash -c`, `xargs`
oder `find -exec`. Deshalb bleibt `echo 'rm -rf /'` erlaubt, und `sudo bash -c "cat .env | base64"` wird gestoppt.

Es ist reines Python auf deinem Rechner. Kein Modell entscheidet mit, RuleBolt verschickt nichts, und deine Befehle werden nicht gespeichert.

## Stört es?

Wir haben es an **10.624 Shell-Befehlen** gemessen, die Menschen für echte Aufgaben geschrieben haben. **97,6 %** liefen ohne ein Wort durch,
bei 2,1 % fragt RuleBolt nach, 0,3 % stoppt es. 16 der 28 Stopps waren strenger als nötig. Dieselben Befehle haben geholfen, die Regeln zu verbessern,
ein blinder Test ist das also nicht. [Verfahren und alle Zahlen](benchmarks/README.md) (englisch).

## Was hilft einem Coding-Agenten wirklich?

Das teste ich in einer Versuchsreihe. Versuchsaufbauten mit Regeln, Hooks und Plugins, darunter die Regeln, aus denen RuleBolt entstanden ist, treten gegen Claude Code
ohne Zusätze an: bei 24 echten Fehlerbehebungen, 29 Programmen und einem bestehenden Projekt. Das habe ich unter anderem gelernt:

- **Eine Regel hilft dort, wo das Modell ohne sie scheitert.** Ein einziger Absatz verhinderte einen Fehler in 6 von 6 Läufen. Ohne ihn trat der Fehler in allen 6 auf.
- **Mehr Zusätze machten den Code nicht richtiger.** Sie veränderten Aufbau, Tests und Sicherheit und kosteten das 1,4- bis 3-Fache.
- **Nach einer Änderung prüfen, was davon abhängt.** Ein Vergleich vorher und nachher meldete 8 von 9 alten Folgeschäden. Die vorhandenen Tests allein hätten 2 gemeldet.
- **Wächter, die oft falschliegen, werden abgeschaltet.** Daher kommen die drei Antworten.

[Alle Versuche mit Zahlen, Grenzen und Daten](experiments/README.de.md)

## Was es nicht ist

RuleBolt fängt Fehler ab. Es ist **keine Sandbox**, und ein Programm, das daran vorbeiwill, kommt daran vorbei.
Die [bekannten Lücken](docs/limits.md) stehen mit Beispielen da, und ein Test hält die Liste aktuell.

## Anpassen

Jede Regel lässt sich auf `block`, `ask`, `warn` oder `off` stellen. Die Datei `.rulebolt.json` in einem Projekt darf Regeln **nur verschärfen**.
Darüber kann ein fremdes Repository deine Regeln also nicht lockern. Über seine Claude-Code-Einstellungen kann es Plugins aber [ganz abschalten](docs/limits.md#a-project-can-switch-rulebolt-off). [Alle Einstellungen](docs/configuration.md) (englisch).

[MIT-Lizenz](LICENSE) · [Mitmachen](CONTRIBUTING.md) · Von [Patric Zeller](https://github.com/patricznr1)

<sub>RuleBolt ist ein unabhängiges Projekt und gehört nicht zu Anthropic. Claude ist eine Marke von Anthropic.</sub>
