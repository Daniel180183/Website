
// @ts-nocheck

const TUNNEL_HOST = "origin.syscrafting.de";

const OFFLINE_HTML = `
<!DOCTYPE html>
<html lang="de" class="website">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="30">

    <title>Der Server ist offline.</title>

    <style>

    html {
      background-color: #232629;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background-color: #232629;
      color: #1f2937;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      padding: 20px;
    }

    .card {
      background: #232629;
      max-width: 480px;
      width: 100%;
      padding: 40px 32px;
      border-radius: 12px;
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
      text-align: center;
    }

    .badge {
      display: inline-block;
      background: #232629;
      color: #b91c1c;
      font-size: 13px;
      font-weight: 600;
      padding: 4px 12px;
      border-radius: 999px;
      margin-bottom: 16px;
    }

    h1 {
      font-size: 24px;
      margin-bottom: 12px;
      color: #111827;
    }

    p {
      font-size: 16px;
      line-height: 1.5;
      color: #4b5563;
      margin-bottom: 24px;
    }

    button {
      background-color: #2563eb;
      color: #232629;
      border: none;
      padding: 12px 24px;
      font-size: 15px;
      font-weight: 500;
      border-radius: 8px;
      cursor: pointer;
      transition: background-color 0.2s;
    }

    button:hover {
      background-color: #1d4ed8;
    }

  </style>
</head>
<body>
  <div class="card">
    <span class="badge">Offline</span>
    <h1>Der Server ist offline.</h1>
    <p>Die Website ist vorübergehend nicht erreichbar.</p>
    <p class="hint">Diese Seite aktualisiert sich automatisch alle 30 Sekunden.</p>
    <button onclick="window.location.reload()">Seite jetzt neu laden</button>
  </div>
</body>
</html>
`;

export default {
  async fetch(request) {
    const controller = new AbortController();
    // 15 Sekunden Timeout, damit dein Server genug Zeit zum Antworten hat
    const timeoutId = setTimeout(() => controller.abort(), 15000);

    try {
      const originalUrl = new URL(request.url);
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

      // Fängt Error 1033 (Status 530) sowie Server-Ausfälle (500–599) ab
      if (response.status >= 500) {
        return new Response(OFFLINE_HTML, {
          status: 503,
          headers: {
            "Content-Type": "text/html; charset=utf-8",
            "Cache-Control": "no-store"
          }
        });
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
