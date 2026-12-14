# Advance Solutions — Autopublish (LinkedIn + Instagram Reels)

Robot 100 % automático en GitHub Actions que los **martes, jueves y sábados a las 8:00 a. m. (hora Colombia)**:
1. Lee tu Google Sheet `Historial` para no repetir temas.
2. Genera contenido técnico no genérico para **Advance Solutions** con Gemini.
3. Renderiza un Reel `1080x1920` con voz neuronal natural (`edge-tts`) + tarjetas estilo terminal en Playwright + FFmpeg.
4. Publica automáticamente en **LinkedIn** y en **Instagram Reels** y actualiza tu Google Sheet.

## Secrets requeridos en GitHub (`Settings → Secrets and variables → Actions`)

- `GEMINI_API_KEY`: Tu clave de Google AI Studio.
- `GOOGLE_SHEETS_CREDENTIALS_JSON`: Todo el contenido del archivo `.json` de tu Service Account `sheets-bot`.
- `GOOGLE_SHEET_ID`: `13tzY4XTeNfCpr1KhpZdLApwi2sqjlgk1051kSLO53vQ`
- `IG_USER_ID`: `17841403049795672`
- `META_ACCESS_TOKEN`: El token generado en Meta for Developers.
- `LINKEDIN_ACCESS_TOKEN`: El token OAuth 2.0 de LinkedIn Developers.
- `LINKEDIN_AUTHOR_URN` *(opcional)*: Déjalo vacío si tu token incluye `openid` y `profile`, o pon `urn:li:person:TU_ID` si solo tiene `w_member_social`.
