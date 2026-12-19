

import csv
import json
import os
import time

from pathlib import Path
from datetime import datetime, timezone

import board
import busio
from adafruit_ina219 import INA219


# ==================================================
# KONFIGURATION
# ==================================================

BASE_DIR = Path.home() / "syscrafting" / "ina219"
DATA_DIR = BASE_DIR / "data"

CSV_FILE = DATA_DIR / "ina219_measurements.csv"
STATE_FILE = DATA_DIR / "ina219_state.json"

I2C_ADDRESS = 0x40

MEASUREMENT_INTERVAL = 1.0  # Sekunden

# Der Energiezähler wird niemals automatisch zurückgesetzt.


# ==================================================
# VERZEICHNISSE ERSTELLEN
# ==================================================

DATA_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# ZEITFUNKTIONEN
# ==================================================

def current_timestamp():
    """Liefert den aktuellen Zeitstempel mit lokaler Zeitzone."""

    return datetime.now().astimezone().isoformat(timespec="seconds")


def current_utc_time():
    """Liefert die aktuelle UTC-Zeit."""

    return datetime.now(timezone.utc)


def format_runtime(seconds):
    """Wandelt Sekunden in Tage, Stunden, Minuten und Sekunden um."""

    seconds = max(0, int(seconds))

    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60

    return f"{days} Tage, {hours:02}:{minutes:02}:{seconds:02}"


# ==================================================
# ENERGIEZÄHLER LADEN
# ==================================================

def load_state():
    """
    Lädt den gespeicherten Energiezähler.

    Nur beim allerersten Start wird ein neuer Zähler
    mit 0 Wh angelegt.

    Eine beschädigte Zustandsdatei führt bewusst zu
    einem Programmabbruch, damit der Zähler nicht
    versehentlich zurückgesetzt wird.
    """

    if STATE_FILE.exists():

        try:
            with open(STATE_FILE, "r") as file:
                state = json.load(file)

            energy = float(state["total_energy_wh"])
            start_time = state["start_time"]

            # Gespeicherten Zeitstempel überprüfen.
            datetime.fromisoformat(start_time)

            if energy < 0:
                raise ValueError("Negativer Energiezähler")

            print("Gespeicherter Energiezähler geladen.")

            return energy, start_time

        except (OSError, ValueError, KeyError, TypeError,
                json.JSONDecodeError) as error:

            raise RuntimeError(
                f"Die Zustandsdatei {STATE_FILE} "
                f"konnte nicht korrekt gelesen werden. "
                f"Der Energiezähler wird NICHT zurückgesetzt. "
                f"Fehler: {error}"
            ) from error

    # Nur bei einer noch nicht vorhandenen Datei:
    # erster Programmstart.

    start_time = current_utc_time().isoformat()

    print("Erster Programmstart: Energiezähler beginnt bei 0 Wh.")

    return 0.0, start_time


total_energy_wh, start_time = load_state()


# ==================================================
# ENERGIEZÄHLER SPEICHERN
# ==================================================

def save_state():
    """
    Speichert den Energiezähler atomar.

    Zuerst wird eine temporäre Datei geschrieben.
    Anschließend ersetzt os.replace() die alte Datei.
    """

    state = {
        "total_energy_wh": total_energy_wh,
        "start_time": start_time,
        "updated_at": current_utc_time().isoformat()
    }

    temporary_file = STATE_FILE.with_suffix(".tmp")

    with open(temporary_file, "w") as file:

        json.dump(state, file, indent=4)

        file.flush()
        os.fsync(file.fileno())

    os.replace(temporary_file, STATE_FILE)


# ==================================================
# CSV-DATEI VORBEREITEN
# ==================================================

def prepare_csv():

    if not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0:

        with open(CSV_FILE, "w", newline="") as file:

            writer = csv.writer(file, delimiter=";")

            writer.writerow([
                "Zeitstempel",
                "Eingangsspannung_V",
                "Busspannung_V",
                "Shuntspannung_mV",
                "Strom_A",
                "Leistung_W",
                "Energie_Wh",
                "Energie_kWh",
                "Laufzeit_s"
            ])


# ==================================================
# CSV-MESSWERTE SCHREIBEN
# ==================================================

def write_csv(timestamp, source_voltage, bus_voltage,
              shunt_voltage, current, power,
              energy, runtime):

    with open(CSV_FILE, "a", newline="") as file:

        writer = csv.writer(file, delimiter=";")

        writer.writerow([
            timestamp,
            f"{source_voltage:.4f}",
            f"{bus_voltage:.4f}",
            f"{shunt_voltage:.4f}",
            f"{current:.6f}",
            f"{power:.6f}",
            f"{energy:.8f}",
            f"{energy / 1000:.10f}",
            f"{runtime:.1f}"
        ])

        file.flush()


# ==================================================
# INA219 INITIALISIEREN
# ==================================================

print()
print("Initialisiere INA219 ...")

i2c = busio.I2C(board.SCL, board.SDA)

sensor = INA219(i2c, addr=I2C_ADDRESS)

print("INA219 erfolgreich initialisiert.")


# ==================================================
# LAUFZEIT BERECHNEN
# ==================================================

def get_runtime():

    start = datetime.fromisoformat(start_time)

    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)

    elapsed = (current_utc_time() - start).total_seconds()

    return max(0, elapsed)


# ==================================================
# HAUPTPROGRAMM
# ==================================================

def main():

    global total_energy_wh

    prepare_csv()

    previous_power = None
    previous_time = None

    print()
    print("==============================================")
    print("             INA219 MESSPROGRAMM")
    print("==============================================")

    print(f"Messintervall:       {MEASUREMENT_INTERVAL:.1f} Sekunden")
    print(f"I2C-Adresse:         0x{I2C_ADDRESS:02X}")
    print(f"Shunt-Widerstand:    0,1 Ohm (R100)")
    print(f"Energie bisher:      {total_energy_wh:.6f} Wh")
    print(f"Energie bisher:      {total_energy_wh / 1000:.9f} kWh")
    print(f"Gesamtlaufzeit:      {format_runtime(get_runtime())}")

    print("----------------------------------------------")
    print("Messung gestartet.")
    print("Beenden mit STRG + C.")
    print("----------------------------------------------")

    next_run = time.monotonic()

    try:

        while True:

            # --------------------------------------
            # Messwerte auslesen
            # --------------------------------------

            bus_voltage = sensor.bus_voltage
            shunt_voltage = sensor.shunt_voltage
            current_ma = sensor.current

            # --------------------------------------
            # Einheiten umrechnen
            # --------------------------------------

            current_a = current_ma / 1000.0

            # Spannung am Raspberry Pi
            # (hinter dem Shunt)

            voltage = bus_voltage

            # Eingangsspannung vor dem Shunt

            source_voltage = (
                bus_voltage + shunt_voltage / 1000.0
            )

            # --------------------------------------
            # Leistung selbst berechnen
            # --------------------------------------

            power_w = voltage * current_a

            # --------------------------------------
            # Energieverbrauch integrieren
            # --------------------------------------

            measurement_time = time.monotonic()

            if previous_time is not None:

                elapsed = measurement_time - previous_time

                # Trapezregel:
                # Mittelwert aus vorheriger und aktueller Leistung.

                if 0 < elapsed <= MEASUREMENT_INTERVAL * 2.5:

                    average_power = (
                        previous_power + power_w
                    ) / 2.0

                    added_energy = (
                        average_power * elapsed / 3600.0
                    )

                    total_energy_wh += added_energy

                elif elapsed > MEASUREMENT_INTERVAL * 2.5:

                    print(
                        "WARNUNG: Längere Messunterbrechung. "
                        "Diese Zeit wird nicht in die Energie "
                        "eingerechnet."
                    )

            previous_power = power_w
            previous_time = measurement_time

            # --------------------------------------
            # Zeitangaben
            # --------------------------------------

            timestamp = current_timestamp()
            runtime = get_runtime()

            # --------------------------------------
            # Daten dauerhaft speichern
            # --------------------------------------

            save_state()

            write_csv(
                timestamp,
                source_voltage,
                voltage,
                shunt_voltage,
                current_a,
                power_w,
                total_energy_wh,
                runtime
            )

            # --------------------------------------
            # Messwerte anzeigen
            # --------------------------------------

            print()
            print("----------------------------------------------")

            print(f"Zeit:              {timestamp}")
            print(f"Eingangsspannung:  {source_voltage:.3f} V")
            print(f"Raspberry-Spannung:{voltage:.3f} V")
            print(f"Shuntspannung:     {shunt_voltage:.3f} mV")
            print(f"Stromaufnahme:     {current_a:.3f} A")
            print(f"Leistung:          {power_w:.3f} W")

            print(f"Energie:           {total_energy_wh:.6f} Wh")
            print(f"Energie:           {total_energy_wh / 1000:.9f} kWh")

            print(f"Laufzeit:          {format_runtime(runtime)}")

            # Hinweis auf die standardmäßige 2-A-Kalibrierung
            # der verwendeten Adafruit-Bibliothek.

            if abs(current_a) >= 1.8:

                print(
                    "WARNUNG: Strom nähert sich der "
                    "standardmäßigen 2-A-Kalibriergrenze."
                )

            print("----------------------------------------------")

            # --------------------------------------
            # Nächstes Messintervall planen
            # --------------------------------------

            next_run += MEASUREMENT_INTERVAL

            sleep_time = next_run - time.monotonic()

            if sleep_time > 0:

                time.sleep(sleep_time)

            else:

                # Bei Verzögerungen keinen Rückstand aufbauen.

                next_run = time.monotonic()

    except KeyboardInterrupt:

        print()
        print("Messprogramm wurde durch den Benutzer beendet.")

        save_state()

        print(f"Gespeicherte Energie: {total_energy_wh:.6f} Wh")
        print(f"Gespeicherte Energie: {total_energy_wh / 1000:.9f} kWh")
        print("Energiezähler bleibt für den nächsten Start erhalten.")


# ==================================================
# PROGRAMMSTART
# ==================================================

if __name__ == "__main__":
    main()

