# **Meine erste Website**
![Bild: syscrafting_home.png](syscrafting/png_jpeg_images/syscrafting_home.png)
<br>
<br>

## Der Raspberry PI3 als Server:
![Bild: Raspberry.png](syscrafting/png_jpeg_images/Raspberry.png)
<br>
<br>

## Die Website auf dem Mini-Server ist erreichbar unter:
**[www.syscrafting.de](https://www.syscrafting.de{:target="_blank"})**
<br>
<br>

## Meine Website als Langzeitprojekt

Auf dieser Website teile ich spannende Projekte, die mich faszinieren, mit anderen Interessierten.

Das erste Projekt auf meiner Website ist die Anleitung für das [Ren'Py Image Positioning Tool](https://www.syscrafting.de/ipt.html{:target="_blank"}).

Ren'Py Image Positioning Tool: [GitHub-Repository](https://github.com/Daniel180183/RenPy-Image-Positioning-Tool{:target="_blank"}).
<br>
<br>

### Messung des Stromverbrauchs des Raspberry-Servers mit dem INA219 Leistungssensormodul

![Bild: raspberry_ina219.png](syscrafting/png_jpeg_images/raspberry_ina219.png)
<br>
<br>

# Technische Dokumentation – syscrafting.de

## 1. Infrastruktur

Die Website syscrafting.de wird auf einem Raspberry Pi 3 gehostet. Die Domain ist bei DomainKnaller registriert. Cloudflare übernimmt die DNS-Verwaltung und die Verbindung zwischen dem öffentlichen Internet und dem lokalen Webserver.

Als Webserver kommt nginx zum Einsatz. Für die private Fernverwaltung und den Datenaustausch wird zusätzlich Tailscale verwendet.

## 2. Domainregistrierung – DomainKnaller

DomainKnaller ist der Domainregistrar.

Aufgaben:
- Registrierung der Domain syscrafting.de.
- Verwaltung der Domainregistrierung.
- Hinterlegung der Cloudflare-Nameserver.

Die DNS-Verwaltung erfolgt vollständig über Cloudflare.

## 3. Cloudflare

Cloudflare übernimmt DNS, Proxy, HTTPS und die Verbindung zum Raspberry Pi.

### DNS-Einträge

Es existieren drei Tunnel-Einträge:

| Hostname | Typ | Ziel |
|---|---|---|
| syscrafting.de | Tunnel | syscrafting-server |
| www.syscrafting.de | Tunnel | syscrafting-server |
| origin.syscrafting.de | Tunnel | syscrafting-server |

Alle Einträge verwenden den Cloudflare-Proxy.

### Cloudflare Tunnel

Tunnelname: syscrafting-server

Tunnel-ID: d8c4e6a1-4167-477b-bd6e-e1f0db3cdf37

Der Dienst cloudflared läuft auf dem Raspberry Pi und stellt eine ausgehende, verschlüsselte Verbindung zu Cloudflare her.

Dadurch sind keine eingehenden Portfreigaben am Router erforderlich.

## 4. nginx – Webserver

nginx läuft lokal auf dem Raspberry Pi und liefert die Website-Dateien aus.

Website-Verzeichnis:
/home/daniel/syscrafting

Wichtige Dateien:
- index.html
- ipt.html
- downloads.html
- style.css
- script.js
- images/

Lokale Webserver-Adresse:
http://127.0.0.1:80

### Zusammenspiel mit cloudflared

Die Konfiguration befindet sich unter:
/etc/cloudflared/config.yml

Die drei Hostnamen werden jeweils an folgenden lokalen Dienst weitergeleitet:
http://127.0.0.1:80

cloudflared stellt die Verbindung zu Cloudflare her. nginx übernimmt die Auslieferung der angeforderten Dateien.

## 5. Tailscale – privates Netzwerk

Tailscale ermöglicht den verschlüsselten Fernzugriff auf den Raspberry Pi.

Einsatzbereiche:
- SSH-Fernwartung.
- Verwaltung des Raspberry Pi.
- Dateiübertragung.
- Datenaustausch zwischen den eigenen Geräten.

Tailscale bildet ein privates virtuelles Netzwerk und ist unabhängig vom öffentlichen Website-Zugriff über Cloudflare.

## 6. Datenfluss

Öffentlicher Website-Zugriff:

Besucher → Domain → Cloudflare DNS/Proxy → Cloudflare Tunnel → cloudflared → nginx → Website-Dateien.

Privater Fernzugriff:

Eigener Computer/Laptop → Tailscale → Raspberry Pi.

## 7. Aufgabenverteilung

| Komponente    | Aufgabe                         |
|---------------|---------------------------------|
| DomainKnaller | Domainregistrierung |
| Cloudflare    | DNS, Proxy, HTTPS |
| Cloudflare Tunnel | Verbindung zum Raspberry Pi |
| cloudflared | Lokaler Tunnel-Dienst |
| nginx | Webserver |
| Raspberry Pi 3 | Hosting und Speicherung |
| Tailscale | Privater Fernzugriff |

## 8. Grundprinzip

Die öffentliche Website wird über Cloudflare und den Cloudflare Tunnel mit dem lokalen nginx-Webserver auf dem Raspberry Pi verbunden.

Tailscale stellt daneben einen separaten privaten Netzwerkzugang für Fernwartung und Datenaustausch bereit.

Beide Zugangswege erfüllen unterschiedliche Aufgaben und sind voneinander unabhängig.
