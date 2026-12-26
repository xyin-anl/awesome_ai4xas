# Curation protocol

This file records how the catalog was built and checked, the scope rulings made on the way, and every later pass.
The catalog itself is [`data/resources.json`](data/resources.json); the README tables are generated from it.

## How an entry is checked

1. **Read from the source.** A reader opens the paper (full text where it can be reached, else the abstract), the
   repository and the data record, and fills the fields: task, inputs and target, method, training data and its
   origin, one evaluation record per test set (technique, origin, absorbing element and edge, size, split, metric,
   result and the table, figure or section it comes from), the reported result, limitations, links and licences.
   `source_access` records whether the entry rests on the full text, the abstract only or the repository only.
2. **Read again, blind.** A second reader of another model family (Codex, OpenAI) is given each entry's name, title,
   links and the source text the first reader fetched, never the first reading itself, and fills the same fields. The two readings are compared field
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
  elements and edges are those of the measured test sets, never the entry's own coverage. The label is the closest
  to measured data among the test sets: *measured*, else *mixed*, else *simulated only* (simulated spectra with added
  noise or broadening included), else *not stated*.
- **Scored** marks a measured X-ray absorption test whose source reports, for the method's output on measured
  spectra, a numerical error or agreement statistic, paired values of the method and a named reference, or right and
  wrong answers against a named reference. The reference can be a known property, another measurement or technique, a
  conventional analysis such as a standard EXAFS fit, the measured spectrum itself for a model that predicts spectra
  without being fitted to it, or the full scan for a method that measures less. Agreement by eye or in words, an
  application with no independent answer, self-consistency (before against after, neighbouring slices, robustness to
  added noise), the residual of fitting the very spectrum being judged, a fitted value with its uncertainty alone, and
  time or points saved alone are *not scored*. The number behind the mark is one the source reports, in its text, a
  table or a plot that names the statistic (the result then says *read from a plot*), not one computed for this list.
  Each test carries its own mark in `evaluations[].scored`, set by hand; the entry's label is computed from the marks,
  so a scored Ni test does not make an unscored Fe test of the same entry scored, and an unscored entry read from its
  abstract alone shows *no score in the abstract*.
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
- **The group's own work** (`group_work`, naming the group members among the authors exactly as written there) is
  featured under "From our group" in the README and at the top of the board, with its paper, code, model and data
  where public. It is read and checked on the same rules as every other entry: its facts are the source's.

## Scope

A resource is in scope when machine learning or AI predicts, reads, analyses or plans the measurement of an X-ray
absorption spectrum, and the work reports an evaluation; the datasets, databases and codes such work is built on are
in scope with it. That covers XANES and NEXAFS, EXAFS, K, L and M edges, hard and soft X-rays, HERFD-XAS and XMCD.
Learned models, Bayesian inference and optimization, Gaussian processes, evolutionary and other global search, sparse
regression and unsupervised learning all count; plain least-squares fitting and reverse Monte Carlo without a learned
or Bayesian component do not. Learned interatomic potentials and structure generators are in when their structures
are checked against measured XAS through spectra computed with a conventional code; they are tagged *learned potential*.

The catalog records each resource's relationship to XAS:

- **Direct XAS**: the work trains on, predicts or analyses X-ray absorption spectra.
- **Multimodal with XAS**: the work also covers X-ray emission (XES), resonant inelastic scattering (RIXS),
  electron energy-loss (EELS), photoemission (XPS) or diffraction, and evaluates on XAS.
- **Supporting**: a simulation code or database that a listed work names and uses (FEFF, FDMNES, OCEAN, Larch and
  the like); it is not itself an AI method.

Out of scope, as the plan for the list set it: single-system applications of standard PCA, linear-combination
fitting or off-the-shelf regression that bring no new method, tool or dataset, and ab initio XAS without a learned
component. Simulation codes enter as supporting when a listed work uses them, and XES, RIXS, EELS and XPS work enters
when it also evaluates XAS, marked multimodal. Repositories with no evaluation and
talks with no paper are held in `data/deferred.json` and rechecked every week. Each boundary
call is logged below.

Seven categories: **Predict spectra** (structure or another description of the material → spectrum), **Interpret spectra** (spectrum → coordination, oxidation
state, distances, structure; ML-assisted fitting), **Analyze data** (denoising, unmixing, clustering, XANES imaging,
operando series), **Plan experiments** (adaptive sampling, closed loops, beamline agents), **Datasets**,
**Software** and **Reviews**. Imaging, time-resolved work, operando studies and agents are tags, since they cut
across tasks.

Reported results are the authors' own and **not directly comparable**: absorbing elements, edges, simulation codes,
noise, splits and metrics differ from paper to paper. The list never ranks entries by reported accuracy.

## Scope rulings

The boundary calls made while reading the candidates of the 25 Dec 2026 build, logged as the plan for the list
asks.

- **Bayesian and evolutionary fitting** (25 Dec 2026). Bayesian inference, Bayesian optimization, Gaussian
  processes and evolutionary or other global-search fitting of XAS were taken in, as data-driven fitting (*Interpret
  spectra*, or *Plan experiments* when they choose measurements). Plain least-squares fitting and reverse Monte Carlo
  without a learned or Bayesian component were left out, as was an exhaustive grid of least-squares fits.
- **Sparse regression and compressed sensing** were taken in on the same call, and automated least-squares fitting
  with nothing learned was left out. Unsupervised learning (self-organizing maps, t-SNE, clustering) was taken in
  where it was evaluated. Sparse and low-rank imaging was taken in where the recovery of spectra or chemical states
  was tested, and left out where image quality alone was.
- **A repository with an evaluation but no paper** was taken in, with `source_access: repository_only` and a note; a
  repository with no evaluation was deferred, as the plan sets.
- **One code base behind several papers**: each paper kept its own entry and links the shared code; a code base got a
  software entry of its own where it has its own release or documentation.
- **A repository that extends a listed work's code on the same data** was left out; it brings no new method or
  dataset.
- **A dataset** was taken in without a listed work that uses it, and with no licence stated (the entry says so);
  supporting simulation codes, as the plan sets, came in with a listed work that uses them.
- **The maintainers' own work** enters once it is public, on the same rules as anyone else's, and is featured under
  "From our group" (step 9).
- **Learned interatomic potentials and structure generators** (25 Dec 2026) were taken in, under *Predict spectra*
  with the tag *learned potential*, where their structures are checked against measured XAS through spectra from a
  conventional code; the spectra themselves are not learned. A potential that supplies structures for computed
  spectra alone was left out.
- **A method whose result could not be read** (the publisher refuses automated access and the abstract reports the
  method alone), or whose authors call their single comparison diagnostic before the paper appears, was deferred and
  is rechecked weekly.
- **Energy-loss spectra were not counted as X-ray absorption tests**, also where a paper frames its spectra as
  "ELNES/XANES" (the plan counts EELS work when it also evaluates XAS): a measured spectrum that the source or the
  group's own later work names as ELNES was recorded as EELS, and one whose technique the source does not name as
  `other`.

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
   (a test set, a web app or a repository of a listed paper).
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
   specialist would, against the field's standard. The corrections:
   - Two measured silica tests were not X-ray absorption: the spectrum in Radial distribution from XANES is an
     energy-loss (ELNES) spectrum, and Equivariant diffusion from near-edge spectra to 3D structure does not name the
     technique of its measured spectrum; both now show no measured X-ray absorption test.
   - Eleven measured entries named only a simulated score in their reported result. Each now says what the measured
     test showed, and XANESNET's limitations no longer deny its measured errors.
   - The *scored* mark was added to every measured X-ray absorption test (rule under [Rules a reader can rely on](#rules-a-reader-can-rely-on)).
   - Three methods with no result of their own that could be read were deferred (Dipole-direction message-passing
     network, XANES_AI, Analytical relations between XANES descriptors and structure). BO-XAS
     was folded into Bayesian tuning of FEFF and FDMNES, its paper, which moved to *Interpret spectra*. XANES to
     EXAFS with DeepONets moved to *Analyze data*, beside the other truncated-spectrum work.
   - Coverage fixes: ELSIE's library is "many elements, K-edges", not its eight test elements. The XANESNET
     training sets are mixed, with 22 measured Fe spectra. LISA's edges were read from its XDI headers.
   - Used-by fixes: Larch, CASTEP and FEFF10 now list the entries that name them. NWChem and VASP have their method
     papers. EvAX is named on EA-EXAFS, and PyXAS is linked from the paper it ships.
   - Curator's notes were rewritten in the reader's terms; abstract-only rows are marked in the README, and a list
     of terms was added.
7. **Read again, then checked at the source.** A second read of the corrected list by the same two readers found the
   *scored* mark unevenly applied. The rule was sharpened to its present wording, and the 60 tests and facts they
   questioned were reread at the source by three further Claude readers, each quoting the passage that decides it:
   - Nine tests lost the mark: internal consistency of image alignment (CANet and its protocol), a robustness check,
     the fit residual of the spectrum judged, an error computed for this list (XanesGeoNN), and agreement in words or
     by eye alone (EXAFS Neo on Tc, an oxidation shift, a comparison of simulation codes).
   - Sixteen tests gained it, as their sources give paired values or right answers against a reference, in a table, the
     supplement, a labelled plot or the authors' repository: among them NN-XANES for PdAu, NN-EXAFS for bimetallic
     particles, the Ru descriptors, bridged Cu distances, the Ni cathode mixture, XASDAML's Cu foil, DeepFit, the Pt
     foil fitted by reinforcement learning, two beam-time series, MnEdgeNet's five absorption spectra and exciting on
     CaO.
   - The results of 40 entries were rewritten to print the numbers behind each mark, with the reference named, and
     say *read from a plot* where so; among them XASpector's, whose measured baseline is the element's average
     measured spectrum. One caption value that disagrees with its own figure (31 mÅ, deep EXAFS) is no longer quoted.
   - Fingerprint spectra of carbon materials (Part I) is out: its learned potential only supplies structures for
     computed spectra. ChemGraph-XANES's measured anatase check was dropped as a check of the calculation, not of the
     agent, and a review's comparison stated in words but not shown was dropped.
   - Edges were set where the source fixes them (Fe K for tensor completion and MANTiS's ceramics, Mg K for FEFF10's
     MgO, Pd K for the ESRF Pd set), the ML-EXAFS preprint and the ONNE study are cross-linked, and two rows marked
     abstract only were in fact read in full.
   The list then holds 306 entries: 201 on the full text, 74 on the abstract, 31 on a repository with no paper; 63
   works are deferred, 210 ruled out and 6 folded into another entry. 108 measured tests in 73 entries are scored; of
   the 148 methods tested on measured spectra, 62 report a score against a reference, 55 report none, and for 31 only
   the abstract could be read.
8. **Read by a fresh reader, then corrected.** A Claude reader that had made none of the list checked it against its
   sources and the board in use, and found nothing that changes what the list claims. Its corrections:
   - The README names every entry with members of the maintainers' group among its authors. The knowledge-injected
     Bayesian optimization paper, added to Start here in step 7, was taken back out (superseded by step 9).
   - The NSLS-II scan classifier no longer lists absorbers: the paper names none, and the 36 elements had been
     inferred from scan energies, some of which sit near two possible edges.
   - Oxide-state recognition from XAFS is deferred: the only account of its tests is a later review by other authors.
   - Sources that scripts had not reached were read where an open copy allowed: the organophosphorus classification
     paper in full (accuracies of 78 to 100% on calculated spectra); the two nano-XANES imaging papers in the first
     author's dissertation and the authors' score files, now scored against a fit restricted to the phases known to be
     present; the supplements of DeepFit and of the V and Cr fingerprint library; the Materials Project validation,
     whose 13 references the paper calls X-ray absorption spectra, now scored by its Pearson correlation; and CP2K's
     Table I, whose X-ray absorption rows are now scored by their own differences rather than by a mean that pools
     energy-loss rows. ChemRxiv and the Nature journals refused automated access, so thirteen of the fourteen entries with
     such a copy still rest on the abstract, with a supplement, dissertation or repository named where one was read.
   - VASP's and NWChem's venues, a title's lost subscript, one entry's edge notation and the remaining curation history
     in reader-facing text were corrected.
   - The metadata script was run again on the final catalog (305 entries, 637 links); the only new flags are the
     software titles of VASP and NWChem, which differ from their method papers' titles.
   The list then holds 305 entries: 202 on the full text, 72 on the abstract, 31 on a repository with no paper; 64
   works are deferred, 210 ruled out and 6 folded into another entry. 111 measured tests in 76 entries are scored; of
   the 147 methods tested on measured spectra, 64 report a score against a reference, 55 report none, and for 28 only
   the abstract could be read.
9. **The group's work featured, Start here removed (25 Dec 2026).** At the maintainers' request the group's own work
   is featured: three entries are marked in `group_work` and shown under "From our group" at the top of the README
   and the board (XASpector; FeffDB; knowledge-injected Bayesian optimization, run live at the APS). The Start here
   picks, the README's guide to reading "tested on" (its rules are above) and its scope section (now "Scope" above)
   were removed as unnecessary. The maintainers then edited the README themselves: the counts line, the key to the
   labels and the group-member lines went, and the two earlier works by Nina Andrejevic (spectral indicators of
   topology, the 2021 scattering-and-spectroscopy review) stay in their categories only. Public code found while
   doing this is now linked: autobl's sampling and analysis examples covering the four materials of the Bayesian
   optimization paper and the later adaptive-xanes package (neither states a licence), and the topology paper's
   repository with its two saved classifiers (MIT), whose README cites the paper. XASpector's result now says that
   its 19 to 22% EXAFS gain needs the scattering paths (Table 1) and names the model behind the measured XANES result.
   A fresh reader then found the third part of the computational XAS course on nodeology.ai missing; it is added
   under Reviews (306 entries). The XANESNN tutorial notebook (Andrejevic) is deferred:
   its evaluation cell is empty and no paper was found.
10. **Both readings completed for every entry (25 Dec 2026).** A check of each entry's two readings found three gaps:
   the course had no second reading; five entries had a second reading of the abstract alone where the first had the
   full text; and 25 had a first reading of the abstract or the repository alone where an open full text might exist.
   The second reader was given the fetched texts of the six and read them; the first reader looked for an open full
   text of the 25 and found one for ten, which were reread and corrected. The other 15 still rest on what their
   entries say: their publishers' pages refuse scripted access or no open copy exists. The second reader then checked
   every changed scored mark blind from the same texts. Changes: the ZnCl₂ graph network's measured test is scored
   (Supporting Information Table S2: RMSE 0.057 to 0.068 against the measured spectra); the vanadium oxybarometer's
   leave-one-out error on 28 measured glasses is 0.87 log units (0.33 is the model's own error), with the natural
   glasses and microprobe standards as separate tests; the five measured tests of the first-shell EXAFS networks are
   scored (network values read from a plot against standard fits) and each network learned from 30,000 spectra; the
   1999 principal component analysis of EXAFS is at the U L3 edge and scored; the nanoparticle benchmark is simulated
   only and names no absorber; the coordination-number work first appeared in April 2025; the 1997 principal component
   analysis has no simulated test; pyXAS, amorphous silicon, iron redox by lasso and pymatgen have fuller records.
   pyXAS's clustered regions are not scored: both sets of fractions come from the same reference fit.

Validation: `python3 scripts/catalog.py render`; `python3 scripts/catalog.py check` (306 resources);
`python3 -m unittest discover -s tests -v`; `git diff --check`.

## Weekly refreshes

Each refresh searches for work that appeared since the list's last update, rechecks the deferred works, rereads the
entries verified longest ago and checks every link. Each run is recorded here with its elapsed time.

### 25 December 2026

1. **Search.** Work dated from 15 December 2026 on, ten days before the last update to allow for indexing delays,
   was sought on arXiv (the 150 newest records for each of XANES, EXAFS, NEXAFS, XAFS, "X-ray absorption", HERFD,
   XMCD and "core-level spectroscopy"), Crossref with ChemRxiv (nine queries pairing machine learning, neural
   networks, deep learning, Bayesian or data-driven analysis with X-ray absorption terms, by record creation date),
   GitHub (repositories created since 15 December for nine terms), Hugging Face (models, datasets and spaces for six
   terms) and Zenodo (eight terms, the 50 newest records each). OpenAlex refused every request, its daily allowance
   being spent, so Semantic Scholar took its place for the keyword search and for the works citing the reviews and
   group entries. It answered seven of eight keyword queries ("machine learning X-ray absorption" was refused for rate
   on every try) and gave the citing works of 31 of the 32 reviews and group entries that have a DOI or arXiv
   identifier (those of the International Tables chapter on Bayesian techniques were refused): 18 citing records
   since 15 December, none on X-ray absorption and machine learning. Of 1,094 distinct records, 5 were already known;
   the others were screened by title and abstract, and the eight that could be in scope were read at the source.
2. **Added.** The 93 measured SSRF spectra released as an optional pack with the NovaXAFS desktop app (Datasets),
   read from the pack's own index and data terms: edges, measurement conditions and sample identities are not stated,
   and the terms allow no further redistribution.
3. **Deferred.** X-Tributary, a desktop XAFS analysis app with an optional machine-learning check of scan quality:
   the trained model is not released and no evaluation is reported.
4. **Ruled out.** The NovaXAFS app itself and XAFS-Go (processing and fitting with nothing learned; the only AI
   NovaXAFS mentions is the user's own chat assistant); non-negative matrix factorization of W L3 RIXS maps in
   WO3-x films (the method acts on RIXS, and X-ray absorption only supplies the valences it is compared with);
   optical constants from resonant soft X-ray scattering with a fitted basis (least-squares fitting of scattering
   data); a ligand-field criterion for single-atom catalysts (the machine learning screens sites, and EXAFS only
   supports one structure); dense-plasma screening models discriminated by X-ray absorption (only the title and a
   Crossref record with no abstract could be read, and neither names a learned or Bayesian method; to be reopened if
   its abstract shows one); a restricted Zenodo record of Mn L-edge NEXAFS reference spectra (no public files);
   Larixite, a structure package for X-ray absorption inputs that no listed work uses; reverse Monte Carlo examples
   for SnSe EXAFS; and a teaching course and language-model repositories that only borrow X-ray absorption words.
5. **Deferred works rechecked.** None of the 65 changed since its deferral: no repository was pushed to, no arXiv
   record gained a version or a journal reference, and the three publisher copies tried again still refuse scripted
   access.
6. **Entries reread.** All 306 entries were read from their sources, read again blind and verified on 25 December
   2026, earlier the same day, and no source contradicted any of them this week, so no entry was reread; from the
   next refresh on, the 30 entries verified longest ago are reread. The metadata script compared every entry with
   Crossref, arXiv, DataCite, GitHub and Hugging Face again and opened all 647 links with a fresh cache; the only new
   flags were links added after the build's metadata check (open copies on OSTI, the course's third part, an English
   translation on ChinaXiv whose author order differs from the version of record), each opened and confirmed by
   hand, and the RefXAS database address, whose host name did not resolve on the evening of 25 December. RefXAS is
   left unchanged until next week's check shows whether the address is gone.
7. **Second reading.** Codex (OpenAI) and Opus 5.6 (Claude) read the fetched source texts of the eight candidates
   blind, in two parts. All three readings agreed on four (WO3-x RIXS, the scattering basis, the ligand-field
   criterion and XAFS-Go, all ruled out). Four disagreements were settled at the source. X-Tributary: Codex would
   list it from a code comment giving a cross-validated F1 of 0.10 on 13 positive cases for one stage of the
   quality check; its work plan states that accuracy cannot be checked without labels, the comment explains why
   that stage's output is hidden, and the model is not released, so it stays deferred, with the comment quoted. Dense-plasma screening: both second readers would
   defer it as unreadable; nothing readable places it in scope (above), so it is ruled out with a note to reopen it.
   The NovaXAFS app: Codex would defer it as chat-assisted processing with no evaluation; its README configures the
   user's own chat assistant and the app ships no learned component, so it is ruled out, as Opus 5.6 read it.
   The SSRF pack, which Codex singled out in the first part and read in the second: both second readers found it in
   scope by the dataset ruling (a dataset enters without a listed work that uses it); the first reading had leaned to
   deferring it for its unlabelled samples, and it was taken in with those limits stated.
8. **Elapsed time.** About 85 minutes.

Validation: `python3 scripts/catalog.py render`; `python3 scripts/catalog.py check` (307 resources);
`python3 -m unittest discover -s tests -v`; `git diff --check`.
