#!/usr/bin/env python3
"""Check the resource catalog and render the generated parts of the README.

  python3 scripts/catalog.py check    # schema, catalog rules, and README against data/resources.json
  python3 scripts/catalog.py render   # rewrite the generated README blocks and the "Last update" line
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = REPO_ROOT / "data" / "resources.json"
SCHEMA_PATH = REPO_ROOT / "data" / "resources.schema.json"
README_PATH = REPO_ROOT / "README.md"

CATEGORIES = {
    "predict": "Predict spectra",
    "read": "Interpret spectra",
    "analyze": "Analyze data",
    "plan": "Plan experiments",
    "dataset": "Datasets",
    "software": "Software",
    "review": "Reviews",
}
METHOD_CATEGORIES = ("predict", "read", "analyze", "plan")
# Words of the curation workflow that must not reach a reader. "The scan" of a beamline, a "brief review" and a
# "wave packet" are ordinary uses, so those words count only where they refer to the workflow.
WORKFLOW_RE = re.compile(
    r"(?<!wave )(?<!wave-)\bpackets?\b|\b(?:first|second) reader\b|\bdeputy\b"
    r"|\b(?:the|this|our|my) brief\b(?! \w)|\bbrief (?:says|asks|names)\b"
    r"|\b(?:our|first|quick|literature) scan\b|\bscan(?:'s)? (?:records?|recorded|listed|says|said|gave|named|missed)\b",
    re.IGNORECASE,
)
LAST_UPDATE_RE = re.compile(r"^(\*\*Last update:\*\* )\d{4}-\d{2}-\d{2}(\.)", re.MULTILINE)


class CatalogError(ValueError):
    """The catalog or README cannot be processed at all."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CatalogError(f"cannot read {path.name}: {exc}") from exc


# What was tested on what. A website built from this catalog must use the same functions.

MEASURED = ("measured",)
MIXED = ("mixed",)  # a test set combining measured spectra with synthetic ones: shown as such, never as measured
SIMULATED = ("simulated", "perturbed_simulation")

_SYMBOL = r"[A-Z][a-z]?"
_AND = r"(?:\s*,\s*and\s+|\s*[,/]\s*|\s+and\s+)"
_SHELL = r"(?:L2,3|L[123]|L|M2,3|M4,5|M[1-5])"
_SYMBOLS = rf"{_SYMBOL}(?:{_AND}{_SYMBOL})*"
_GROUP = rf"({_SYMBOLS})\s+(K|{_SHELL}(?:{_AND}{_SHELL})*)"
_GROUPS_RE = re.compile(rf"{_GROUP}(?:(?:\s*;\s*|{_AND}){_GROUP})*")
_GROUP_RE = re.compile(rf"{_GROUP}(?=\s*(?:[;,/]|and\s|$))")
_EDGE_FIRST_RE = re.compile(rf"(K|{_SHELL}) of ({_SYMBOLS})")
_SYMBOLS_RE = re.compile(_SYMBOLS)
_ELEMENTS = frozenset(load_json(SCHEMA_PATH)["$defs"]["element"]["enum"])


def parse_absorber_edge(text: str | None) -> list[tuple[str, str | None]]:
    """Absorber-edge pairs named by an evaluation's `absorber_edge`, such as "Mn, Co K; W L3".

    Remarks in parentheses are ignored. A symbol without an edge gives (symbol, None). Anything that is not wholly a
    list of pairs ("several K", "3d metals K") gives [], so no pair is ever guessed.
    """
    bare = " ".join(re.sub(r"\([^)]*\)", " ", text or "").split())
    if _GROUPS_RE.fullmatch(bare):
        groups = _GROUP_RE.findall(bare)
    elif match := _EDGE_FIRST_RE.fullmatch(bare):
        groups = [(match[2], match[1])]
    elif _SYMBOLS_RE.fullmatch(bare) and bare != "K":  # "K" alone is the edge, not potassium
        groups = [(bare, None)]
    else:
        return []
    pairs = [
        (symbol, edge)
        for symbols, edges in groups
        for symbol in re.findall(_SYMBOL, re.sub(r"\band\b", ",", symbols))
        for edge in (re.findall(rf"K|{_SHELL}", edges) if edges else [None])
    ]
    if any(symbol not in _ELEMENTS for symbol, _ in pairs):
        return []
    return list(dict.fromkeys(pairs))


def _xas_evaluations(resource: dict[str, Any], origins: tuple[str, ...]) -> list[dict[str, Any]]:
    return [test for test in resource["evaluations"] if test["technique"] == "XAS" and test["origin"] in origins]


def tested_on(resource: dict[str, Any]) -> str:
    """Counts X-ray absorption tests only: a measured energy-loss spectrum is not a test on measured XAS.

    "mixed" is an entry whose closest test to measured data mixes measured and synthetic spectra (synthetic mixtures of
    measured references, say): it is not shown as measured.
    """
    if _xas_evaluations(resource, MEASURED):
        return "measured"
    if _xas_evaluations(resource, MIXED):
        return "mixed"
    if _xas_evaluations(resource, SIMULATED):
        return "simulated only"
    return "not stated"


def measured_on(resource: dict[str, Any]) -> list[tuple[str, str | None]]:
    """Absorber-edge pairs of the measured X-ray absorption tests, and of nothing else (not of mixed tests).

    Never filled in from the entry's own `absorber_edges`: a model trained on Fe and Ni but measured on Ni only is
    measured on Ni only. The edge is None where the source names the element but not the edge.
    """
    return _pairs(_xas_evaluations(resource, MEASURED))


def scored_on(resource: dict[str, Any]) -> list[tuple[str, str | None]]:
    """Absorber-edge pairs of the measured X-ray absorption tests that are scored against a reference.

    A scored Ni test does not make an unscored Fe test of the same entry scored.
    """
    return _pairs([test for test in _xas_evaluations(resource, MEASURED) if test["scored"]])


def is_scored(resource: dict[str, Any]) -> bool:
    return any(test["scored"] for test in _xas_evaluations(resource, MEASURED))


def _pairs(tests: list[dict[str, Any]]) -> list[tuple[str, str | None]]:
    pairs = dict.fromkeys(pair for test in tests for pair in parse_absorber_edge(test["absorber_edge"]))
    with_edge = {symbol for symbol, edge in pairs if edge}
    return [pair for pair in pairs if pair[1] or pair[0] not in with_edge]


JOINT_EDGES = (("L2", "L3", "L2,3"), ("M2", "M3", "M2,3"), ("M4", "M5", "M4,5"))


def format_edges(pairs: list[tuple[str, str | None]]) -> str:
    """Absorber-edge pairs grouped by edge, in the field's wording: "Ti, Fe K-edges; Pt L3-edge; Sm M4,5-edge".

    An element with both L2 and L3 (M2 and M3, M4 and M5) is shown once at L2,3 (M2,3, M4,5). Pairs without an edge
    come last.
    """
    edges: dict[str, list[str | None]] = {}
    for symbol, edge in pairs:
        edges.setdefault(symbol, [])
        if edge not in edges[symbol]:
            edges[symbol].append(edge)
    for symbol, found in edges.items():
        for a, b, both in JOINT_EDGES:
            if a in found and b in found and both not in found:
                found[found.index(a)] = both
            if both in found:  # the joint edge covers each of its parts
                found[:] = [edge for edge in found if edge not in (a, b)]
        for family in ("L", "M"):  # a bare "L" is covered by any named L edge of the same element
            if family in found and any(edge and edge != family and edge.startswith(family) for edge in found):
                found.remove(family)
        if len(found) > 1 and None in found:
            found.remove(None)
    by_edge: dict[str | None, list[str]] = {}
    for symbol, found in edges.items():
        for edge in found:
            by_edge.setdefault(edge, []).append(symbol)
    parts = [
        f"{', '.join(symbols)} {edge}-edge{'s' if len(symbols) > 1 else ''}"
        for edge, symbols in by_edge.items() if edge
    ]
    if None in by_edge:
        parts.append(f"{', '.join(by_edge[None])} (edge not stated)")
    return "; ".join(parts)


def tested_on_label(resource: dict[str, Any]) -> str:
    """The "Tested on" text: `measured (Fe, Ni K-edges), scored`, `mixed (Cu K-edge)`, `simulated only` or `not stated`.

    A measured entry says whether a measured test was scored against a reference: `scored`, `not scored`,
    `scored on Ni K-edge` when only some of its measured absorbers were, or `no score in the abstract` when only the
    abstract could be read, which cannot show that the paper has no score.
    """
    kind = tested_on(resource)
    if kind not in ("measured", "mixed"):
        return kind
    tests = _xas_evaluations(resource, MEASURED if kind == "measured" else MIXED)
    pairs = measured_on(resource) if kind == "measured" else list(
        dict.fromkeys(pair for test in tests for pair in parse_absorber_edge(test["absorber_edge"])))
    named = format_edges([pair for pair in pairs if pair[1]])
    parts = [named] if named else []
    # A test whose absorber is not given as full pairs is shown in the catalog's own words.
    for test in tests:
        text = test["absorber_edge"]
        found = parse_absorber_edge(text)
        if text and text != "not_stated" and (not found or any(edge is None for _, edge in found)):
            while re.search(r"\([^()]*\)", text):  # innermost first: "Fe (a (b))" -> "Fe (a, b)" -> "Fe, a, b"
                text = re.sub(r"\s*\(([^()]*)\)", r", \1", text)
            parts.append(text)
    label = f"{kind} ({'; '.join(dict.fromkeys(parts)) or 'absorber not stated'})"
    if kind != "measured":
        return label
    if not is_scored(resource):
        return f"{label}, no score in the abstract" if resource["source_access"] == "abstract_only" else f"{label}, not scored"
    scored = scored_on(resource)
    some = scored and not set(pairs) <= set(scored)
    return f"{label}, scored on {format_edges(scored)}" if some else f"{label}, scored"


def has_code(resource: dict[str, Any]) -> bool:
    return any(link["role"] == "code" for link in resource["artifact_links"])


def mentions_symbol(text: str, symbol: str) -> bool:
    """Whole-symbol, case-sensitive match: "Co" is in "Co K" and "Ni, Co", never in "Cr", "Cu", "Cobalt" or "LiCoO2"."""
    return re.search(rf"(?<![A-Za-z]){re.escape(symbol)}(?![A-Za-z])", text) is not None


# Checks


def schema_errors(value: Any, schema: dict[str, Any], root: dict[str, Any], path: str = "") -> list[str]:
    """Validate against the JSON Schema keywords that resources.schema.json uses; any other keyword is an error."""
    known = {"$schema", "$id", "$defs", "$ref", "title", "description", "type", "const", "enum", "pattern", "minLength"}
    known |= {"required", "properties", "additionalProperties", "items", "minItems", "uniqueItems", "anyOf", "allOf"}
    known |= {"if", "then"}
    if unknown := set(schema) - known:
        raise CatalogError(f"schema keywords not supported by the checker: {sorted(unknown)}")
    if "$ref" in schema:
        return schema_errors(value, root["$defs"][schema["$ref"].removeprefix("#/$defs/")], root, path)

    where = path or "catalog"
    if "const" in schema and value != schema["const"]:
        return [f"{where} must be {schema['const']!r}"]
    if "enum" in schema and value not in schema["enum"]:
        allowed = ", ".join(map(str, schema["enum"])) if len(schema["enum"]) <= 20 else "a real element symbol"
        return [f"{where} is {json.dumps(value, ensure_ascii=False)}; allowed: {allowed}"]
    if "anyOf" in schema:
        options = [schema_errors(value, option, root, path) for option in schema["anyOf"]]
        return [] if any(not errors for errors in options) else options[-1]
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        actual = {dict: "object", list: "array", str: "string", bool: "boolean", type(None): "null"}
        if actual.get(type(value), "number") not in types:
            return [f"{where} must be {' or '.join(types)}, found {actual.get(type(value), 'number')}"]

    errors: list[str] = []
    if isinstance(value, str):
        if len(value.strip()) < schema.get("minLength", 0):
            errors.append(f"{where} must not be empty")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{where} is {value!r}; it must match {schema['pattern']}")
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{where} must not be empty")
        if schema.get("uniqueItems") and len({json.dumps(item, sort_keys=True) for item in value}) < len(value):
            errors.append(f"{where} repeats an item")
        for index, item in enumerate(value):
            errors += schema_errors(item, schema.get("items", {}), root, f"{path}[{index}]")
    elif isinstance(value, dict):
        properties = schema.get("properties", {})
        errors += [f"{where} has no `{key}`" for key in schema.get("required", []) if key not in value]
        if schema.get("additionalProperties") is False:
            errors += [f"{where} has an unknown field `{key}`" for key in value if key not in properties]
        for key, subschema in properties.items():
            if key in value:
                errors += schema_errors(value[key], subschema, root, f"{path}.{key}" if path else key)
    for rule in schema.get("allOf", []):
        if not schema_errors(value, rule["if"], root):
            errors += schema_errors(value, rule["then"], root, path)
    return errors


def paper_key(url: str) -> str | None:
    """The DOI or arXiv id in a link, in one form for every way of writing it."""
    url = unquote(url).lower()
    arxiv = re.search(r"arxiv\.org/(?:abs|pdf|html)/((?:[a-z.-]+/)?[\d.]+\d)", url) or re.search(
        r"10\.48550/arxiv\.((?:[a-z.-]+/)?[\d.]+\d)", url
    )
    if arxiv:
        return f"arXiv:{arxiv[1]}"
    doi = re.search(r"10\.\d{4,9}/[^\s?#]+", url)
    if not doi:
        return None
    key = re.sub(r"/(?:full|pdf|abstract|meta|epdf|full\.html)$", "", doi[0].rstrip("./"))
    if key.startswith("10.26434/"):  # ChemRxiv gives each version its own DOI
        key = re.sub(r"[.-]v\d+$", "", key)
    return f"doi:{key}"


def check_catalog(catalog: dict[str, Any]) -> list[str]:
    """Every failure as one line naming the entry and the rule it breaks."""
    schema = load_json(SCHEMA_PATH)
    if not isinstance(catalog, dict) or not isinstance(catalog.get("resources"), list):
        return ["the catalog must be an object with a `resources` array"]
    errors = schema_errors({**catalog, "resources": [None]}, schema, schema)
    errors = [error for error in errors if not error.startswith("resources[0]")]
    if not catalog["resources"]:
        errors.append("resources must not be empty")
    updated = _parse_date(catalog.get("last_updated"))
    if updated is None:
        errors.append("last_updated must be a real date")

    ids = Counter(item.get("id") for item in catalog["resources"] if isinstance(item, dict))
    errors += [f"{key}: id is used by {count} entries; ids are unique" for key, count in ids.items() if count > 1]

    owners: dict[str, str] = {}
    for index, item in enumerate(catalog["resources"]):
        name = item.get("id") if isinstance(item, dict) and item.get("id") else f"resources[{index}]"
        shape = schema_errors(item, schema["$defs"]["resource"], schema)
        errors += [f"{name}: {error}" for error in shape]
        if not isinstance(item, dict):
            continue
        errors += [f"{name}: {error}" for error in _rule_errors(item, updated, set(ids))]
        for key in {paper_key(url) for url in _urls(item, "paper_links")} - {None}:
            if owners.setdefault(key, name) != name:
                errors.append(f"{name}: links the same paper as {owners[key]} ({key}); one paper has one entry")
    return errors


def _rule_errors(item: dict[str, Any], updated: date | None, ids: set[str]) -> list[str]:
    errors = []
    category = item.get("category")
    notes = item.get("notes") if isinstance(item.get("notes"), str) else ""
    if category in METHOD_CATEGORIES:
        if not item.get("paper_links") and not (
            item.get("source_access") == "repository_only" and "no paper" in notes.lower()
        ):
            errors.append(
                "a method needs a paper link, or source_access `repository_only` with notes saying no paper was found"
            )
        if not item.get("evaluations"):
            errors.append("a method needs at least one evaluation")
    elif category in ("dataset", "software") and not item.get("artifact_links"):
        errors.append(f"a {category} needs an artifact link")
    for index, test in enumerate(item.get("evaluations") or []):
        measured_xas = test.get("technique") == "XAS" and test.get("origin") == "measured"
        if measured_xas != isinstance(test.get("scored"), bool):
            errors.append(f"evaluations.{index}.scored must be true or false for a measured XAS test and null otherwise")
    for field in ("verified_at", "links_checked_at"):
        day = _parse_date(item.get(field))
        if day is None:
            errors.append(f"{field} must be a real date")
        elif updated and day > updated:
            errors.append(f"{field} {day} is after the catalog's last_updated {updated}")
    for other in item.get("related") or []:
        if other == item.get("id") or other not in ids:
            errors.append(f"related names {other!r}, which is not another entry")
    group = item.get("group_work")
    if isinstance(group, dict):
        authors = item.get("authors") or []
        for member in group.get("members") or []:
            if member not in authors:
                errors.append(f"group_work names {member!r}, who is not among the authors as written")
    if "custom" in (item.get("licenses") or {}).values() and not item.get("artifact_note"):
        errors.append("a `custom` licence needs its terms quoted in artifact_note")
    for path, text in _strings(item):
        if match := WORKFLOW_RE.search(text):
            around = text[max(0, match.start() - 40) : match.end() + 40]
            errors.append(f"{path} uses the curation workflow's own words ({match[0]!r}): ...{around}...")
    return errors


def _strings(value: Any, path: str = "") -> list[tuple[str, str]]:
    if isinstance(value, str):
        return [(path, value)]
    if isinstance(value, dict):
        return [pair for key, item in value.items() for pair in _strings(item, f"{path}.{key}" if path else key)]
    if isinstance(value, list):
        return [pair for index, item in enumerate(value) for pair in _strings(item, f"{path}[{index}]")]
    return []


def _urls(item: dict[str, Any], field: str) -> list[str]:
    links = item.get(field)
    if not isinstance(links, list):
        return []
    return [link["url"] for link in links if isinstance(link, dict) and isinstance(link.get("url"), str)]


def _parse_date(value: Any) -> date | None:
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


# README


def render_blocks(catalog: dict[str, Any]) -> dict[str, str]:
    resources = sorted(
        catalog["resources"], key=lambda item: (item["year"] or "9999", item["name"].casefold(), item["id"])
    )
    method = (
        "Name | Year | Absorber / edge | Inputs → target | Method | Tested on | Reported result† | Paper | Code / data"
    )
    blocks = {name: _table(method, _method_row, resources, name) for name in METHOD_CATEGORIES}
    blocks["dataset"] = _table(
        "Name | Year | Absorber / edge | Content | Size | Origin | Licence | Links", _dataset_row, resources, "dataset"
    )
    blocks["software"] = _table(
        "Name | Year | What it does | Used by | Licence | Links",
        lambda item: _software_row(item, {other["id"]: other["name"] for other in resources}),
        resources,
        "software",
    )
    blocks["review"] = _table("Title | Year | Venue | Covers | Link", _review_row, resources, "review")
    blocks["start-here"] = "\n".join(_start_here_line(item) for item in resources if item["start_here"])
    group = sorted(
        (item for item in resources if item["group_work"]),
        key=lambda item: (-int(item["year"] or 0), list(CATEGORIES).index(item["category"]), item["name"].casefold()),
    )
    blocks["group"] = "\n".join(_group_line(item) for item in group)
    counts = Counter(item["category"] for item in resources)
    blocks["counts"] = f"**{len(resources)} entries:** " + " · ".join(
        f"{label} {counts[name]}" for name, label in CATEGORIES.items()
    )
    return blocks


def render_readme(catalog: dict[str, Any], current: str) -> str:
    if len(LAST_UPDATE_RE.findall(current)) != 1:
        raise CatalogError("README must contain exactly one Last update line")
    rendered = LAST_UPDATE_RE.sub(rf"\g<1>{catalog['last_updated']}\g<2>", current)
    for name, body in render_blocks(catalog).items():
        begin, end = f"<!-- BEGIN GENERATED: {name} -->", f"<!-- END GENERATED: {name} -->"
        if rendered.count(begin) != 1 or rendered.count(end) != 1 or rendered.index(begin) > rendered.index(end):
            raise CatalogError(f"README must contain exactly one {name} block")
        before, rest = rendered.split(begin)
        rendered = f"{before}{begin}\n{body}\n{end}{rest.split(end)[1]}"
    return rendered


def check_readme(catalog: dict[str, Any]) -> list[str]:
    current = README_PATH.read_text(encoding="utf-8")
    rendered = render_readme(catalog, current)
    if rendered == current:
        return []
    diff = difflib.unified_diff(
        current.splitlines(), rendered.splitlines(), "README.md", "README.md as rendered", lineterm="", n=0
    )
    return ["README.md is not what data/resources.json renders to; run `render`:\n" + "\n".join(diff)]


def _table(header: str, row: Any, resources: list[dict[str, Any]], category: str) -> str:
    lines = [f"| {header} |", "|" + "---|" * (header.count("|") + 1)]
    lines += ["| " + " | ".join(row(item)) + " |" for item in resources if item["category"] == category]
    return "\n".join(lines)


def _method_row(item: dict[str, Any]) -> list[str]:
    return [
        f"**{_text(item['name'])}**",
        _text(item["year"]),
        _absorbers(item),
        _text(item["inputs_target"]),
        ("*Learned potential.* " if "learned_potential" in item["tags"] else "") + _text(item["method"]),
        _text(tested_on_label(item)),
        _text(item["reported_result"]),
        _paper(item),
        _links_and_note(item),
    ]


def _paper(item: dict[str, Any]) -> str:
    links = _links(item["paper_links"]) or "no paper found"
    return f"{links} (abstract only)" if item["source_access"] == "abstract_only" else links


def _dataset_row(item: dict[str, Any]) -> list[str]:
    return [
        f"**{_text(item['name'])}**",
        _text(item["year"]),
        _absorbers(item),
        _text(item["task"]),
        _text(item["size"]),
        _text(item["data_origin"].replace("_", " ") if item["data_origin"] else None),
        _text(item["licenses"].get("data")),
        _links(item["paper_links"] + item["artifact_links"]),
    ]


def _software_row(item: dict[str, Any], names: dict[str, str]) -> list[str]:
    return [
        f"**{_text(item['name'])}**",
        _text(item["year"]),
        _text(item["task"]),
        _text(", ".join(names[other] for other in item["related"]) or "—"),
        _text(item["licenses"].get("code")),
        _links(item["paper_links"] + item["artifact_links"]),
    ]


def _review_row(item: dict[str, Any]) -> list[str]:
    return [
        f"**{_text(item['title'])}**",
        _text(item["year"]),
        _text(item["venue"]),
        _text(item["notes"] or item["task"]),
        _links(item["paper_links"]),
    ]


def _start_here_line(item: dict[str, Any]) -> str:
    line = f"- **{_text(item['name'])}** ({_text(item['year'])}, {CATEGORIES[item['category']]}): {_text(item['task'])}"
    line = line.rstrip(".") + "."
    if item["category"] in METHOD_CATEGORIES:
        line += f" Tested on: {_text(tested_on_label(item))}."
    return f"{line} {_links(item['paper_links'] or item['artifact_links'])}"


LINK_ROLES = {"code": "Code", "model": "Model", "data": "Data", "inference": "Inference", "tool": "Tool", "docs": "Docs"}


def _group_line(item: dict[str, Any]) -> str:
    """A featured entry: what it does, what it found, who in the group made it, and every public link by kind."""
    what = item["notes"] if item["category"] == "review" and item["notes"] else item["task"]
    parts = [f"- **{_text(item['name'])}** ({_text(item['year'])}, {CATEGORIES[item['category']]}). {_text(what)}"]
    parts[0] = parts[0].rstrip(".") + "."
    if item["reported_result"]:
        parts.append(_text(item["reported_result"]))
    if item["category"] in METHOD_CATEGORIES:
        parts.append(f"Tested on: {_text(tested_on_label(item))}.")
    group = item["group_work"]
    parts.append(f"Group members: {_text(', '.join(group['members']))}.")
    if group["note"]:
        parts.append(_text(group["note"]))
    links = [f"Paper: {_links(item['paper_links'])}"] if item["paper_links"] else []
    for role, label in LINK_ROLES.items():
        chosen = [link for link in item["artifact_links"] if link["role"] == role]
        if chosen:
            links.append(f"{label}: {_links(chosen)}")
    return " ".join(parts) + (" " + " · ".join(links) if links else "")


def _absorbers(item: dict[str, Any]) -> str:
    """The entry's coverage, grouped by edge: "Ti, Fe K-edges; Pt L3-edge"."""
    named = format_edges([(pair["element"], pair["edge"]) for pair in item["absorber_edges"]])
    parts = [named] if named else []
    if item.get("absorber_note"):
        parts.append(item["absorber_note"])
    return _text("; ".join(parts))


def _text(value: str | None) -> str:
    """Catalog text as a Markdown table cell: one line, with characters Markdown would act on escaped."""
    return re.sub(r"([\\|*~<`$\[\]])", r"\\\1", " ".join((value or "not stated").split()))


def _links(links: list[dict[str, str]]) -> str:
    return ", ".join(
        f"[{_text(link['label'])}]({link['url'].translate({40: '%28', 41: '%29', 124: '%7C'})})" for link in links
    )


def _links_and_note(item: dict[str, Any]) -> str:
    note = _text(item["artifact_note"]) if item["artifact_note"] else ""
    return "; ".join(part for part in (_links(item["artifact_links"]), note) if part) or "none found"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "render"))
    command = parser.parse_args(argv).command
    try:
        catalog = load_json(CATALOG_PATH)
        errors = check_catalog(catalog)
        if command == "render" and not errors:  # a failing catalog must not reach the README
            README_PATH.write_text(render_readme(catalog, README_PATH.read_text(encoding="utf-8")), encoding="utf-8")
            print("Rendered README.md")
        elif command == "check":
            errors += check_readme(catalog)
    except CatalogError as exc:
        print(f"Catalog error: {exc}", file=sys.stderr)
        return 1
    if errors:
        print(f"{len(errors)} catalog failures:", *errors, sep="\n- ", file=sys.stderr)
        return 1
    if command == "check":
        print(f"Catalog and README agree and pass every rule: {len(catalog['resources'])} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
