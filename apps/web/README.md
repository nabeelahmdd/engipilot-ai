# CommercePilot web development

Use Node 22.12 or newer. From `apps/web`, run `npm ci`, then `npm run dev`.
Vite proxies `/api` to `http://127.0.0.1:8000`; start the API separately with
`make api` from the repository root after following the root `.env.example`.
No browser secrets belong in a frontend environment file.

Run `npm run lint`, `npm run typecheck`, `npm run test`, and `npm run build`.
The app uses React Router browser history. Production hosting must serve
`index.html` for unknown frontend paths while forwarding `/api/*` to FastAPI
on the same origin. HTTPS is required for secure production cookies.

## Routes

| Path | Purpose |
| --- | --- |
| `/` | Public home |
| `/sign-in`, `/sign-up` | Password, OTP, and configured Google entry points |
| `/verify-email`, `/forgot-password`, `/reset-password` | Account recovery |
| `/auth/google/callback` | Google code exchange when configured |
| `/dashboard` | Protected workspace |
| `/account/profile`, `/account/security` | Protected account settings |
| `/account` | Redirect to profile |
| Other paths | Not found |

Auth capabilities come from `/api/v1/auth/capabilities`, never from frontend
flags. The access token and CSRF proof are held in module memory. A reload
requires a fresh sign-in because the backend offers no CSRF bootstrap endpoint;
the HttpOnly refresh cookie alone cannot restore a browser session. Refresh
requests share one in-flight promise within a tab. Sessions across tabs are not
coordinated; signing in elsewhere may invalidate an older tab's next refresh.
Refresh and logout are never blindly retried after a network failure.

The UI needs live browser checks for desktop and mobile appearance, keyboard
behavior, and each account journey against the local API and Mailpit. Google
and mobile provider paths require configured credentials and delivery services.
