# Run OSCC Health Intelligence

## Local live stack

Run `powershell -ExecutionPolicy Bypass -File infrastructure/scripts/demo.ps1` and open `http://127.0.0.1:5173`. The launcher runs the existing trained ViT checkpoint, the FastAPI backend with a local SQLite database, and the Vite production build. It uses industry-standard authentication, real inference and the configured Groq service. The local profile can place verification and reset links in a private developer outbox. A screen score and map are research outputs.

The public preview builds with `npm run build:mockup` and enables live Aster through the isolated function described below. The full-stack build runs `npm run build` and uses the API on the same origin.

## Public preview with live Aster

The [public preview](https://oscc-health-intelligence.vercel.app) runs an Aster-only Vercel function. It reuses the existing Groq adapter, research excerpts, safety checks and conversation history. Accounts, screening uploads, and SMTP remain deferred. The Groq key is stored as a sensitive Production variable in Vercel.

To build a replacement candidate from an authenticated linked checkout, set `VITE_LIVE_ASTER=true` for `npm run build:mockup` in `frontend`. From the repository root, run `python infrastructure/vercel-aster/stage.py <new-staging-directory> <linked-project.json>`. Deploy the staged directory with `vercel deploy --prod --skip-domain --yes` and verify the assistant endpoint before promotion. A direct build with the frontend-only Vercel config omits the isolated Aster service.

## Production routing

1. Run the standard API profile with PostgreSQL, object storage, migrated schema, a stable `JWT_SECRET`, `APP_ENV=production`, and `COOKIE_SECURE=true`. Keep the API, database, inference service, and model directories private. Give API and inference the shared upload and explanation paths already supported by the repository. Mount README and the research docs read-only and point `ASSISTANT_DOCS_ROOT` at their parent.
2. Use the bundled verified aggregate report (or sync a newer reviewed version) and build `frontend/dist` using `npm ci` and `npm run build`. Keep `VITE_API_BASE_URL` at the default `/api/v1` so the session cookies work on the website origin.
3. Use [the Caddy configuration](../infrastructure/Caddyfile) with `OSCC_SITE_HOST` set to the public hostname, `OSCC_SITE_ROOT` set to the built dist directory, and `OSCC_API_UPSTREAM` set to the internal API host and port. Use a trusted reverse proxy configuration in Uvicorn so per-client rate limits use the original IP. Treat the contact and assistant limiters as process-local when planning replicas.
4. Set `PUBLIC_APP_URL` and `CORS_ALLOWED_ORIGINS` to the exact public HTTPS origin. Check that `/api/v1/auth/config` returns JSON and `/api/v1/services` reports the configured services. A Vercel deployment needs an external rewrite from `/api/:path*` to the real backend's `/api/:path*` before its SPA fallback, or should route through a same-origin gateway like the provided Caddy setup.

## Google sign-in

Create or select a Web application OAuth client in Google Auth Platform. Configure branding and add test users if its audience is in testing. Set `GOOGLE_CLIENT_ID` only on the API. Google Identity Services returns a signed ID token through the pop-up. If the pop-up is blocked, select **Use full-page Google sign-in**, then **Continue with Google**. The redirect POST requires the exact callback URL and Google's double-submit CSRF value. The backend verifies signed ID tokens and sets HttpOnly session cookies in both cases. An OAuth client secret is unnecessary for this flow.

| Website origin | Authorized redirect URI |
| --- | --- |
| `http://localhost:5173` | `http://localhost:5173/api/v1/auth/google/callback` |
| `http://127.0.0.1:5173` | `http://127.0.0.1:5173/api/v1/auth/google/callback` |
| `http://127.0.0.1:4173` (verification preview) | `http://127.0.0.1:4173/api/v1/auth/google/callback` |
| `https://<public-host>` | `https://<public-host>/api/v1/auth/google/callback` |

Add the exact browser origin to Authorized JavaScript origins too. Use a consistent origin for `PUBLIC_APP_URL` and your browser so cookies remain on the same host after the callback. See [Google's redirect and CSRF settings](https://developers.google.com/identity/gsi/web/reference/html-reference).

## Email

Use an authorized SMTP account that supports STARTTLS. Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` and `SMTP_FROM` in the API environment. The SMTP account must allow the configured From address. For an eligible Gmail account, use `smtp.gmail.com`, port `587`, its email address for username and sender, and an app password created after enabling 2-Step Verification. Store the app password in the host's secret store or the ignored local env file. See [Google's app password requirements](https://support.google.com/accounts/answer/185833).

Contact submissions go to `zaidbinnaveed04@gmail.com` with the sender in Reply-To. Verify with a non-sensitive test inquiry and confirm it arrives in the inbox. The UI reports acceptance by the mail service and offers an email link when SMTP is unavailable.

## Aster

Use the existing authorized free-tier Groq key in `GROQ_API_KEY`. The existing model is configurable via `GROQ_MODEL`. Aster ranks matching sections of the curated research and medical reference text and attaches excerpts to the prompt. Recent conversation is held in the browser and sent with each message after server-side PII filtering. Screening scores are shared only by explicit opt-in and uploaded files are excluded. The full reply is checked before chunks are streamed.
