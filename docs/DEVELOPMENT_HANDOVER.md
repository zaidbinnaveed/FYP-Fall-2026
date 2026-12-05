# Development handover

## 2 December 2026

The active branch is `feat/fyp1-overhaul`, based on `origin/main` at `bb4f8c8`. Claude's integrated overhaul is at `9c3430b`. The local branch was 43 commits ahead of remote main when checked. The evaluator app combines React/Vite, the FastAPI demo profile with SQLite, and CPU inference from the trained checkpoints. The research report is generated separately and synced into the frontend.

Claude's last screenshot run failed with HTTP 502 after the local API and inference stopped responding. Both services were restarted and returned HTTP 200. The submission project passed desktop and mobile capture, producing 30 raw files in `.scratch/continuation-demo/screens/` for the earlier build.

The user then supplied the `Landing Page/` and `Model Page/` references. The home page now uses the editorial layout and original OSCC tissue illustration. The graphite screening workspace at `/screening` uses the existing auth, upload, model selection and result flow. Shared primary buttons use the adapted Uiverse icon motion with reduced-motion handling.

Changed files include `frontend/src/landing/{LandingPage.tsx,copy.ts,landing.css}`, `frontend/src/screens/{ScreeningScreen.tsx,model-workspace.css}`, `frontend/src/vendor/uiverse/LICENSE`, `infrastructure/scripts/demo.ps1`, and the UI demo and third-party UI docs. The supplied references and Claude's pre-existing edits are preserved.

The launcher now hands settings to the server through its process environment, pins the frontend proxy to the API's loopback interface and surfaces failed build or report-sync commands. The local env file supplies Google sign-in configuration and Groq credentials. The local API returned Google configuration and a live assistant answer. Google account sign-in requires an interactive account test.

Verification on the redesigned build includes lint, typecheck, 142 frontend tests, the production build, and 24 Chromium checks including axe. The live Playwright demo also passed sign-up, email verification, login, trained-model screening, the assistant, and the maps link. At 1440px and 390px the home and screening pages rendered without horizontal overflow. The PowerShell launcher passed parser and process-environment checks. The local demo remains available at `http://127.0.0.1:5173/`.

The next submission step is to review the redesigned pages and regenerate submission screenshots from the approved build. Stage 2 presentation and report work requires the previously requested UI approval.

## Reference-based rebuild

The follow-up replaces the earlier landing hero treatment with a full-width original artwork and an image-led feature section based on the two Nudge captures. `frontend/public/oscc-editorial.webp` is the optimized artwork. `frontend/index.html` now references the microscope favicon at `frontend/public/favicon.svg`.

The model hero now uses the actual canvas renderer from the user's supplied Ink Orbit archive, extracted under `frontend/src/vendor/ink-orbit/` with the MIT notice. It supports drag, keyboard rotation, regeneration, reduced motion, and light and dark themes. The screening form retains the real model connection and uses a Uiverse Bloom equalizer while processing. Reference folders remain as supplied.

Final verification: lint, the production build, 142 unit/component tests, 24 Chromium checks and the live trained-model demo all passed. Browser checks confirmed that the illustration, favicon and interactive canvas load, the theme switch works, and both routes fit at 1440px and 390px.

## Dedicated Ink Orbit model route

The supplied model archive has been unpacked under `Model Page/ink-orbit-saas-template/`. The model route now bypasses the generic app layout. `frontend/src/screens/ModelPage.tsx` and `ink-orbit-page.css` adapt the source template's framed navigation, hatched background, split headline band and interactive sculpture, with real screening controls below. The landing page design was retained. Its Try the model link leads to the model route, and the model navigation and footer link back home.

The assistant provider and panel stay mounted across navigation. The floating launcher is available on both routes, and the model navigation also opens the same panel through its AI assistant button. The signed-in account and sign-out controls remain available in the screening workspace. Browser coverage now exercises the round trip and both assistant entry points.

Verification: lint and production build passed. All 142 frontend tests and 26 Playwright tests passed, including navigation, assistant launch on both routes, light and dark accessibility, and the real screening demo.

## Aster and evaluator presentation

The shared floating assistant is named Aster and introduces itself with a greeting, examples, and a quick screening shortcut. The assistant can handle plain-language navigation to approved application routes without a provider call, while questions and result explanations still use the guarded API. Provider-returned action links are matched against the same internal route list. Navigation and assistant state carry across the landing and model pages. The two pages share the backdrop token, and the favicon has an updated microscope mark.

The 12-slide evaluator deck is `docs/submission/OSCC Presentation.pptx`. It uses local working-tree screenshots, live sample screening and assistant captures, saved training curves, and results and architecture from the repository. GitHub main was verified at `bb4f8c8`, with the 43-commit local overhaul based at `9c3430b`. All slides were rendered to PDF and visually reviewed.

Verification passed: lint, typecheck, production build, 142 frontend tests, 25 Chromium tests, and the live Playwright demo. Chromium covered assistant navigation by shortcut and natural-language command, the two-way page links, and accessibility.

## Aster grounding and editorial pages

Aster now has a dedicated welcome view, a responsive floating panel, and professional, empathetic response instructions. Groq uses the existing GPT-OSS 120B model with medium reasoning. The site map, general OSCC education from NCI, and relevant repository excerpts ground replies. Excerpt selection keeps requests within a bounded size and preserves the model-selection and shortcut evidence for result explanations. Existing privacy, medical-safety and fallback controls remain in place.

The model page starts in light mode regardless of the OS preference and retains the dark toggle. The other application routes use the landing palette, shared background, and rounded surfaces. Find care has a dedicated editorial hero with its existing location consent and city search. The landing team, README and presentation credit are in this order: Zaid Bin Naveed, Mudassir Bhatti, Sheheryar Somro.

Verification: production build, typecheck, lint, 142 frontend tests, all 25 Chromium checks, live Playwright screening, 104 backend assistant and guardrail tests, and light-default/mobile layout checks passed. The amended deck cover was rendered and the complete team line verified. The obsolete test preview on port 4173 was stopped. Demo frontend, API and inference remain on 5173, 8000 and 8001.

End of day: the user requested shutdown. Demo and Playwright ports 5173, 8000, 8001 and 4173 were verified closed. Resume on feat/fyp1-overhaul with the current working tree and presentation. Start the local stack only when requested, following docs/UI_DEMO.md.

## 4 December 2026 — FYP-I submission

The editable [academic report](submission/FYP-I%20Report.docx) and [evaluator deck](submission/OSCC%20Presentation.pptx) are the two submission documents. The Markdown manuscript, previous deck, and comparison exports were archived outside the repository during the design revision.

The 4 December verification passed 142 frontend tests, 25 browser checks, 104 API tests and 19 inference checks. The demo uses the off-repo Kaggle checkpoints and report, including when rerunning application tests. The fresh [application captures](submission/current_demo) are distinct from the historical mock UI evidence. No research training was rerun.

The submission checkout retains the recovered overhaul ancestry. The original workspace remains on `feat/fyp1-overhaul`, with all six Claude worktrees intact. The outside-repository recovery archive contains the original deck, refs, staged and unstaged diffs, and original tracked/untracked worktree files. Keep the archive private because it includes local environment material. GitHub publication requires a valid CLI sign-in.

## 4 December 2026 — Report freeze and supplementary research

The 14-page [Word report](submission/FYP-I%20Report.docx) and its archived PDF were rendered, reviewed and archived as a dated, hash-checked submission-ready pair. The submission report discusses visual retrieval, multimodal RAG, CONCH, UNI, PathChat and TITAN. It contains no claimed head-to-head RAG result. The independent recheck recovered all seven archived results from saved predictions and validated the curated ADR-0005 manifest. The previous dry-run manifest is an earlier revision. [Measured results and verification](submission/Implementation%20Verification.docx)

The separate `feat/fyp1-image-rag-experiments` worktree contains the Phikon encoder and FAISS index builder, paired SmolVLM runner, Kaggle notebook and comparison script. It compares the same VLM on query-only and query-plus-retrieved-image inputs and uses the saved ViT scores as the specialist comparator. The local direct validation smoke test produced three bare inconclusive answers. Those revealed a schema limitation and are not test results. Kaggle execution requires an authenticated account session. GitHub publishing awaits explicit permission and authentication.

The supplied institutional examples were preserved byte-for-byte. The project's [SRS](submission/FYP-I%20SRS.docx) and [SDS](submission/FYP-I%20SDS.docx) use the examples for formatting and front matter and the original project requirements and diagrams for content. Both were rendered to PDF, overview-reviewed and checked against their table-of-contents page targets. Signatures remain blank.

Local Phikon encoding completed on all 1,179 retained fields. Independent NumPy search reproduced the 829 training memberships and all top-three results for 350 validation/test queries. One validation image completed both local VLM conditions; both abstained and provided no explanation. This local smoke check predates the verified Kaggle comparison below. The CPU visual-context smoke request took about 22 minutes on this machine, so the remaining generation workload belongs on Kaggle. The private handoff ZIP and experiment artifacts are under `.scratch/image-rag-runs`; the notebook and source are in the experiment worktree. The appendix shows the actual validation example with the saved ViT score and both VLM responses. Keep any later findings separate from the dated report freeze.


## Completed Kaggle comparison

The completed private Kaggle run compared archived ViT-B/16 against pinned Qwen2.5-VL-7B with and without three Phikon/FAISS references. On 176 matched test images, full-cohort accuracy was 96.6% for ViT, 65.9% for direct Qwen and 19.9% for visual RAG under the frozen scoring rule. The visual-RAG condition returned an invalid prompt echo in 138 attempts, so the result is sensitive to output formatting. See Section 8 of the editable report for the full comparison and the separately labelled post-hoc check. [FYP-I report](submission/FYP-I%20Report.docx)

The private notebook output, sealed evidence and local handover are under `.scratch/kaggle-private-rag`. The editable report contains the follow-up findings. The original dated report and its checksums are unchanged. Editable submission files are kept as DOCX and PPTX.
