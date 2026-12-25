# Curation protocol

This file records how the catalog was built and checked, the scope rulings made on the way, and every later pass.
The catalog itself is [`data/resources.json`](data/resources.json); the README tables are generated from it.

## How an entry is checked

1. **Read from the source.** A reader opens the paper (full text where it can be reached, else the abstract), the
   repository and the data record, and fills the fields: task, inputs and target, method, training data and its
   origin, one evaluation record per test set (technique, origin, absorbing element and edge, size, split, metric,
   result and the table, figure or section it comes from), the reported result, limitations, links and licences.
   `source_access` records whether the entry rests on the full text, the abstract only or the repository only.
2. **Read again, blind.** A second reader of another model family (Codex, OpenAI) is given only each entry's name,
   title and links, and fills the same fields without seeing the first reading. The two readings are compared field
   by field on what matters most to a reader: what the method was tested on, the measured elements and edges, the
   category and the year.
3. **Settle disagreements at the source.** A contradiction (measured against simulated only, or a test the other
   reading does not find) is settled by a third reader who reopens the source at the locators both readers give and
   quotes the passage that decides it; only the publisher's, the authors' or a repository's own copy is used. A measured test set
   found by one reader only is added after it is found at its locator. A category disagreement is settled by the
   definitions below. A year disagreement is settled by Crossref.
4. **Check the metadata by script.** Title, first and last author, year, venue, links, licences and repository status
   are compared with Crossref, arXiv, DataCite (Zenodo, Figshare), GitHub and Hugging Face, and every link is opened.
5. **Check the catalog.** `python3 scripts/catalog.py check` validates every entry against the schema and the rules
   below and confirms that the README matches the catalog.

## Rules a reader can rely on

- **Tested on** is computed from the X-ray absorption test sets alone and never typed by hand: *measured* needs a
  test set of measured X-ray absorption spectra; a test set mixing measured and synthetic spectra is *mixed*, not
  measured; a measured test on electron energy-loss or another technique is recorded but does not count. The measured
  elements and edges are those of the measured test sets, never the entry's own coverage.
- **Scored** marks a measured X-ray absorption test whose source gives a number that sets the method's output on
  measured spectra against a reference: a known or independently measured answer, the measured spectrum itself for a
  model that predicts spectra, or a full measurement for a method that measures less. A comparison by eye, an
  application with no independent answer, the method's own fit quality and time saved without an accuracy check are
  *not scored*. Each test is marked by hand in `evaluations[].scored`; the entry's label is computed from the marks,
  and a scored Ni test never makes an unscored Fe test of the same entry scored.
- **Year** is the citation year of the version of record (Crossref's print date, else its online date);
  `first_appeared` is the earliest public version (preprint, online-first article or repository).
- **Categories.** *Predict spectra*: structure to spectrum. *Interpret spectra*: spectrum to structure or chemistry,
  including machine-learning-assisted fitting. *Analyze data*: denoising, unmixing, clustering, imaging and operando
  series. *Plan experiments*: choosing what to measure next, on-the-fly quality control of scans, closed loops,
  beamline agents. *Datasets*: the main release is a collection of spectra. *Software*: a code or platform whose own
  release is the contribution; a machine-learning package sits under its task. *Reviews*.
- **Licences** are SPDX identifiers where the source gives one; otherwise "none stated", or "custom" with the terms
  quoted in the entry.
- **Results are the authors' own**, quoted with their locator, and not comparable across entries.

## Scope rulings

Each ruling below was made while reading and applies to every entry it covers.

- **Bayesian and evolutionary fitting** (25 Dec 2026). Bayesian inference, Bayesian optimization, Gaussian
  processes and evolutionary or other global-search fitting of XAS are in, as data-driven fitting (*Interpret
  spectra*, or *Plan experiments* when they choose measurements). Plain least-squares fitting and reverse Monte Carlo
  without a learned or Bayesian component are out, as is an exhaustive grid of least-squares fits.
- **Sparse regression and compressed sensing** are in under the same rule; automated least-squares fitting with
  nothing learned is out. Unsupervised learning (self-organizing maps, t-SNE, clustering) is in when evaluated.
  Sparse and low-rank imaging is in when the recovery of spectra or chemical states is tested, out when only image
  quality is.
- **A repository with an evaluation but no paper** is in, with `source_access: repository_only` and a note; a
  repository with no evaluation is deferred.
- **One code base behind several papers**: each paper keeps its own entry and links the shared code; the code base is
  a software entry only when it has its own release or documentation.
- **A repository that extends a listed work's code on the same data** is out; it brings no new method or dataset.
- **A dataset** is in without a listed work that uses it, and with no licence stated (the entry says so); supporting
  simulation codes need a listed work that uses them.
- **The maintainers' own work** is listed on the same rules as anyone else's, once it is public, with no badge.
- **Learned interatomic potentials and structure generators** (25 Dec 2026) are in, under *Predict spectra* with the
  tag *learned potential*, when their structures are checked against XAS through spectra from a conventional code;
  the spectra themselves are not learned.
- **A method whose result could not be read** (the publisher refuses automated access and the abstract reports the
  method only), or whose authors call their only comparison diagnostic before the paper appears, is deferred and
  rechecked weekly.
- **An energy-loss spectrum is not an X-ray absorption test**, also when a paper frames its spectra as "ELNES/XANES":
  a measured spectrum that the source or the group's own later work names as ELNES is recorded as EELS, and one whose
  technique the source never names is recorded as `other`.

## December 25 2026 initial build

1. **Search, 25 Dec 2026.** Six searches, one per part of the field (spectra predicted from structure; structure and
   chemistry read from spectra; analysis, denoising and imaging; experiment planning and autonomy; datasets and
   software; reviews and neighbouring techniques), each run by a Claude (Anthropic) reading agent over arXiv, ChemRxiv,
   Crossref, OpenAlex, GitHub, Hugging Face, Zenodo and the open web, from 2010 to 25 Dec 2026, gave 692 distinct
   candidates; earlier work came in through reference lists. Two checks for missed work followed: the works citing the twenty landmark entries (2,372 citing records
   from OpenAlex; of the 186 that name both XAS and machine learning, 166 were already found) and the reference lists
   of the reviews (33 cited works not yet found). Every candidate that was in or near scope was read: 585 works.
2. **First reading.** Each work was read from its own source, the full text where it could be reached, and each
   field recorded with where it came from. Of the 311 entries listed, 199 rest on the full text, 79 on the
   abstract only (the publisher refused automated access, or the paper is closed) and 33 on a repository with no
   paper. 60 works are held in `data/deferred.json` (no evaluation yet, data not yet released, or a source that
   could not be read), 209 were ruled out of scope, and 5 were folded into the entry of the work they belong to
   (a test set, a web app or a repository of a listed paper; `merges.json` in the build records each).
3. **Second reading, blind.** Codex (OpenAI) read all 311 entries from their names, titles and links alone, without
   the first reading: first the twenty landmark entries, to test the field definitions, then the rest. The two
   readings were compared on what each method was tested on, the measured elements and edges, the category and the
   year. They disagreed, or one found what the other did not, at 85 points on 72 entries: 20 contradictions on what a
   method was tested on, 45 tests or elements found by one reading only, and 20 measured tests whose element was not
   named. A third reader (Claude) settled each at the source, quoting the passage that decides it: the second reading
   held at 50 points, the first at 9, each in part at 13 and neither at 2; 11 could not be settled because the source
   could not be opened, and those entries say what they rest on. A check of a calculation rather than of the method,
   and a comparison stated in words but not shown, are not counted as tests. Category disagreements (25) were settled
   by the definitions above, year disagreements (2) by Crossref.
4. **Metadata check by script.** 638 links were opened and every entry's title, authors, year, venue, licences and
   repository status compared with Crossref, arXiv, DataCite, GitHub and Hugging Face. Every mismatch was corrected
   or is explained here: arXiv lists the authors of MnEdgeNet, OCEAN and FEFF10 in another order than the version of
   record, and Lüder's name in transliteration (the entries follow the version of record); the ML4Oxi entry names the
   authors of its own section of a hackathon report; DeepSciReasoner's venue (ICML 2026) is given in its arXiv
   comment; the repository behind ELSIE and XASdb is archived, and the entry says so; seven open copies on OSTI and
   institutional servers have no registry record of their own and sit beside the article's DOI; five Zenodo records
   have newer versions, and the version the paper cites is kept. Four sites refuse or time out on scripted requests
   (Materials Project, X-ray Atlas, the Beijing XASDB and the NADC data record of XAS3Duniversal), so the script
   could not confirm those links.
5. **Review.** The tools that check the catalog and build the README, and the website board built from it, were
   reviewed by Codex, which found that synthetic mixtures of measured spectra were counted as measured; the rule now
   shows such tests as *mixed*. Screenshots of the board were read by a second Claude reader.

6. **Read as a whole, then corrected.** The README and the board were read by Codex and by Opus 5.6 (Claude) as a
   specialist would, against the field's standard. The corrections, each with its reason in the build's
   `gate_fixes.json`:
   - Two measured silica spectra were energy-loss, not X-ray absorption (Radial distribution from XANES, and
     Equivariant diffusion from near-edge spectra to 3D structure); both now show no measured X-ray absorption test.
   - Eleven measured entries named only a simulated score in their reported result. Each now says what the measured
     test showed, and XANESNET's limitations no longer deny its measured errors.
   - The *scored* mark was added: 101 measured tests in 65 entries are scored. Of the 149 methods tested on measured
     spectra, 55 report a score against a reference.
   - Two methods with no readable result were deferred (Dipole-direction message-passing network, XANES_AI). BO-XAS
     was folded into Bayesian tuning of FEFF and FDMNES, its paper, which moved to *Interpret spectra*. XANES to
     EXAFS with DeepONets moved to *Analyze data*, beside the other truncated-spectrum work.
   - Coverage fixes: ELSIE's library is "many elements, K-edges", not its eight test elements. The XANESNET
     training sets are mixed, with 22 measured Fe spectra. LISA's edges were read from its XDI headers.
   - Used-by fixes: Larch, CASTEP and FEFF10 now list the entries that name them. NWChem and VASP have their method
     papers. EvAX is named on EA-EXAFS, and PyXAS is linked from the paper it ships.
   - Curator's notes were rewritten in the reader's terms; abstract-only rows are marked in the README, and a list
     of terms was added.
   The list then holds 308 entries: 199 on the full text, 78 on the abstract only, 31 on a repository with no paper;
   62 works are deferred and 6 folded into another entry.

Validation: `python3 scripts/catalog.py render`; `python3 scripts/catalog.py check` (308 resources);
`python3 -m unittest discover -s tests -v`; `git diff --check`.
