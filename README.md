# Nieren-Bilanz – Android-App

Eine einfache App zum Protokollieren von Einfuhr und Ausfuhr nach einer Nierentransplantation. Sie enthält dazu die Tageswerte aus dem Protokollheft („Datenerfassung“).

## Installation
1. `dist/Nieren-Bilanz-1.2.apk` aufs Handy kopieren (z. B. per Mail, Google Drive oder USB).
2. Die Datei antippen. Beim ersten Mal fragt Android, ob Installationen aus dieser Quelle erlaubt werden sollen. Das einmal bestätigen.
3. Wenn Play Protect warnt („unbekannte App“), auf „Trotzdem installieren“ tippen. Die App ist nicht im Play Store, deshalb kommt diese Warnung.

Voraussetzung: Android 8.0 oder neuer. Die App braucht kein Internet und keine Berechtigungen.

## Funktionen
- **Bilanz**: Die aktuelle Tagesbilanz (Einfuhr − Ausfuhr) steht immer groß oben. Darunter sieht man den Fortschritt zum Trinkziel. Einträge macht man mit einem Tipp auf die Schnellwerte (+100, +250 …) oder über „Andere …“ mit eigener Menge, Uhrzeit und Notiz. Auf der Seite gibt es außerdem einen Verlaufsgraphen für den Tag und eine Liste der Einträge zum Löschen und Rückgängigmachen.
  - Einfuhr: Getränk, Suppe/Essen, Infusion
  - Ausfuhr: Urin, Drainage (Fördermenge), Erbrechen/Sonstiges
- **Werte** (aus der Tabelle im Heft): Gewicht, Blutdruck morgens und abends, Temperatur, Blutzucker nüchtern, Stuhlgang, Schmerzen und Allgemeinbefinden (Skala 0–10). Dazu Besonderheiten zum Antippen (Übelkeit, Husten, Drainage oder Klammern entfernt …) und Laborwerte (Kreatinin, Kalium, Phosphat, Hb, optional Tacrolimus).
- **Verlauf**: Graphen für 7, 14, 30 oder 90 Tage: Einfuhr und Ausfuhr pro Tag, die Tagesbilanz und jeder andere Wert (z. B. Gewicht, Kreatinin, Blutdruck).
- **Tabelle**: Alle Tage im Aufbau wie im Heft. Man kann sie als Text teilen (z. B. per WhatsApp oder E-Mail an das Transplantationszentrum) oder als CSV für Excel speichern.
- **PDF-Berichte** (im Tab „Tabelle“): Zeitraum wählen (7, 14 oder 30 Tage oder alles), dann einen der beiden Berichte erstellen. Im Druckdialog „Als PDF speichern“ wählen, das PDF lässt sich danach teilen.
  - *Kurzbericht*: 1–2 Seiten mit Durchschnittswerten, Graphen für Einfuhr/Ausfuhr und Bilanz und einer Tagesübersicht (Bilanz, Gewicht, Blutdruck, Temperatur, Kreatinin, Besonderheiten).
  - *Ausführlicher Bericht*: zusätzlich Verlaufsgraphen für alle erfassten Werte, Tabellen für Bilanz, Vitalwerte und Laborwerte, die Besonderheiten und jeder einzelne Eintrag mit Uhrzeit.
  - Beispiele: `docs/beispiel-kurzbericht.pdf` und `docs/beispiel-ausfuehrlich.pdf` (mit erfundenen Daten).
- **Einstellungen** (Zahnrad): Name, Geburtsdatum, Fallnummer und Transplantationsdatum für die Berichte (zeigt dann „Tag X nach Tx“), Trinkziel, Uhrzeit für den Tagesbeginn (für die 24-Stunden-Sammlung, z. B. 6 Uhr), ob die Drainage zur Ausfuhr zählt, eigene Schnellwerte, Hell/Dunkel, Datensicherung speichern und laden.

Die Daten bleiben nur auf dem Handy (App-Speicher). Mach regelmäßig eine Sicherung, sie landet im Ordner „Downloads“.

## Neu bauen
`tools/build.py` baut die APK ohne Android SDK. Man braucht dafür JDK, Python mit `pyaxml`, `android.jar`, das `dalvik-dx`-Jar und `uber-apk-signer`:

```
python tools/build.py --android-jar android.jar --dx dalvik-dx-16.0.1.jar \
  --signer uber-apk-signer-1.3.0.jar --keystore tools/bilanz.jks
```

**Wichtig:** `tools/bilanz.jks` (Passwort `bilanz-app`) gut aufbewahren. Updates lassen sich nur mit demselben Schlüssel über die alte Version installieren, ohne dass Daten verloren gehen. Vor einem Update `VERSION_CODE` in `build.py` erhöhen.

Die App ersetzt keine ärztliche Beratung. Trinkziel und Grenzwerte legt das Transplantationszentrum fest.
