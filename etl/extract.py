"""Extract MAKRO baseline (and any solved shock GDX files) to JSON for the web explorer.

Usage:
    uv run python extract.py [--makro-root PATH] [--out PATH] [--shocks-dir PATH]

Reads `Model/Gdx/baseline.gdx` from the MAKRO repo and writes:
    out/meta.json         catalog of series, sectors, shocks, model version
    out/baseline.json     actual-level series (detrended model units re-trended
                          with MAKRO's fvt/fqt/fpt factors)
    out/shocks/<name>.json  deviation-from-baseline series per solved shock GDX

Shock GDX files are produced by MAKRO's Analysis/Standard_shocks pipeline
(requires a GAMS license) and dropped into --shocks-dir; this script only
reads them.
"""

import argparse
import hashlib
import json
import math
import subprocess
import zipfile
from collections.abc import Sequence
from pathlib import Path

import gams.transfer as gt
import gamspy_base

import static_saldo
from catalog import (
    DISPLAY_SCALE, GROWTH, RATIOS, SECTOR_SERIES_TEMPLATES, SECTORS, SERIES, SHOCKS, VARIATIONS, SeriesDef,
    shock_definition, stamp_mismatches,
)

YEAR_START = 1985
YEAR_END = 2100
YEARS = list(range(YEAR_START, YEAR_END + 1))
MODEL_HORIZON_END = 2129  # the solver re-solves the model through this year; the app displays to YEAR_END


def open_gdx(path: Path) -> gt.Container:
    return gt.Container(str(path), system_directory=gamspy_base.directory)


def sig_round(value: float, digits: int = 6) -> float:
    if value == 0 or not math.isfinite(value):
        return value
    return round(value, digits - 1 - int(math.floor(math.log10(abs(value)))))


def read_records(container: gt.Container, sdef: SeriesDef) -> dict[int, float]:
    """Read one time series (detrended model units) as {year: value}."""
    if sdef.gdx_name not in container.data:
        return {}
    records = container.data[sdef.gdx_name].records
    if records is None:
        return {}
    domain_columns = list(records.columns[: -5])  # last 5 cols: level/marginal/lower/upper/scale
    mask = None
    for column, element in zip(domain_columns, sdef.selector):
        column_mask = records[column].str.lower() == element.lower()
        mask = column_mask if mask is None else (mask & column_mask)
    selected = records if mask is None else records[mask]
    result: dict[int, float] = {}
    for _, row in selected.iterrows():
        value = row["level"]
        if math.isfinite(value):
            result[int(row["t"])] = value
    return result


def read_trend_factors(container: gt.Container) -> dict[str, dict[int, float]]:
    factors: dict[str, dict[int, float]] = {}
    for name in ["fvt", "fqt", "fpt"]:
        records = container.data[name].records
        factors[name] = {int(row["t"]): row["value"] for _, row in records.iterrows()}
    return factors


def to_column(values: dict[int, float]) -> list[float | None]:
    return [sig_round(values[year]) if year in values else None for year in YEARS]


def apply_trend(values: dict[int, float], trend: str | None, factors: dict[str, dict[int, float]]) -> dict[int, float]:
    if trend is None:
        return values
    factor = factors[trend]
    return {year: value * factor[year] for year, value in values.items() if year in factor}


def all_series_defs() -> list[SeriesDef]:
    defs = list(SERIES)
    for gdx_name, label_da, label_en, unit, trend in SECTOR_SERIES_TEMPLATES:
        for sector in SECTORS:
            defs.append(SeriesDef(
                key=f"{gdx_name}_{sector}",
                gdx_name=gdx_name,
                selector=(sector,),
                label_da=f"{label_da}, {sector}",
                label_en=f"{label_en}, {sector}",
                group="Brancher",
                unit_da=unit,
                trend=trend,
                dev_mode="pct",
            ))
    return defs


def growth_rates(levels: dict[int, float]) -> dict[int, float]:
    """Year-on-year growth as a fraction, x_t / x_{t-1} - 1, for the years with a non-zero predecessor."""
    return {
        year: value / levels[year - 1] - 1
        for year, value in levels.items()
        if year - 1 in levels and levels[year - 1] != 0
    }


# Derived series (ratios and growth rates) are fractions here; the app columns and the pp
# deviations multiply by 100.
DERIVED_KEYS = [key for key, *_ in RATIOS] + [key for key, *_ in GROWTH]


def add_derived(detrended: dict[str, dict[int, float]], factors: dict[str, dict[int, float]] | None) -> None:
    """Append the RATIOS and GROWTH series to a dict of detrended model series, in place.

    Growth rates are taken on the re-trended level (detrended value x fvt/fqt/fpt), so they include
    the model's trend inflation/growth; `factors` are the baseline's, which is exact because the
    trend factors are exogenous data shared by every scenario. Without factors (callers that only
    need the model series and ratios) the growth series are skipped.
    """
    trend_of = {sdef.key: sdef.trend for sdef in all_series_defs()}
    for key, numerator, denominator, *_ in RATIOS:
        if numerator in detrended and denominator in detrended:
            detrended[key] = {
                year: detrended[numerator][year] / detrended[denominator][year]
                for year in detrended[numerator]
                if year in detrended[denominator]
            }
    for key, source, *_ in GROWTH:
        if factors is not None and source in detrended:
            detrended[key] = growth_rates(apply_trend(detrended[source], trend_of[source], factors))


def extract_detrended(
    container: gt.Container, factors: dict[str, dict[int, float]] | None = None, warn: bool = False
) -> dict[str, dict[int, float]]:
    """Detrended series + derived ratios/growth rates, enough for shock-deviation comparisons."""
    detrended: dict[str, dict[int, float]] = {}
    for sdef in all_series_defs():
        values = read_records(container, sdef)
        if not values:
            if warn:
                print(f"  WARNING: no data for {sdef.key} ({sdef.gdx_name}{list(sdef.selector)})")
            continue
        detrended[sdef.key] = values
    add_derived(detrended, factors)
    return detrended


def extract_baseline(container: gt.Container) -> tuple[dict[str, dict[int, float]], dict[str, list[float | None]]]:
    """Returns (detrended series for shock comparisons, actual-level columns for the app)."""
    factors = read_trend_factors(container)
    detrended = extract_detrended(container, factors, warn=True)
    columns: dict[str, list[float | None]] = {}
    for sdef in all_series_defs():
        if sdef.key not in detrended:
            continue
        scale = DISPLAY_SCALE.get(sdef.key, 1)
        actual = apply_trend(detrended[sdef.key], sdef.trend, factors)
        columns[sdef.key] = to_column({year: value * scale for year, value in actual.items()})
    for key in DERIVED_KEYS:
        if key in detrended:
            columns[key] = to_column({year: value * 100 for year, value in detrended[key].items()})
    return detrended, columns


def read_hbi(container: gt.Container) -> float | None:
    if "rHBI" not in container.data:
        return None
    records = container.data["rHBI"].records
    if records is None or len(records) == 0:
        return None
    return sig_round(float(records.iloc[0]["level"]))


def lukning_share(container: gt.Container, gdp: dict[int, float], year: int) -> float:
    """vtLukning / vBNP in pct. in `year` of a financed solve (the reference has no lukkeskat, so the
    level is the effect). tLukning is the same every year; this share drifts a little with the tax base."""
    revenue = read_records(container, SeriesDef("vtLukning", "vtLukning", ("tot",), "", "", "", "", None, "pp"))
    if year not in revenue or not gdp.get(year):
        raise ValueError(f"no vtLukning/vBNP in {year}")
    return revenue[year] / gdp[year] * 100


SIZING_YEARS = range(2022, 2031)


def build_sizing(reference: gt.Container, detrended: dict[str, dict[int, float]],
                 factors: dict[str, dict[int, float]]) -> dict:
    """What proposal presets are sized with (makroskop-48o): nominal GDP in mia. kr. by price year,
    the households' structural employment snLHh(tot) in 2030 (1.000 persons; the base that
    Arbejdsudbud_beskaeftigelse moves by 1 %, which leaves out snLxDK and so is below snL(tot)) and
    each fiscal shock's static saldo effect at ×1."""
    vbnp = apply_trend(detrended["vBNP"], "fvt", factors)
    snlhh = read_records(reference, SeriesDef("snLHh", "snLHh", ("tot",), "", "", "", "", None, "pct"))
    if 2030 not in snlhh:
        raise ValueError("no snLHh(tot,2030) in the reference")
    return {
        "year": 2030,
        "vBNP": {str(year): sig_round(vbnp[year]) for year in SIZING_YEARS},
        "snLHh2030": sig_round(snlhh[2030]),
        "staticSaldoPct": {k: sig_round(v) for k, v in static_saldo.all_static(static_saldo.GdxReference(reference)).items()},
    }


def deviation_series(
    container: gt.Container, baseline_detrended: dict[str, dict[int, float]],
    factors: dict[str, dict[int, float]] | None = None,
) -> tuple[dict[str, dict[int, float]], dict[str, dict[int, float]]]:
    """Deviations from `baseline_detrended` for every year the GDX holds, as {key: {year: value}}.

    Level series in pct., rates and the derived ratios/growth rates in pct.-points. Returns
    (deviations, shock_detrended); the second is the shock's own detrended series, which the
    closure-share stamp needs. Years are not clipped to the app's YEARS, so a caller comparing
    whole horizons (dream_comparison.py) sees the model's last year, 2129.
    """
    deviations: dict[str, dict[int, float]] = {}
    shock_detrended: dict[str, dict[int, float]] = {}
    for sdef in all_series_defs():
        if sdef.key not in baseline_detrended:
            continue
        values = read_records(container, sdef)
        if not values:
            continue
        shock_detrended[sdef.key] = values
        base = baseline_detrended[sdef.key]
        if sdef.dev_mode == "pct":
            deviations[sdef.key] = {y: (v / base[y] - 1) * 100 for y, v in values.items() if y in base and base[y] != 0}
        else:  # "pp" and "gdp_pp" handled below via ratios; raw pp here
            deviations[sdef.key] = {y: (v - base[y]) * 100 for y, v in values.items() if y in base}
    add_derived(shock_detrended, factors)
    for key in DERIVED_KEYS:  # ratios and growth rates: pct.-point differences
        if key in shock_detrended and key in baseline_detrended:
            base = baseline_detrended[key]
            deviations[key] = {
                year: (value - base[year]) * 100 for year, value in shock_detrended[key].items() if year in base
            }
    return deviations, shock_detrended


def extract_shock(
    gdx_path: Path, baseline_detrended: dict[str, dict[int, float]], factors: dict[str, dict[int, float]] | None = None
) -> dict:
    """Compute deviation-from-baseline columns for one solved shock GDX."""
    container = open_gdx(gdx_path)
    solver_meta = read_solver_meta(container)
    by_year, shock_detrended = deviation_series(container, baseline_detrended, factors)
    deviations = {key: to_column(values) for key, values in by_year.items()}
    share = None
    if solver_meta.get("closure") == "tax-reaction":
        if not solver_meta.get("from_year"):
            raise SystemExit(f"{gdx_path.name}: financed solve without from_year in its stamp")
        share = sig_round(lukning_share(container, shock_detrended.get("vBNP", {}), int(solver_meta["from_year"])))
    return {"deviations": deviations, "hbi": read_hbi(container), "solverMeta": solver_meta,
            "lukningShare": share}


# Data vintage per MAKRO release, as DREAM asks results to be cited ("MAKRO 26-juni baseret på
# Nationalregnskabsdata fra marts 2026", Martin Bonde, 2026-09-09). Not derivable from the repo,
# so it is keyed on the README's version line; an unknown release gets no data-basis line.
DATA_BASIS_DA = {
    "MAKRO 2026-June": "Nationalregnskabsdata fra marts 2026",
    # DREAM's version note (commit 7cdf9d4): "Med data fra juni-/juli-dataopdatering"; the exact
    # Nationalregnskab vintage is still to be confirmed with DREAM (makroskop-7y5).
    "MAKRO 2026-September": "Nationalregnskabsdata fra DREAMs juni/juli 2026-dataopdatering",
}


# DREAM can put a new model on main without a new version line in the README. Such a model is named here,
# keyed on the commit of its files (7 digits), and the label goes no further than that commit.
# 799d504: README "MAKRO 2026-September", commit message "2026-Efterår - med data baseret på makrobk fra
# 1. december 2026". The name is MAKROskop's own, after the month of the commit, in DREAM's naming pattern
# (owner's decision 2026-12-26, makroskop-qs3.2); the data basis is DREAM's wording.
RELEASE_LABELS = {
    "799d504": {"name": "MAKRO 2026-December", "dataBasisDa": "Databanken makrobk fra 1. december 2026"},
}


# The files in the MAKRO checkout the published data is read from: scenarios are solved on the zip
# (its equations' hash is stamped in every GDX) from baseline.gdx, which the baseline pages show.
MODEL_INPUTS = ("Model/deep_dynamic_calibration.zip", "Model/Gdx/baseline.gdx")


def _git(makro_root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(makro_root), *args],
                          capture_output=True, text=True, check=False).stdout.strip()


def input_commit(makro_root: Path, paths: Sequence[str]) -> str:
    """Short hash of the last commit in the checkout's history that changed any of `paths`.

    This, not HEAD, identifies the upstream state behind data read from those files: DREAM commits
    other things to main between model versions (shock files, databanks), and stamping HEAD would
    relabel every published file each time the checkout moves (makroskop-big). Paths git has never
    seen fall back to HEAD.
    """
    return _git(makro_root, "log", "-1", "--format=%h", "--", *paths) or _git(makro_root, "rev-parse", "--short", "HEAD")


def input_date(makro_root: Path, paths: Sequence[str]) -> str:
    """ISO date of that commit (committer date), or "" for paths git has never seen."""
    return _git(makro_root, "log", "-1", "--format=%cs", "--", *paths)


def zip_dump_date(makro_root: Path) -> str:
    """ISO date the CONVERT dump was written: the newest member timestamp in the calibration zip ("" without one)."""
    zip_path = makro_root / "Model/deep_dynamic_calibration.zip"
    if not zip_path.exists():
        return ""
    with zipfile.ZipFile(zip_path) as archive:
        year, month, day = max(info.date_time for info in archive.infolist())[:3]
    return f"{year:04d}-{month:02d}-{day:02d}"


def inputs_differ_from(makro_root: Path, commit: str, paths: Sequence[str]) -> bool:
    """True when the checkout's files at `paths` are not the ones in `commit`: edited without a commit, or
    changed by a commit a path-limited log does not land on (a merge)."""
    return subprocess.run(["git", "-C", str(makro_root), "diff", "--quiet", commit, "--", *paths],
                          capture_output=True, check=False).returncode == 1


def model_version(makro_root: Path, inputs: Sequence[str] = MODEL_INPUTS) -> dict[str, str]:
    """Name, commit, fingerprint (data_fingerprint) and data basis of the checkout's model.

    The commit is where `inputs` last changed and the name is the README's version line at that commit
    (or our RELEASE_LABELS for it), so both describe the files the data is read from, whatever DREAM has committed since. Refuses a
    checkout whose inputs are not that commit's files: the fingerprint is read from the working tree.
    """
    commit = input_commit(makro_root, inputs)
    if commit and inputs_differ_from(makro_root, commit, inputs):
        raise SystemExit(f"{makro_root}: {', '.join(inputs)} differ from commit {commit} (uncommitted changes?); "
                         "data read from them cannot be labelled with that commit")
    readme = (_git(makro_root, "show", f"{commit}:README.md") if commit else "") \
        or (makro_root / "README.md").read_text(encoding="utf-8")
    name = readme.splitlines()[0].lstrip("# ").strip()
    label = next((label for release, label in RELEASE_LABELS.items() if commit.startswith(release)),
                 {"name": name, "dataBasisDa": DATA_BASIS_DA.get(name, "")})
    return {"name": label["name"], "commit": commit, "fingerprint": checkout_fingerprint(makro_root),
            "dataBasisDa": label["dataBasisDa"]}


def data_fingerprint(equations: str, reference: str) -> str:
    """The published identity of a model: its equations and the baseline.gdx the scenarios start from,
    e.g. 'da9b8e59d651-3a39f7fdee98'.

    Both halves come from the solver's stamp (`fingerprint`, `reference`). The equations' hash is not
    enough: DREAM's zips of 2026-10-29 and 2026-12-18 hold the same raw.gms with other parameters and
    data (makroskop-qs3.1). A run from the zip's own calibration point has no baseline half.
    """
    baseline = reference.removeprefix("baseline.gdx ") if reference.startswith("baseline.gdx ") else ""
    return f"{equations}-{baseline}" if equations and baseline else equations


def checkout_fingerprint(makro_root: Path) -> str:
    """data_fingerprint of the checkout's own model files."""
    baseline = makro_root / "Model/Gdx/baseline.gdx"
    reference = f"baseline.gdx {hashlib.sha256(baseline.read_bytes()).hexdigest()[:12]}" if baseline.exists() else ""
    return data_fingerprint(model_fingerprint(makro_root), reference)


def model_fingerprint(makro_root: Path) -> str:
    """sha256 of raw.gms inside the calibration zip — the same stamp freesolver writes into its GDX files.
    Identifies the equations only; data_fingerprint identifies the model."""
    zip_path = makro_root / "Model/deep_dynamic_calibration.zip"
    if not zip_path.exists():
        return ""
    with zipfile.ZipFile(zip_path) as archive:
        return hashlib.sha256(archive.read("raw.gms")).hexdigest()[:12]


def read_solver_meta(container: gt.Container) -> dict[str, str]:
    """The `makroskop_meta` stamp freesolver writes (fingerprint, shock spec, date), or {}."""
    if "makroskop_meta" not in container.data:
        return {}
    records = container.data["makroskop_meta"].records
    if records is None:
        return {}
    return {str(row.iloc[0]): str(row.iloc[1]) for _, row in records.iterrows()}


def read_stamp(gdx_path: Path) -> dict[str, str]:
    """The solver stamp alone, without loading the solution; {} for an unstamped file."""
    container = gt.Container(system_directory=gamspy_base.directory)
    try:
        container.read(str(gdx_path), symbols=["makroskop_meta"])
    except ValueError:  # gams.transfer: the symbol does not exist in the file
        return {}
    return read_solver_meta(container)


def stamp_errors(found: dict[str, list[tuple[str, Path]]]) -> list[str]:
    """Every scenario whose solver stamp disagrees with its catalog run (makroskop-gnp.1)."""
    return [
        f"{gdx_path.name}: {line}"
        for shock_name, variants in found.items()
        for suffix, gdx_path in variants
        if (stamp := read_stamp(gdx_path))
        for line in stamp_mismatches(shock_name, suffix, stamp, MODEL_HORIZON_END)
    ]


def reference_errors(reference_stamp: dict[str, str], scenario_stamps: dict[str, dict[str, str]]) -> list[str]:
    """Scenarios that did not start from the point in _reference.gdx (makroskop-f67).

    Every deviation is measured against that file, so a scenario solved from another point (the zip's
    calibration point, or another baseline.gdx) would ship the gap between the two points as an effect.
    Files stamped before the field existed started from the calibration point.
    """
    want = reference_stamp.get("reference", "calibration point")
    return [f"{name}: solved from '{got}', but _reference.gdx is '{want}'"
            for name, stamp in scenario_stamps.items()
            if (got := stamp.get("reference", "calibration point")) != want]


def reference_baseline_errors(reference_stamp: dict[str, str], baseline_sha256: str) -> list[str]:
    """A reference taken from another baseline.gdx than the checkout's (makroskop-f67): baseline.json and
    the model commit are read from the checkout, so the scenarios must have started from that very file."""
    got = reference_stamp.get("reference", "calibration point")
    if got.startswith("baseline.gdx ") and got != f"baseline.gdx {baseline_sha256[:12]}":
        return [f"_reference.gdx was taken from '{got}', but the MAKRO checkout's baseline.gdx is {baseline_sha256[:12]}"]
    return []


def first_period_errors(scenario_stamps: dict[str, dict[str, str]]) -> list[str]:
    """Scenarios solved under another first-period rule than the rest (freesolver Window.first_period):
    with and without it, the shock year differs."""
    stamped = {name: stamp.get("first_period", "not stamped") for name, stamp in scenario_stamps.items()}
    if len(set(stamped.values())) <= 1:
        return []
    common = max(set(stamped.values()), key=list(stamped.values()).count)
    return [f"{name}: first period '{got}', the other scenarios '{common}'"
            for name, got in stamped.items() if got != common]


def solved_spec(solver_meta: dict[str, str]) -> dict | None:
    """The shock as the solver ran it, for the scenario JSON (the catalog `definition` is the wording).

    Only called after stamp_errors passed, so a stamped file has every field.
    """
    if not solver_meta:
        return None
    return {
        "shock": solver_meta["shock"],
        "factor": float(solver_meta["factor"]),
        "delta": float(solver_meta["delta"]),
        "profile": solver_meta["profile"],
        "closure": solver_meta["closure"],
        "endogenized": solver_meta["endogenized"],
        "fromYear": int(solver_meta["from_year"]),
        "shockYears": solver_meta["shock_years"],
        "exported": solver_meta.get("exported", ""),
    }


def scenario_model_version(solver_meta: dict[str, str], current: dict[str, str]) -> dict[str, str]:
    """Which MAKRO version a scenario GDX was solved on.

    A stamped file whose fingerprint matches the current MAKRO checkout gets that
    checkout's name/commit; a stamped file with a different fingerprint is reported
    as unknown-but-different (the app warns); an unstamped file is *assumed* to match.
    """
    stamped = data_fingerprint(solver_meta.get("fingerprint", ""), solver_meta.get("reference", ""))
    if stamped and stamped == current["fingerprint"]:
        return {**current, "source": "gdx"}
    if stamped:
        return {"name": "anden MAKRO-version", "commit": "", "fingerprint": stamped, "source": "gdx"}
    return {**current, "source": "assumed"}


def sector_labels(container: gt.Container) -> dict[str, str]:
    records = container.data["s_"].records
    labels = {row.iloc[0]: row["element_text"] for _, row in records.iterrows() if row["element_text"]}
    labels["off"] = labels.get("off", "Offentlig sektor")
    return labels


def build_meta(container: gt.Container, makro_root: Path, available_shocks: dict[str, list[str]]) -> dict:
    series_meta = [
        {
            "key": sdef.key, "labelDa": sdef.label_da, "labelEn": sdef.label_en,
            "group": sdef.group, "unit": sdef.unit_da, "devMode": sdef.dev_mode,
            "sector": sdef.selector[0] if sdef.group == "Brancher" else None,
        }
        for sdef in all_series_defs()
    ]
    series_meta += [
        {"key": key, "labelDa": label_da, "labelEn": label_en, "group": group, "unit": unit, "devMode": "pp", "sector": None}
        for key, _, _, label_da, label_en, group, unit in RATIOS
    ]
    series_meta += [
        {"key": key, "labelDa": label_da, "labelEn": label_en, "group": group, "unit": unit, "devMode": "pp", "sector": None}
        for key, _, label_da, label_en, group, unit in GROWTH
    ]
    return {
        "model": model_version(makro_root),
        "yearStart": YEAR_START,
        "yearEnd": YEAR_END,
        "lastDataYear": 2025,
        "defaultShockYear": 2030,
        "sectors": sector_labels(container),
        "series": series_meta,
        "shocks": [
            {
                "name": shock.name, "labelDa": shock.label_da, "labelEn": shock.label_en,
                "group": shock.group, "available": available_shocks.get(shock.name, []),
            }
            for shock in SHOCKS
        ],
        "variations": [
            {"suffix": suffix, "labelDa": label_da, "labelEn": label_en}
            for suffix, label_da, label_en in VARIATIONS
        ],
    }


def scan_shock_gdx_files(shocks_dir: Path) -> dict[str, list[tuple[str, Path]]]:
    """Map shock name -> [(variation suffix, gdx path)] for files like Bundskat_ufin.gdx."""
    found: dict[str, list[tuple[str, Path]]] = {}
    if not shocks_dir.is_dir():
        return found
    for gdx_path in sorted(shocks_dir.glob("*.gdx")):
        stem = gdx_path.stem
        for shock in SHOCKS:
            for suffix, *_ in VARIATIONS + [("", "", "")]:
                if stem == f"{shock.name}{suffix}":
                    found.setdefault(shock.name, []).append((suffix, gdx_path))
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--makro-root", type=Path, default=Path(__file__).parent.parent.parent / "MAKRO")
    parser.add_argument("--out", type=Path, default=Path(__file__).parent.parent / "app" / "static" / "data")
    parser.add_argument("--shocks-dir", type=Path, default=Path(__file__).parent / "shock_gdx")
    args = parser.parse_args()

    # Before anything is written: the page copy comes from the catalog, so a scenario solved at
    # another size, closure or shock year must not be published under the catalog's wording.
    found = scan_shock_gdx_files(args.shocks_dir)
    if errors := stamp_errors(found):
        raise SystemExit("solver stamp disagrees with the catalog (etl/catalog.py SHOCK_RUNS):\n  "
                         + "\n  ".join(errors))

    reference_path = args.shocks_dir / "_reference.gdx"
    if reference_path.exists():
        stamps = {gdx_path.name: read_stamp(gdx_path) for variants in found.values() for _, gdx_path in variants}
        reference_stamp = read_stamp(reference_path)
        baseline_sha = hashlib.sha256((args.makro_root / "Model/Gdx/baseline.gdx").read_bytes()).hexdigest()
        if errors := (reference_errors(reference_stamp, stamps) + reference_baseline_errors(reference_stamp, baseline_sha)
                      + first_period_errors(stamps)):
            raise SystemExit("scenarios, _reference.gdx and the MAKRO checkout do not belong together:\n  "
                             + "\n  ".join(errors))

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "shocks").mkdir(exist_ok=True)

    print("Reading baseline.gdx ...")
    baseline = open_gdx(args.makro_root / "Model/Gdx/baseline.gdx")
    factors = read_trend_factors(baseline)
    detrended, columns = extract_baseline(baseline)

    # Solver-produced shock GDXs are compared against the point they started from, exported as
    # _reference.gdx: DREAM's baseline.gdx since makroskop-f67 (the stamps were checked above), the
    # zip's own calibration point before that.
    reference_path = args.shocks_dir / "_reference.gdx"
    if reference_path.exists():
        print("Reading solver reference (_reference.gdx) for shock comparisons ...")
        reference_container = open_gdx(reference_path)
        shock_reference = extract_detrended(reference_container, factors)
        sizing = build_sizing(reference_container, shock_reference, factors)
    else:
        shock_reference = detrended
        sizing = None
    (args.out / "baseline.json").write_text(
        json.dumps({"years": YEARS, "series": columns, "indicators": {"rHBI": read_hbi(baseline)}}),
        encoding="utf-8",
    )
    print(f"  wrote baseline.json ({len(columns)} series)")

    current_version = model_version(args.makro_root)
    available: dict[str, list[str]] = {}
    for shock_name, variants in found.items():
        for suffix, gdx_path in variants:
            print(f"Reading shock {gdx_path.name} ...")
            extracted = extract_shock(gdx_path, shock_reference, factors)
            payload = {"shock": shock_name, "variation": suffix, "synthetic": False,
                       "definition": shock_definition(shock_name, suffix, MODEL_HORIZON_END,
                                                      lukning_share=extracted.pop("lukningShare")),
                       **extracted}
            solver_meta = payload.pop("solverMeta")
            payload["solved"] = solved_spec(solver_meta)
            payload["modelVersion"] = scenario_model_version(solver_meta, current_version)
            if payload["modelVersion"]["source"] == "assumed":
                print(f"  note: {gdx_path.name} carries no solver stamp; assuming {current_version['name']}")
            elif payload["modelVersion"]["fingerprint"] != current_version["fingerprint"]:
                print(f"  WARNING: {gdx_path.name} was solved on a different model "
                      f"(fingerprint {payload['modelVersion']['fingerprint']} != {current_version['fingerprint']})")
            if reference_path.exists():
                # solver scenarios fix pre-window years, so the 2022-evaluated HBI is frozen
                payload["hbi"] = None
            (args.out / "shocks" / f"{shock_name}{suffix}.json").write_text(json.dumps(payload), encoding="utf-8")
            available.setdefault(shock_name, []).append(suffix)

    meta = build_meta(baseline, args.makro_root, available)
    if sizing is not None:
        meta["sizing"] = sizing
    (args.out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    print("  wrote meta.json")


if __name__ == "__main__":
    main()
