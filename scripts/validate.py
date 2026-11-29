#!/usr/bin/env python3
"""Validate FAS schemas + examples against the PSMA cross-repo registry.

Gates (a gate that cannot run is a FAILURE, never a skip):
  1. every FAS schema meta-validates (Draft 2020-12) AND every $ref it contains resolves
     against the cross-repo registry (catches dangling refs);
  2. module rule: FAS schemas $ref only FAS and PEAS, never another module;
  3. each examples/*.json validates against FAS.json, and together they cover every family
     of the FAS family enum (by the family key inside `filter`, or by
     inputs.designRequirements.family for a seed), so a deleted example cannot turn this gate
     into "no cases";
  4. PEAS citizenship: each example, as {inputs, filter}, is a valid PEAS document (PEAS carries
     the `filter` branch and pins inputs.designRequirements to FAS);
  5. negative cases: two family keys in one `filter` object (when the module has two or more
     families), an unknown family key, a requirement sub-object for another family (or an
     unknown one), and a `filter` document whose requirements lack a family are all rejected.

    pip install jsonschema referencing
    python3 scripts/validate.py
"""
import copy
import glob
import json
import os
import sys

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PSMA = os.path.dirname(HERE)
REPOS = ("PEAS", "MAS", "CAS", "SAS", "RAS", "CONAS", "CTAS", "AAS", "TDAS", "EMAS", "TMAS", "FAS", "RFAS",
         "TAS", "CIAS", "COAS")
MOD = "FAS"
ID_BASE = "https://psma.com/fas/"
ROOT_ID = ID_BASE + "FAS.json"
DISC = "filter"
PEAS_ID = "https://psma.com/peas/peas.json"


def load_all():
    resources, seen = [], {}
    for repo in REPOS:
        pat = os.path.join(PSMA, repo, "schemas", "**", "*.json")
        for f in glob.glob(pat, recursive=True):
            with open(f) as fh:
                doc = json.load(fh)
            if "$id" in doc:
                if doc["$id"] in seen:
                    raise SystemExit(f"duplicate $id {doc['$id']}: {seen[doc['$id']]} and {f}")
                seen[doc["$id"]] = f
                resources.append((doc["$id"], Resource.from_contents(doc)))
    return Registry().with_resources(resources)


def iter_refs(node):
    """Yield every $ref string anywhere in a schema document (enum/const values skipped)."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "$ref" and isinstance(v, str):
                yield v
            elif k not in ("enum", "const", "examples", "default"):
                yield from iter_refs(v)
    elif isinstance(node, list):
        for item in node:
            yield from iter_refs(item)


def report(label, validator, inst):
    errs = sorted(validator.iter_errors(inst), key=lambda e: list(e.path))
    if errs:
        print(f"\nFAIL {label}:")
        for e in errs[:20]:
            print("   ", list(e.path), "->", e.message[:300])
    else:
        print(f"  OK: {label}")
    return len(errs)


def expect_invalid(label, validator, inst):
    if list(validator.iter_errors(inst)):
        print(f"  OK (rejected): {label}")
        return 0
    print(f"\nFAIL {label}: accepted, must be rejected")
    return 1


def main():
    registry = load_all()
    errors = 0

    # 1 + 2. meta-validate, resolve every $ref, module rule
    schemas = sorted(glob.glob(os.path.join(HERE, "schemas", "**", "*.json"), recursive=True))
    if not schemas:
        print(f"FAIL: no {MOD} schemas found")
        sys.exit(1)
    for f in schemas:
        with open(f) as fh:
            doc = json.load(fh)
        rel = os.path.relpath(f, HERE)
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:  # noqa: BLE001 - reported as a failure
            errors += 1
            print(f"\nMETA-SCHEMA FAIL {rel}: {exc}")
            continue
        resolver = registry.resolver(base_uri=doc.get("$id", ""))
        bad = []
        for ref in sorted(set(iter_refs(doc))):
            try:
                resolver.lookup(ref)
            except Unresolvable as exc:
                bad.append((ref, str(exc)))
            if ref.startswith("https://psma.com/") and ref.split("/")[3] not in ("fas", "peas"):
                bad.append((ref, f"module rule: {MOD} may $ref only {MOD} and PEAS"))
        if bad:
            errors += len(bad)
            print(f"\nBAD $ref in {rel}:")
            for ref, msg in bad:
                print(f"    {ref}  ({msg[:200]})")
        else:
            print(f"  schema OK: {rel}")

    # 3. examples against the root + family coverage
    root = Draft202012Validator(registry.get_or_retrieve(ROOT_ID).value.contents, registry=registry)
    families = set(registry.get_or_retrieve(ID_BASE + "utils.json").value.contents["$defs"]["family"]["enum"])
    examples = sorted(glob.glob(os.path.join(HERE, "examples", "*.json")))
    if not examples:
        errors += 1
        print("\nFAIL: no examples found")
    covered = set()
    loaded = []
    for f in examples:
        with open(f) as fh:
            inst = json.load(fh)
        loaded.append((f, inst))
        errors += report(f"example {os.path.basename(f)}", root, inst)
        covered.update(k for k in inst.get(DISC, {}) if k in families)
        fam = inst.get("inputs", {}).get("designRequirements", {}).get("family")
        if fam:
            covered.add(fam)
    if families - covered:
        errors += 1
        print(f"\nFAIL: no example for famil(ies) {sorted(families - covered)}")

    # 4. PEAS citizenship
    try:
        peas = Draft202012Validator(registry.get_or_retrieve(PEAS_ID).value.contents, registry=registry)
    except Exception as exc:  # noqa: BLE001 - the gate cannot run: failure
        errors += 1
        print(f"\nFAIL: citizenship gate cannot run (PEAS not resolvable): {exc}")
        peas = None
    if peas is not None:
        for f, inst in loaded:
            wrapped = {"inputs": inst["inputs"], DISC: inst[DISC]}
            errors += report(f"citizenship (valid PEAS under '{DISC}') {os.path.basename(f)}", peas, wrapped)

    # 5. negative cases (need at least one example to mutate)
    if loaded:
        f, inst = loaded[0]
        fams = sorted(families)
        if len(fams) >= 2:
            two = copy.deepcopy(inst)
            two[DISC] = {fams[0]: {}, fams[1]: {}}
            errors += expect_invalid(f"two family keys in one '{DISC}'", root, two)
        else:
            print(f"  n/a: two family keys in one '{DISC}' (the module has one family; the unknown-key case below covers a second key)")
        unknown = copy.deepcopy(inst)
        unknown[DISC] = {"notAFamily": {}}
        errors += expect_invalid(f"unknown family key in '{DISC}'", root, unknown)
        dr = copy.deepcopy(inst)
        req = dr["inputs"]["designRequirements"]
        other = next((x for x in fams if x != req.get("family")), "notAFamily")
        req[other] = {}
        errors += expect_invalid(f"requirement sub-object '{other}' under family '{req.get('family')}'", root, dr)
        if peas is not None:
            errors += expect_invalid(f"PEAS pin: '{DISC}' document with requirements lacking a family",
                                     peas, {"inputs": {"designRequirements": {"name": "no family"}}, DISC: {}})

    print("\n" + ("PASS" if errors == 0 else f"FAIL ({errors} errors)"))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
