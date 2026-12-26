# MAKROskop

Public-facing explorer + license-free solver for MAKRO (DREAM's macroeconomic model
of Denmark, used by the Finance Ministry). Upstream model: `~/vserver/MAKRO`
(pristine clone — never modify; we read `Model/deep_dynamic_calibration.zip` and
`Model/Gdx/baseline.gdx` from it). Current model: "MAKRO 2026-December", the zip and
baseline of 2026-12-18 (model commit 799d504, fingerprint da9b8e59d651-3a39f7fdee98: equations, then
`baseline.gdx`; makroskop-qs3). The name is ours (`extract.RELEASE_LABELS`; owner's decision): DREAM's README still
says 2026-September. Its equations are identical to October's, only parameters and data differ. Every scenario starts from DREAM's own grundforløb: `freesolver.py reference --gdx
baseline.gdx` loads all 5.85 mio. variables of `Model/Gdx/baseline.gdx` into `system.npz` (it solves
the dump's equations from 2026 on, max residual 9e-11), `_reference.gdx` is that point exported, and
every scenario GDX is stamped with the reference it started from; `extract.py` and
`dream_comparison.py` refuse a mix. The model commit in the data is where the files we read
(`extract.MODEL_INPUTS`: the zip and `baseline.gdx`) last changed upstream, not the clone's HEAD
(`extract.input_commit`, makroskop-big). Parked: the model of 2026-10-29 (a947c84, release 2026.11.25) in
`etl/cache/parked/model_oct2026/` with `shock_gdx_oct2026/`, `shock_gdx_replay_oct2026/` and
`proposal_gdx_oct2026/` beside it (on the box: the same names under `etl/`); the September model as published until 2026.11.24
(zip of 2026-09-07, fingerprint bd46c0084e9b, solved from the zip's own calibration point) in
`etl/cache/parked/model_sep2026/` with its scenario GDX files in `etl/cache/parked/shock_gdx_sep2026/`
(on the box: `etl/shock_gdx_sep2026`, `proposal_gdx_sep2026`); the June 2026 model in
`etl/cache/parked/model_jun2026/`, its 82 scenario GDX files in `etl/cache/parked/shock_gdx_jun2026/`,
the June-sized proposal solve in `etl/cache/parked/proposal_gdx_junesizing/`. A model-version bump = park the
current model, pull the clone, re-run `freesolver.py parse`/`check` (the variable count is read from
`dict.txt`), `freesolver.py reference --gdx <clone>/Model/Gdx/baseline.gdx` and `check` again (both are
in `cloud/setup.sh`), `cloud/run_baseline_all.sh` on the box (exports `_reference.gdx`, then the
`cloud/run_sep_all.sh` list, generated from `catalog.expected_stamp`, so stamps match by
construction), `extract.py`, `multipliers.py`, `cloud/run_dream_replay.sh` on the box (DREAM's shock files replayed: the
exact check; results in the gitignored `etl/shock_gdx_replay/`, without which `dream_comparison.py`
writes `replay: null`), `dream_comparison.py` (DREAM's shock files are in the clone), `bun run
proposals:specs` + `cloud/run_proposals.sh` + `proposals_check.py`, `data:release`.

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:6cd5cc61 -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/SYNC_CONCEPTS.md for details and anti-patterns.

## Agent Context Profiles

The managed Beads block is task-tracking guidance, not permission to override repository, user, or orchestrator instructions.

- **Conservative (default)**: Use `bd` for task tracking. Do not run git commits, git pushes, or Dolt remote sync unless explicitly asked. At handoff, report changed files, validation, and suggested next commands.
- **Minimal**: Keep tool instruction files as pointers to `bd prime`; use the same conservative git policy unless active instructions say otherwise.
- **Team-maintainer**: Only when the repository explicitly opts in, agents may close beads, run quality gates, commit, and push as part of session close. A current "do not commit" or "do not push" instruction still wins.

## Session Completion

This protocol applies when ending a Beads implementation workflow. It is subordinate to explicit user, repository, and orchestrator instructions.

1. **File issues for remaining work** - Create beads for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **Handle git/sync by active profile**:
   ```bash
   # Conservative/minimal/default: report status and proposed commands; wait for approval.
   git status

   # Team-maintainer opt-in only, unless current instructions forbid it:
   git pull --rebase
   git push
   git status
   ```
5. **Hand off** - Summarize changes, validation, issue status, and any blocked sync/commit/push step

**Critical rules:**
- Explicit user or orchestrator instructions override this Beads block.
- Do not commit or push without clear authority from the active profile or the current user request.
- If a required sync or push is blocked, stop and report the exact command and error.
<!-- END BEADS INTEGRATION -->


## Layout

- `app/` — SvelteKit static site (Svelte 5 runes, bun). Pages: Grundforløb (baseline),
  Scenarier (shock explorer), Pakker (`/pakke/`: policy packages as a linear superposition of
  solved shocks, `?Bundskat=-1&Offentligt_forbrug=0.5&variant=_perm`; pure logic in
  `lib/package.ts`). Proposal presets (makroskop-48o): verbatim Finance Ministry figures in
  `lib/proposals.ts`, sized by `lib/proposal.ts` from meta.json `sizing` (`etl/static_saldo.py`);
  each checked by a joint `freesolver solve-export --package` run (`cloud/run_proposals.sh`,
  `etl/proposals_check.py` → `static/data/proposals.json`, >10 % gap = not published); routes
  `/pakke/forslag/<id>/`, `/pakke/metode/` (the `/pakke/` workbench and `/pakke/forslag/<id>/`
  live in the route group `app/src/routes/pakke/(workbench)/`; the method note is
  `app/src/routes/pakke/metode/`). Design: docs/superpowers/specs/2026-09-28-proposal-presets-design.md.
  Validering (two-solver comparison, DREAM's 2021 multipliers via `etl/multipliers.py`,
  DREAM's 11 published standard-shock GDX files via `etl/dream_comparison.py` (makroskop-ba1.3):
  reads `Analysis/Standard_shocks/Gdx/*_ufin.gdx` from the pristine clone against
  `Model/Gdx/baseline.gdx`, ours against `_reference.gdx`, scales ours from the instrument change
  read in both files, verifies sha256 and the zero pre-shock year, writes the full 2030–2129
  series to `static/data/dream_comparison.json`; the May 2025 figure readings are gone).
  Share cards: one prerendered page per scenario view at `/scenarier/<view>/<skala>/`
  (`src/routes/scenarier/[scenario]/[[skala]]/`, copy in `lib/card.ts`, image in
  `lib/card-svg.ts` rendered by `scripts/og-images.ts` during `bun run build`; fonts vendored
  in `app/fonts/`). `bun run verify:build` checks the output. Design: docs/superpowers/specs/2026-09-10-share-cards-design.md.
  Embeds (makroskop-64y): one prerendered, bare, light page per scenario and series at
  `/indlejr/<scenario>/<serie>/` (`?skala=`, `?sammenlign` read on the client), a static oEmbed
  JSON per page at `/oembed/<scenario>/<serie>.json`, the optional host script
  `static/indlejr/resize.js`; wording, URLs and codes in `lib/embed.ts`, the "Indlejr" dialog in
  `EmbedDialog.svelte`. Design: docs/superpowers/specs/2026-09-27-embeds-design.md.
  Open data (makroskop-gko): `/aabne-data/` documents and links every file; `scripts/data-files.ts`
  writes `build/data/csv/` (comma), `csv-da/` (semicolon, BOM), `alle-scenarier.csv`,
  `grundforloeb.csv`, `ordbog*.csv` and the deterministic `makroskop-data-<v>.zip` during
  `bun run build`; logic in `lib/opendata.ts` + `lib/server/opendata-files.ts`. The committed manifest
  `static/data/udgivelse.json` pins the data checksums: after an `extract.py` run that changes
  numbers the guard test fails until `bun run data:release --changelog "…"`; `bun run data:publish`
  (only with the owner's go-ahead) creates the GitHub Release `data-<v>`. Data licence CC BY 4.0,
  `CITATION.cff` at the repo root. Design: docs/superpowers/specs/2026-09-27-open-data-design.md.
  Build: `bun run build`, never while vitest or svelte-check runs: they share `.svelte-kit/generated`, and the
  build then ships pages that fail at startup (`verify:build` does not notice; makroskop-qs3.5).
- `etl/` — Python (uv). `extract.py` writes `app/static/data/*.json` from GDX files. It
  refuses to run when a scenario's solver stamp (`makroskop_meta`: shock, factor, delta,
  closure, profile, from_year) disagrees with its `catalog.SHOCK_RUNS` entry, so re-solving at
  a new size means updating the catalog (and its Danish wording) first; the stamp ships as
  `solved` in each scenario JSON (makroskop-gnp.1). Tests: `uv run --with pytest pytest tests`.
  `freesolver.py` is the license-free solver: parse / check / reference (take a solution file as the
  starting point) / jacobian / newton / oracle / solve-export (`--replay FILE` re-runs another solver's
  run from its exogenous values) / export-baseline. Cache in `etl/cache/` (regenerable).
- Deploy: `Dockerfile` (bun build → nginx), built by a Dockerfile-based PaaS from this repo;
  push to `main` redeploys the public instance. Host details: `bd memories deploy`.
- `cloud/` — rented-box workflow: `pack.sh` (local bundle) → `setup.sh` → `run.sh` /
  `run_batch2.sh` (checkpointed, resumable scenario batches). See `cloud/README.md`.

## Critical knowledge (learned the hard way)

- REFERENCE POINT (makroskop-f67, 2026-11-24/25). The zip holds the model at DREAM's
  deep-dynamic-calibration savepoint (`Model/gekko_equations.py`), while `baseline.gdx` is that plus
  the calibration to 2023–2025 data (`Model/run_calibration.py`): two points of the same model,
  apart on levels (2030, the 29 Oct dump: employment 0.05 %, real GDP 1.8 %, nominal GDP 7 %, house prices
  12.5 %). Until release 2026.11.24 scenarios were solved from the zip's point and
  compared with DREAM's runs from `baseline.gdx`; that was the "two reference points" gap. Now
  `freesolver.py reference` makes `baseline.gdx` the starting point, and scenarios are compared against
  `etl/shock_gdx/_reference.gdx`, its export (extract.py does this when the file exists and refuses
  scenarios stamped with another reference). The baseline does not solve the equations before 2026
  (calibration years), so no window may start earlier (`reference_valid_from`; solve-export refuses).
  A new zip + baseline pair is checked the same way: `reference` aborts unless the baseline solves
  the dump from 2030. `etl/residuals_at.py TARGET.gdx [--overlay baseline.gdx]` evaluates any solution
  file in the cached dump's equations and names the ones it violates.
- DREAM'S FIRST-PERIOD RULE (makroskop-f67). Equations the model source restricts to `tx1[t]` are not
  defined in the first period of a run: firms' discount rate and factor (`rVirkDisk`, `fVirkDisk`), the
  financial-friction terms (`rFinAccelPrem`, `dFinFriktion`), `rVirkDiskPrem[spTot]`, `rAktieDrift`,
  `sfVirkDisk`, `sdOpslagOmk2dnLlag` — 11 equation symbols, 39 instances. DREAM's shock runs start in
  the shock year, so these variables stay at baseline in 2030; the dump (first period 2022) has their
  2030 equations, and solving them let the discount rate jump in the shock year (Rente: BNP 2030 −0.83
  instead of DREAM's −0.77). `Window` now leaves them out and holds the variables
  (`first_period_instances`); the list is read from the conditions in `raw.gms`, because the dump cannot
  tell `tx1[t]` from `tforecast[t]` (E_fhL, E_fqProd_spTot, E_jfnOrlov_spTot, E_rVirkAkt_Guld are
  missing in 2022 for the calendar reason and ARE solved in the shock year). Found by evaluating
  DREAM's own Rente_ufin.gdx in our equations: 12 instances of 2030 failed, nothing else.
- Full-horizon (2.2M eq) direct factorization needs ~64GB → rented x86 Ubuntu box
  (see `cloud/README.md`). A 16GB laptop manages ≤ ~12-year windows.
- Linear solvers: verified backend chain in `make_direct_solver` — MKL Pardiso with
  `PARDISO_IPARM` first, UMFPACK/kvxopt as the fallback, then SuperLU. Pardiso's static pivoting
  perturbs ~190 tiny pivots on the full-horizon Jacobian; at MKL's default perturbation 1e-13
  the factorization is garbage (that was every rejection in batches 2-4), at `iparm(10)=6`
  (1e-6) plus `iparm(8)=10` internal refinement it passes the probe at 1e-16 (makroskop-q2r,
  `etl/pardiso_probe.py`, 2026-09-09). pypardiso ignores `set_iparm` unless `iparm(1)=1` and the
  whole set is given. Every factorization is still probe-verified; one whose refinement converges
  to 1e-11 within six steps is accepted too. Full horizon: 44 s and ~9 GB per factorization
  against UMFPACK's ~450 s and 28 GB; Bundskat_ufin solves in 4 min 41 s instead of ~40, with the
  same solution to 2e-12 (`etl/compare_gdx.py`). Rows are equilibrated; refinement runs to 1e-11.
- Newton needs non-monotone acceptance (NPV variables legitimately spike the residual
  on full steps) + adaptive shock-size continuation with per-stage disk checkpoints.
  The spike allowance (1000× start residual) is a coin flip on the full horizon —
  legitimate tBund steps spiked 500–800× — so `solve_window` also has *look-ahead*
  acceptance: a chord follow-up step with the LU in hand; if it lands below the start
  residual the full step is kept. Never backtrack to tiny alpha on this system: it never
  recovers and each attempt burns a factorization (batch2.log, 2026-08-25/26).
  Continuation stages start from a *secant predictor* (extrapolation of the last two
  converged stages; the checkpoint carries `prev_x`/`prev_share`), falling back to the
  zero-order start when its residual is lower — 2–80× smaller start residuals on the
  12-year test, identical solution to 1e-11.
- RATIO POLES (makroskop-qs3.3, December 2026 model): a young cohort's owned housing `qBolig[a,t]` can change
  sign along a shock (Rente: age 19 in 2082), and the age-specific ratios that divide by it then blow up and
  stall Newton. `Window` leaves these equations out (`RATIO_POLES`, 16,600 of them) and computes the ratios
  after the solve; nothing else reads them. Instances with too small a slope export as UNDF, counted in the
  stamp as `ratio_poles`.
- PARDISO'S UNLUCKY MATRICES (makroskop-qs3.4, 2026-12-26): for a few exact matrices (0.8 % of factorizations
  on the autumn models, 3.8 % on December's) Pardiso returns garbage every time, whatever the pivoting,
  ordering or scaling settings and with both MKL 2026.2.1 and 2026.3.0; the same matrix with its values moved
  by 1e-12 passes (8 of 8 seeds). So a rejected attempt is repeated twice on a nudged copy
  (`PARDISO_NUDGE`; probe and refinement use the true matrix) before UMFPACK, which on these matrices took up
  to 63 GB and pushed the shared box into swap. MKL is pinned in `cloud/setup.sh`.
- THE POLE (dumps up to 2026-09-07 only; from the 2026-10-29 dump DREAM's j-terms are additive
  `jvUdl*`, there is no pole and the code below is a no-op): in the calibration configuration the implied-rate j-terms `jrUdlAktRenter`,
  `jrUdlPasRenter`, `jrUdlAktOmv`, `jrUdlPasOmv` are endogenous (`jr = income·fv/stock − r`),
  and `vUdlAkt(Obl)` crosses zero in 2064/65 → jr has a pole that every shock moves. That
  single equation instance caused all the "line search failed"/tiny-alpha grinds (found with
  the worst-residual diagnostic, 2026-08-26). `Window` drops those equations and freezes the
  j-terms (`POLE_JTERMS`) — exact for all other variables since the j-terms appear nowhere
  else; after the solve, `recompute_pole_jterms` solves the dropped equations for the
  j-terms (affine in jr, two evaluations per instance) so the exported GDX carries the implied
  rates; an instance whose lagged stock is below `POLE_SLOPE_FLOOR` (1 mia. kr.) exports as
  UNDF and the counts are stamped in `makroskop_meta` as `pole_jterms` (makroskop-utt).
  Diagnose future stalls the same way: read the `worst residual (...)` lines before touching
  the solver.
- KEEP `pardiso` FIRST in the backend chain: besides being the fast path, importing pypardiso
  loads MKL, and UMFPACK's BLAS then runs on MKL (parallel, `openmp_worker` threads) whenever the
  fallback is needed. kvxopt's bundled OpenBLAS is a serial build, so `FREESOLVER_BACKEND=umfpack,...`
  makes full-horizon UMFPACK factorizations 4–5× slower (1400–2700 s vs 330–680 s on the same
  box). Don't set OPENBLAS/OMP_NUM_THREADS either.
- Long box runs: launch batch scripts with `setsid nohup`; a dead parent shell silently
  ends the batch after the current scenario. `cloud/relaunch_after_stage.sh` restarts a
  batch at the next checkpoint (e.g. after pushing a new freesolver.py) without losing work.
- GAMS oracle runs (freesolver oracle) need the user's personal GAMS license
  (network-validated → run Bash with sandbox disabled) and gamspy_base's `gams` binary.
- GAMS gotcha: `*` is a comment only in column 1; indented `*` is multiplication.
- Memory safety on 16GB laptops: run factorizations in killable subprocesses or with
  swap-growth watchdogs; the first uncapped run swap-froze and crashed the machine.
- LU lifetime (makroskop-xn2): a full-horizon UMFPACK factorization peaks at 40–53 GB *on its own*
  (final LU ~28 GB, base 3–7 GB) on the 62 GB box, so a stale LU must never survive into the next
  factorization. `solve_window` owns the LU through `lu_holder` (taken out on entry, handed back on
  return) and clears `solve_fn`/`matrix`/`jac_window` before `make_direct_solver`; before that fix a
  rebuild held 2–3 LUs (61 GB, two OOM kills). Verified 2026-09-05 on Rente_perm: 15 factorizations,
  RSS back to 3–10 GB between each, peak 53.4 GB. Diagnose memory with 30 s RSS samples of the
  solver pid (`memtest/sample.sh` on the box), not with the end-of-run peak alone.
  Pardiso adds a second rule (makroskop-csi, 2026-09-10): MKL keeps every accepted LU until
  `free_memory` is called and pypardiso has no destructor, so `release_lu` runs at every point
  where `solve_window`/`solve_shock` drop a factorization; before that the process grew ~8 GB per
  fresh factorization and a 2027 Rente run was OOM-killed at its 12th. Invariants are in
  `tests/test_lu_lifetime.py`.
- Multi-cell *effective* rates (e.g. `tMoms_y[d,s]` = revenue/base, ~0 for exports and deductible
  inputs) must be shocked proportionally (`--shock-factor`), never with a flat `--shock-delta`: a flat
  ±0.005 on tMoms turned 90 of 163 cells negative and overstated the VAT cut's BNP effect ~6×. The
  VAT runs were re-solved ×0.98/×1.02 (`cloud/run_moms_prop.sh`, makroskop-gnp.2, 2026-09-25).
- Shock design: instruments must be exogenous (`is_fixed`). Mapped: tBund, tAMbidrag,
  tSelskab, tEjd, uG (offentligt forbrug), uvOvfSats (overførsler), uXMarked, nPop
  (single ages), rRenteECB, pOlieBrent (NB: propagates to almost nothing in this
  configuration — needs the foreign-price bundle from standard_shocks.gms).
- Labour supply (makroskop-6wz): `uDeltag`/`uh` are DISUTILITY parameters — `shLHh = 1/uh`
  exactly, and `uDeltag` sits on the cost side of the participation FOC — so ×1.01 LOWERS
  labour supply. DREAM's Arbejdsudbud shocks are exo/endo swaps; reproduce them with
  `--shock-name snLHh --endogenize uDeltag --shock-factor 1.01` (fixes the target
  instance-for-instance and frees the parameter; verified +1.0000 % on all ages, 11-year
  window) and `--shock-name uh --shock-factor 0.990099` (= 1/1.01).
- Financed closure (makroskop-b8o): in the calibration zip `tLukning` is FREE (=0) and the revenue
  `vtLukning(tot,t)` is data-fixed — not the other way round. `--closure tax-reaction` frees
  vtLukning and appends DREAM's two linear equations (tLukning[t] = tLukning[2129]; vOff13Net/vBNP
  at 2129 = reference) as `ExtraEquations` rows on the Window (`window.residuals/jacobian_csc`);
  the last model year is 2129, not 2130. `System.jacobian_csc` shape follows `len(free_ids)`.
- Window convention (makroskop-7cd): `--from-year` is DREAM's shock_year — the first *solved* year;
  the year before stays at the reference like DREAM's fixed t0 (`set_time_periods(shock_year-1, ...)`
  only has equations for tx0). Batches 2-4 (all 75 published scenarios) used `--from-year 2029` for
  2030 shocks, so 2029 was solved as a free year and every shock was anticipated one year ahead:
  house prices, investment, hiring and wages move in 2029. Measured on an end-of-horizon replica
  (uXMarked +1 %): the anticipated run's year-1 wage response is 2.5× DREAM's and the employment
  peak is 22 % lower than the unanticipated run's. All 76 scenarios were re-solved with
  `--from-year 2030` on 2026-09-05..07 (`cloud/run_all_2030.sh`; `etl/verify_2030.py` checks the
  stamps and the zero-2029 invariant); the 2029 runs are parked in `etl/cache/parked/shock_gdx_2029`
  and on the box in `etl/shock_gdx_2029`. Comparisons with
  DREAM must also scale to their shock sizes (1 % of GDP; on the December files: export market
  ×1.486, offentligt varekøb ×11.99, offentlig beskæftigelse ×6.88, offentlige investeringer ×25.9,
  overførsler ×2.97 of ours) — `dream_comparison.py` reads the factor from the instrument in DREAM's
  GDX rather than from a hand table.
- The zip is the plain shock model: the CONVERT dump is `M_base` with `G_endo` (no `*_deep`
  calibration equations, `E_tLukning` present, `uDeltag`/`uh`/`rLoenNash`/`qProdHh_t` exogenous,
  `snLHh`/`shLHh` endogenous), evaluated at the deep-calibration point. Same endogeneity as
  DREAM's standard_shocks.gms — "calibration-configuration exogeneity" is not a source of gaps.
- MAKRO June, September and December 2026 have one working topskat step: tMellem/tTopTop are set but rMellemSkatInd/
  rTopTopSkatInd are 0 (GovRevenues.gms:826) — shocking them does nothing.

## Conventions

- Danish-first UI; MAKRO brand teal #14AFA6 is UI-only, never a chart series color.
- Scenario GDX naming: `<CatalogShockName><variant>.gdx` (e.g. `Bundskat_ufin.gdx`)
  matching `etl/catalog.py` SHOCKS + VARIATIONS; `_ufin` = no fiscal reaction.
- Commit style: descriptive body, Claude-Session trailer.
