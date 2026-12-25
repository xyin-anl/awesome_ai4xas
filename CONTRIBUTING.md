# Contributing

Corrections are as valuable as new entries. If you cannot verify a claim, open an issue with the text in doubt and the
best primary source you know.

## Add or update an entry

1. Edit `data/resources.json`; `data/resources.schema.json` lists every field and its allowed values. Never edit between
   the `GENERATED` markers in the README.
2. Check the scope (`curation_protocol.md`, Scope and Scope rulings): machine learning or AI
   that predicts, reads, analyzes or plans the measurement of X-ray absorption spectra and has been evaluated, or a
   dataset, tool or review for such work. Work on XES, RIXS, EELS or XPS counts only if it is also evaluated on X-ray
   absorption spectra (`multimodal_xas`). A repository without any evaluation goes to `data/deferred.json` with the
   reason.
3. Choose one `category`:
   - `predict`: structure to spectrum;
   - `read` (shown as Interpret spectra): spectrum to structure, oxidation state, coordination or other properties,
     including machine-learning-assisted and Bayesian fitting;
   - `analyze`: denoising, unmixing, clustering, imaging, series;
   - `plan`: choosing what to measure, closed loops, quality control during the measurement;
   - `dataset`, `software`, `review`.
4. Link the paper or preprint, and the official code, data and models. If no paper exists, set `source_access` to
   `repository_only` and say "No paper found." in `notes`.
5. Give one record in `evaluations` for each test set. This is the part readers rely on most:
   - `origin` says what was tested: `measured`, `simulated`, `perturbed_simulation` (simulated with added noise or
     broadening), `mixed` (measured spectra combined with synthetic ones, such as synthetic mixtures of measured
     references; the list shows it as mixed, not measured) or `not_stated`. Never write `measured` for a test on simulated spectra.
   - `absorber_edge` says which absorber and edge that test set had, not what the method covers. Write pairs such as
     `Fe K`, `Mn, Co, Ni K` or `Pd K; Au L3`, or the element alone (`Zr`) when the source gives no edge; an element
     alone still matches a search for it. Text in any other form is shown as written and matches no element search.
   - `technique` is `XAS` unless the test spectra are something else (`EELS`, `XES`, `PDF`, `other`). Only `XAS` tests
     count toward "tested on": a measured energy-loss spectrum is not a test on measured X-ray absorption.
   - `where` is required: the table, figure or section you read the result from.
   - A method needs at least one evaluation; one without goes to `data/deferred.json`.
   - `scored` is `true` or `false` for a measured `XAS` test and `null` for every other test: `true` when the
     source reports a number or right and wrong answers that set the method's output on measured spectra against a
     named reference; a fit residual, self-consistency or time saved alone leaves it `false` (see **Scored** in
     [`curation_protocol.md`](curation_protocol.md#rules-a-reader-can-rely-on)). Quote the number in `result`.
6. Quote results as the source gives them, with the test set and metric. If a method was tested on simulated spectra
   only, say so in `limitations`.
7. For a dataset, `data_origin` says whether its spectra are measured, simulated or mixed. For software, `related` lists
   the ids of the listed works that use it. A licence is an SPDX id, `none stated`, or `custom` with the terms quoted in
   `artifact_note`.
8. Write for the list's reader: no workflow words, and name other entries by their names, not their ids.
9. `group_work` is set on an entry the maintainers feature under "From our group": it lists the group members among
   the authors, written exactly as in `authors`. Otherwise it is `null`. A hosted demo goes in
   `artifact_links` with role `tool`, an inference example with role `inference`.
10. Set `verified_at` to the day you reread the claims against the source, `links_checked_at` to the day you opened the
   links, and the catalog's `last_updated`.

## Check before a pull request

```bash
python3 scripts/catalog.py render
python3 scripts/catalog.py check
python3 -m unittest discover -s tests -v
```

`check` names each entry that breaks a rule, and fails if the README is not what `render` writes. In the pull request,
say why the entry is in scope and which source you read.
