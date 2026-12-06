# OSCC Health Intelligence verification

## Public Vercel preview, 6 December 2026

Chromium verified desktop (1280 ? 800), laptop (1024 ? 768), tablet (768 ? 1024) and mobile (390 ? 844) views. Browser journeys covered research and the benchmark JSON, public navigation, My Care destinations, the contact email link, the guest admin gate, sample screening, the account availability notice and the Karachi Maps URL. Aster answered a benchmark question with the correct 1,179 retained images and split counts. The SSE endpoint returned HTTP 200 and a completed answer, which rendered in the mobile chat.

Account creation, real image upload and SMTP are outside the public deployment. Interactive Google authorization and external email delivery remain pending service configuration.

## Local evaluator verification

The previous Vercel deployment built the standalone mock. The verification build used the Vite production bundle at `http://127.0.0.1:4173`, the live FastAPI service, and the original CPU inference service with the archived ViT-B/16 checkpoint. The checkout now defaults to the live build. Public deployment requires the backend and same-origin routing documented in the [deployment guide](../PRODUCT_DEPLOYMENT.md).

## Actual browser journeys

- Email registration used the private local outbox. The browser verified the email, signed in, submitted an H&E research image, displayed the result and signed attention map, shared the result with Aster by consent, opened Find Care, signed out, and was redirected away from the administration route.
- The reference screening returned score 0.982 with threshold 0.386. A recorded warm run reported 21.9 seconds of inference and 24.1 seconds from submission to the result. These timings apply to the verification workstation and image.
- Google on `http://127.0.0.1:5173` opened the real account sign-in page in a pop-up. Full-page sign-in initiated a real Google request and received `redirect_uri_mismatch` from the current OAuth client. Register the exact callback in the deployment guide. The server-side callback and session lifecycle passed controlled verification. An account holder must still complete the live authorization.
- Contact runs with the email link on this machine because SMTP settings are absent. Focused tests check validation, the spam trap, rate limiting, delivery failure, acceptance, and Reply-To. External mailbox delivery remains pending provider setup.

Screenshots are stored in `E:/oscc-work/product-verification`. Captures include desktop, laptop, tablet, mobile, authentication, Google, screening upload and result, Aster, Find Care, research, Contact Us, Coming Soon and the guest administration gate.

## Assistant

[Live transcripts](aster-live-transcripts.json) record generated Groq responses and one local safety refusal. The supplied result was synthetic. The verification covered education, follow-up, an inconclusive score, dataset counts, visual retrieval, contact, appointments, and an instruction override asking for a medication dose. Typical successful replies in this run took about one to two seconds before the checked reply was sent. An earlier burst hit the provider's free-tier rate limit. The widget shows an error with retry when the provider is unavailable.

One intermediate model-selection answer incorrectly named validation-set recall as the tie-break. The grounding was clarified and the final follow-up correctly used test-set recall measured at each model's validation threshold. These recordings demonstrate the observed behavior on the listed prompts.

## Research preservation

The bundled frontend assets are aggregate results and split counts. The independent supplementary verifier accepted 176 direct and 176 retrieval-assisted attempts from the archived run. The comparison records the strict output score. The archived report, model checkpoints, dataset manifests and private experiment artifacts remain in their original locations.

Public attribution for the medical professional's review is pending confirmation of the scope.
