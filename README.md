# LKF Scientific Validation Bot

**Independent research software prototype by Lissandra Kruse Fuganti**, Brazilian software developer, court-appointed digital forensics expert and Master's student in Applied Computing at UEPG. Developed with AI-assisted programming and reviewed through reproducible public-fixture tests. This repository is not an official OHDSI product or clinical tool.

## Why a non-generative validator?

This prototype follows the source-oriented philosophy of [Onça Pintada](https://onca-pintada-lkf.onrender.com/), a free Brazilian study and research platform. Onça Pintada helps users discover sources; this separate tool computes and checks evidence. It does not produce natural-language answers from a language model, generate clinical facts, or interpolate unavailable data.

Generative systems can support exploration, study planning and prototype development. Deterministic validators complement them: given the same data, version, and rules, they produce auditable evidence and stable decisions. Every result is limited to its explicit test scope. Unavailable inputs remain **UNVERIFIED**. A passed schema or fixture test is not proof of clinical performance, regulatory compliance or data quality in production.

## Two initial modules

| Module | Inputs | Verified result on 2026-12-29 |
|---|---|---|
| GIS — MapBiomas metadata | Actual pinned gaiaCatalog v0.1 JSON Schema and candidate recipe | No schema errors; eight intentionally invalid metadata controls rejected. 41 published hierarchical legend codes represented. |
| HADES — StudyStudio | Twelve upstream public synthetic StudyPack examples, pinned protocol configurations, public demo signatures/roster | All 12 expected adopt/exclude decisions and reasons matched; 216 manifest entries checked, two deliberate mismatches identified; five public pack signatures and two coordinator signatures verified. |

**Important:** both MapBiomas TIFF HTTP checks returned 403. No raster pixels, actual header CRS, dtype, NoData/masks, file hashes or class presence were verified. The recipe is a draft, not an ingestion-ready source. The StudyStudio checker independently replays the published synthetic examples only; it is not a security assessment, does not run the full application UI or any clinical analysis, and does not certify real submissions.

## Reproduce

Requires Python 3.12 (tested), Git, network access to the published sources or their verified local copies. The validator is read-only with respect to upstream projects. It does not send messages or upload patient data.

```sh
python -m pip install -r requirements.txt
git clone https://github.com/OHDSI/StudyStudio.git /tmp/StudyStudio
git -C /tmp/StudyStudio checkout 78f38c02ef632c18f26cc1d9e1631da942a22746
python run_validation.py --studystudio /tmp/StudyStudio > validation.json
```

The runner returns a nonzero exit code for FAIL or UNVERIFIED test execution, and JSON records scope and evidence. An overall PASS only means the two **bounded tests** passed; the underlying raster and clinical outcomes remain explicitly UNVERIFIED. The GIS script accepts `--schema PATH` for a local, SHA-256-verified copy and `--probe` for optional public HTTP HEAD checks. It never downloads the huge TIFFs.

```sh
python gis_mapbiomas.py --recipe-only > candidate_mapbiomas.jsonld
python gis_mapbiomas.py --probe > gis.json
python hades_studystudio_audit.py /tmp/StudyStudio > hades.json
```

`reports/` contains an actual dated execution, including negative controls and limitations. Python direct dependency versions are pinned to the tested environment; OS/transitive dependency equivalence is not claimed. The optional GitHub Actions workflow runs the same entry point against the pinned public inputs on push or manual dispatch.

## Sources and attribution

- [gaiaCatalog #18 — request for another reference specification](https://github.com/OHDSI/gaiaCatalog/issues/18); schema source [pinned commit](https://github.com/OHDSI/gaiaCatalog/blob/ef8b2757bfbc64fa052430807a6e87e7f866694a/schema/generated/gaia_recipe_v0_1.schema.json); SHA-256: `9928a650e93611d46832ff2d8cef322cb97ce6ab1b9d9167fbb686c0767fdb96`.
- MapBiomas Brasil, [annual land-cover/use data, Collection 11](https://brasil.mapbiomas.org/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/) and [FAQ](https://brasil.mapbiomas.org/faq/), consulted 2026-12-29. Metadata and translated class labels attributed to Projeto MapBiomas (CC BY 4.0); source data stays with its original publisher. The two-year pilot is contextual environmental data, not person-level exposure.
- [StudyStudio synthetic samples and expected outcomes](https://github.com/OHDSI/StudyStudio/blob/78f38c02ef632c18f26cc1d9e1631da942a22746/samples/README.md); [documented protected-section implementation](https://github.com/OHDSI/StudyStudio/blob/78f38c02ef632c18f26cc1d9e1631da942a22746/src/lib/strategus/executeScript.ts). Uses independent Python implementations of published conventions; no upstream code, archives, demo keys, or data bundled.

## Collaboration

This is an initial independently maintained contribution proposal, not an accepted OHDSI contribution. Feedback about schema choices, synthetic test coverage and reproducibility is welcome. Contributions to external projects will be reviewed through their normal processes. The repository's original software licensing is not yet specified; this does not change upstream code or data licenses.
