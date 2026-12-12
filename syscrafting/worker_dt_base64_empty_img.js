
// @ts-nocheck

const TUNNEL_HOST = "origin.syscrafting.de";

const OFFLINE_HTML = `<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="30">
    <link rel="icon" href="data:,">
    <title>syscrafting.de</title>

    <style>
      html {
        background-color: #232629;
      }

      .logo-header {
        position: sticky;
        top: 0;
        right: 0;
        height: 40px;
        width: 100%;
        z-index: 1;
      }

      .logo-website {
        width: clamp(280px, 20.833vw, 400px);
        height: auto;
        position: absolute;
        top: 5px;
        right: 5px;
        margin-left: auto;
        opacity: 1;
        transition: none;
      }

      h1.titel-errorpage {
        position: relative;
        left: clamp(14px, 1.04vw, 20px);
        color: #b9c16e;
        font-size: clamp(24px, 1.563vw, 30px);
        max-width: calc(100% - 300px);
      }

      .error {
        position: relative;
        left: clamp(14px, 1.04vw, 20px);
        color: #9b0303;
        font-size: clamp(24px, 1.563vw, 30px);
        max-width: calc(100% - 300px);
      }

      h2.text-errorpage {
        position: relative;
        left: clamp(14px, 1.04vw, 20px);
        color: #b9c16e;
        font-size: clamp(15px, 1.563vw, 18px);
        max-width: calc(100% - 300px);
      }

      .frame-link {
        background-color: #232629;
        color: #af4700;
        font-family: inherit;
        font-weight: 600;
        font-size: 18px;
        display: inline-block;
        position: relative;
        padding: 8px 16px;
        border: 2px solid transparent;
        text-decoration: none;
        left: clamp(20px, 3.646vw, 70px);
        cursor: pointer;
        transition: color 0.3s ease;
      }

      .frame-link:hover {
        color: #d18b45;
      }

      .frame-link::before {
        content: "";
        position: absolute;
        inset: 5px;
        border: 2px solid #af4700;
        border-radius: 10px;
        transition: inset 0.3s ease, border-color 0.3s ease;
        pointer-events: none;
      }

      .frame-link:hover::before {
        inset: 0;
        border-color: #d18b45;
      }

      .frame-link::after {
        display: none;
      }
    </style>
</head>

<body>
    <header class="logo-header">
        <img src="data:images/png;base64,"
          class="logo-website"
          alt="Website Logo"
    </header>

    <div>
        <h1 class="titel-errorpage">Willkommen auf syscrafting.de!</h1>
        <h1 class="error">Der Server ist momentan offline.</h1>
        <h2 class="text-errorpage">Diese Seite aktualisiert sich automatisch in <span id="countdown">30</span> Sekunden.</h2>

        <nav>
            <button class="frame-link" onclick="window.location.reload()">Seite jetzt neu laden.</button>
        </nav>
    </div>

    <script>
      let seconds = 30;
      const countdownEl = document.getElementById("countdown");

      const timer = setInterval(() => {
        seconds--;
        if (seconds > 0) {
          countdownEl.textContent = seconds;
        } else {
          clearInterval(timer);
          countdownEl.textContent = "0";
          window.location.reload();
        }
      }, 1000);
    </script>
</body>
</html>`;


export default {
  async fetch(request, env, ctx) {
    const originalUrl = new URL(request.url);
    const isStaticAsset = /\.(png|jpe?g|gif|webp|svg|ico|css|js|woff2?)$/i.test(originalUrl.pathname);

    // 1. Für Bilder/CSS/JS zuerst direkt im schnellen Cloudflare-Cache nachsehen
    if (isStaticAsset && request.method === "GET") {
      const cache = caches.default;
      const cachedResponse = await cache.match(request);
      if (cachedResponse) {
        return cachedResponse;
      }
    }

    const controller = new AbortController();

    // 4 Sekunden reichen für reine HTML-Textdateien aus – im Offline-Fall erscheint die Fehlerseite dadurch 3x schneller.
    const timeoutId = setTimeout(() => controller.abort(), 4000);

    try {
      const tunnelUrl = new URL(request.url);
      tunnelUrl.hostname = TUNNEL_HOST;

      const headers = new Headers(request.headers);
      headers.set("X-Forwarded-Host", originalUrl.hostname);

      const response = await fetch(tunnelUrl.toString(), {
        method: request.method,
        headers: headers,
        body: request.method !== "GET" && request.method !== "HEAD" ? request.body : null,
        signal: controller.signal
      });

      clearTimeout(timeoutId);

      if (response.status >= 500) {
        return new Response(OFFLINE_HTML, {
          status: 503,
          headers: {
            "Content-Type": "text/html; charset=utf-8",
            "Cache-Control": "no-store"
          }
        });
      }

      // 2. Geladenes Bild für 7 Tage im Cloudflare-Edge-Cache speichern
      if (isStaticAsset && request.method === "GET" && response.ok) {
        const responseToCache = new Response(response.body, response);
        responseToCache.headers.set("Cache-Control", "public, max-age=604800");
        ctx.waitUntil(caches.default.put(request, responseToCache.clone()));
        return responseToCache;
      }

      return response;

    } catch (error) {
      clearTimeout(timeoutId);
      return new Response(OFFLINE_HTML, {
        status: 503,
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "no-store"
        }
      });
    }
  }
};




