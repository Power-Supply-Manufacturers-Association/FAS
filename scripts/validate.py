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


# (family schema, the part keys that family requires beyond partNumber)
FAMILY_SCHEMAS = (
    ("https://psma.com/fas/powerLineFilter.json", {}),
    ("https://psma.com/fas/signalLineFilter.json", {}),
)


def check_shared_bases(registry):
    """The PEAS bases every family composes: their keys are accepted, unknown and forbidden keys are not."""
    errors = 0
    for schema_id, disc in FAMILY_SCHEMAS:
        v = Draft202012Validator({"$ref": schema_id + "#/$defs/manufacturerInfo"}, registry=registry)
        part = {"partNumber": "X1", **disc}

        def doc(mi=None, **blocks):
            return {"name": "Maker", **(mi or {}), "datasheetInfo": {"part": part, **blocks}}

        name = schema_id.rsplit("/", 1)[1]
        rng = {"minimum": -40, "maximum": 85}
        good = [
            ("bare part", doc()),
            ("manufacturerInfo keys", doc({"reference": "X1", "family": "F", "series": "S", "status": "production"})),
            ("storage temperature", doc(thermal={"operatingTemperature": rng, "storageTemperature": rng})),
            ("AEC qualification", {"name": "Maker", "datasheetInfo": {
                "part": {**part, "aecQualification": {"standard": "Q200", "grade": 1}}}}),
        ]
        bad = [
            ("unknown manufacturerInfo key", doc({"notAKey": 1})),
            ("manufacturerInfo.provenance", doc({"provenance": [{"source": "datasheet"}]})),
            ("manufacturerInfo.spiceModel", doc({"spiceModel": {}})),
            ("unknown part key", {"name": "Maker", "datasheetInfo": {"part": {**part, "notAKey": 1}}}),
            ("AEC without its standard", {"name": "Maker", "datasheetInfo": {
                "part": {**part, "aecQualification": {"grade": 1}}}}),
            ("unknown thermal key", doc(thermal={"notAKey": 1})),
            ("unknown mechanical key", doc(mechanical={"notAKey": 1})),
        ]
        for label, inst in good:
            errors += report(f"{name}: {label}", v, inst)
        for label, inst in bad:
            if v.is_valid(inst):
                errors += 1
                print(f"\nFAIL {name}: {label}: accepted, must be rejected")
            else:
                print(f"  OK (rejected): {name}: {label}")
    return errors


def check_power_line_filter(registry):
    """One accepted and one rejected document per rule of the power-line-filter field list."""
    v = Draft202012Validator({"$ref": "https://psma.com/fas/powerLineFilter.json#/$defs/datasheetInfo"},
                             registry=registry)
    amp, ohm = {"nominal": 1e-3}, {"nominal": 1.0}
    point = {"frequency": {"nominal": 1e6}, "attenuation": {"nominal": -5}, "mode": "differentialMode"}
    hipot = {"between": "lineToEarth", "voltage": 2700, "voltageType": "dc", "duration": 2}
    over = {"currentRatio": 1.5, "duration": 180, "repetitionPeriod": 3600}
    climate = {"lowerCategoryTemperature": -25, "upperCategoryTemperature": 100, "dampHeatDays": 21}
    mtbf = {"mtbf": 200000, "mtbfIsMinimum": True, "standard": "MIL-HDBK-217F"}
    vde = {"mark": "VDE", "certificateNumber": "40048805", "standards": [{"standard": "IEC/EN 60939-2"}]}
    curve = {"temperature": [0, 40, 100], "amplitude": [1, 1, 0]}

    comp = {"peakLoadLeakageCurrent": {"maximum": 1}, "frequencyRange": {"minimum": 150, "maximum": 30000},
            "attenuation": {"minimum": 35, "excludeMinimum": True},
            "minimumOperatingVoltageAC": 360, "minimumOperatingVoltageACLineToEarth": 208}

    def elec(**k):
        return {"part": {"partNumber": "X1"}, "electrical": k}

    def part(**k):
        return {"part": {"partNumber": "X1", **k}}

    def line(**k):
        return part(terminals={"line": k})

    def env(**k):
        return {"part": {"partNumber": "X1"}, "environmental": k}

    def sheet(**k):
        return {"part": {"partNumber": "X1"}, **k}

    def without(d, key):
        return {k: x for k, x in d.items() if k != key}

    good = [
        *((f"configuration {c}", elec(configuration=c))
          for c in ("singlePhase", "threePhase", "threePhaseNeutral", "dc")),
        ("line-to-line and line-to-earth voltage", elec(ratedVoltageAC=530, ratedVoltageACLineToEarth=305)),
        ("rated current with its temperature rise", elec(ratedCurrents=[{"current": 6, "temperatureRise": 60}])),
        ("overload", elec(overloads=[over])),
        ("zero leakage current", elec(leakageCurrents=[{"current": {"nominal": 0}, "voltage": 250, "frequency": 50}])),
        ("active leakage compensation", elec(leakageCompensation=comp)),
        ("active leakage compensation, peak current only",
         elec(leakageCompensation={"peakLoadLeakageCurrent": {"maximum": 1}})),
        ("active filter that also states its own leakage",
         elec(leakageCurrents=[{"current": amp}], leakageCompensation=comp)),
        *((f"test voltage {b}", elec(testVoltages=[{**hipot, "between": b}]))
          for b in ("lineToLine", "lineToNeutral", "lineToEarth", "neutralToEarth")),
        ("test voltage ac", elec(testVoltages=[{**hipot, "voltageType": "ac"}])),
        ("components", elec(inductances=[{"inductance": amp, "count": 2}, {"inductance": amp}],
                            capacitancesX=[{"capacitance": amp, "count": 2}], capacitancesY=[{"capacitance": amp}],
                            dischargeResistance=ohm, dcResistance=ohm, powerLoss=1.6, numberOfStages=2,
                            earthLineChoke=True)),
        *((f"insertion loss {m}", elec(insertionLossPoints=[{**point, "mode": m}]))
          for m in ("commonMode", "differentialMode", "unsymmetrical")),
        *((f"terminal {t}", line(type=t, wireCrossSection=4e-6))
          for t in ("tab", "wireLead", "threadedStud", "terminalBlock", "springClamp", "busbar", "pcbPin",
                    "solder", "iecInlet")),
        *((f"IEC inlet {t}", line(type="iecInlet", iecInletType=t)) for t in ("C8", "C14", "C18", "C20")),
        ("tab size", line(type="tab", tabWidth=0.0063, tabThickness=0.0008)),
        ("stud thread", line(type="threadedStud", threadSize="M4")),
        ("power-entry module", part(fuseholderPoles=1, lineSwitchPoles=2, safetyStandards=[{"standard": "UL 1283"}])),
        ("IP code and altitude", env(ipRating="IP20", altitudeMax=2000)),
        ("climatic category", sheet(climaticCategory=climate)),
        ("MTBF printed as a lower bound", sheet(reliability=mtbf)),
        ("two approvals, one without a number", part(approvals=[vde, {"mark": "KEMA"}])),
        ("current derating", elec(currentDerating=curve)),
        ("current derating above 1", elec(currentDerating={**curve, "amplitude": [1.1, 1, 0]})),
        ("current derating of exactly 2", elec(currentDerating={**curve, "amplitude": [2, 1, 0]})),
    ]
    bad = [
        ("unknown electrical key", elec(notAKey=1)),
        ("unknown configuration", elec(configuration="twoPhase")),
        ("line-to-earth voltage alone", elec(ratedVoltageACLineToEarth=305)),
        ("line-to-earth voltage 0", elec(ratedVoltageAC=530, ratedVoltageACLineToEarth=0)),
        ("0 stages", elec(numberOfStages=0)),
        ("temperature rise 0", elec(ratedCurrents=[{"current": 6, "temperatureRise": 0}])),
        ("power loss 0", elec(powerLoss=0)),
        ("earth-line choke as text", elec(earthLineChoke="No")),
        ("discharge resistance as a bare number", elec(dischargeResistance=1e6)),
        ("DC resistance as a bare number", elec(dcResistance=0.05)),
        *((f"empty {k}", elec(**{k: []})) for k in ("overloads", "leakageCurrents", "testVoltages", "inductances",
                                                     "capacitancesX", "capacitancesY")),
        *((f"overload without {k}", elec(overloads=[without(over, k)])) for k in ("currentRatio", "duration")),
        ("overload ratio 1", elec(overloads=[{**over, "currentRatio": 1}])),
        ("overload duration 0", elec(overloads=[{**over, "duration": 0}])),
        ("overload period 0", elec(overloads=[{**over, "repetitionPeriod": 0}])),
        ("unknown overload key", elec(overloads=[{**over, "notAKey": 1}])),
        ("leakage condition without a current", elec(leakageCurrents=[{"voltage": 250}])),
        ("leakage voltage 0", elec(leakageCurrents=[{"current": amp, "voltage": 0}])),
        ("leakage frequency 0", elec(leakageCurrents=[{"current": amp, "frequency": 0}])),
        ("unknown leakage key", elec(leakageCurrents=[{"current": amp, "notAKey": 1}])),
        ("leakage compensation as a flag", elec(leakageCompensation=True)),
        ("leakage compensation without its peak current",
         elec(leakageCompensation=without(comp, "peakLoadLeakageCurrent"))),
        ("unknown leakage-compensation key", elec(leakageCompensation={**comp, "notAKey": 1})),
        ("peak load leakage current as a bare number", elec(leakageCompensation={**comp, "peakLoadLeakageCurrent": 1})),
        ("peak load leakage current without a maximum",
         elec(leakageCompensation={**comp, "peakLoadLeakageCurrent": {"nominal": 1}})),
        ("compensation frequency range as a bare number", elec(leakageCompensation={**comp, "frequencyRange": 150})),
        *((f"compensation frequency range without {k}",
           elec(leakageCompensation={**comp, "frequencyRange": without(comp["frequencyRange"], k)}))
          for k in ("minimum", "maximum")),
        ("compensation attenuation as a bare number", elec(leakageCompensation={**comp, "attenuation": 35})),
        ("compensation attenuation without its frequency range",
         elec(leakageCompensation=without(comp, "frequencyRange"))),
        *((f"{k} {v}", elec(leakageCompensation={**comp, k: v}))
          for k in ("minimumOperatingVoltageAC", "minimumOperatingVoltageACLineToEarth") for v in (0, "360 V")),
        ("minimum operating voltage to earth alone",
         elec(leakageCompensation=without(comp, "minimumOperatingVoltageAC"))),
        *((f"test voltage without {k}", elec(testVoltages=[without(hipot, k)]))
          for k in ("between", "voltage", "voltageType")),
        ("test between unknown terminals", elec(testVoltages=[{**hipot, "between": "inputToOutput"}])),
        ("test voltage type unknown", elec(testVoltages=[{**hipot, "voltageType": "impulse"}])),
        ("test voltage 0", elec(testVoltages=[{**hipot, "voltage": 0}])),
        ("test duration 0", elec(testVoltages=[{**hipot, "duration": 0}])),
        ("unknown test-voltage key", elec(testVoltages=[{**hipot, "notAKey": 1}])),
        ("inductance entry without a value", elec(inductances=[{"count": 2}])),
        ("inductance count 0", elec(inductances=[{"inductance": amp, "count": 0}])),
        ("unknown inductance key", elec(inductances=[{"inductance": amp, "notAKey": 1}])),
        ("capacitance entry without a value", elec(capacitancesX=[{"count": 2}])),
        ("capacitance count 0", elec(capacitancesY=[{"capacitance": amp, "count": 0}])),
        ("unknown capacitance key", elec(capacitancesX=[{"capacitance": amp, "notAKey": 1}])),
        ("unknown insertion-loss mode", elec(insertionLossPoints=[{**point, "mode": "mixed"}])),
        ("empty terminals", part(terminals={})),
        ("unknown terminals side", part(terminals={"line": {"type": "tab"}, "notAKey": {"type": "tab"}})),
        ("terminal without a type", line(wireCrossSection=4e-6)),
        ("unknown terminal type", line(type="magic")),
        ("unknown terminal key", line(type="tab", notAKey=1)),
        ("unknown IEC inlet type", line(type="iecInlet", iecInletType="C99")),
        ("IEC inlet type on a tab", line(type="tab", iecInletType="C14")),
        ("tab width on a wire lead", line(type="wireLead", tabWidth=0.0063)),
        ("tab thickness on a wire lead", line(type="wireLead", tabThickness=0.0008)),
        ("thread size on a tab", line(type="tab", threadSize="M4")),
        ("thread size not metric", line(type="threadedStud", threadSize="4 mm")),
        ("tab width 0", line(type="tab", tabWidth=0)),
        ("tab thickness 0", line(type="tab", tabThickness=0)),
        ("wire cross-section 0", line(type="terminalBlock", wireCrossSection=0)),
        ("fuse holder with 0 poles", part(fuseholderPoles=0)),
        ("line switch with 0 poles", part(lineSwitchPoles=0)),
        ("empty safetyStandards", part(safetyStandards=[])),
        ("safety standard as text", part(safetyStandards=["UL 1283"])),
        ("ambient temperature in environmental", env(ambientTemperature={"maximum": 85})),
        ("storage temperature in environmental", env(storageTemperature={"maximum": 85})),
        ("malformed IP code", env(ipRating="20")),
        ("climatic category as text", sheet(climaticCategory="25/100/21")),
        ("climatic category without its minus sign", sheet(climaticCategory={**climate, "lowerCategoryTemperature": 25})),
        *((f"climatic category without {k}", sheet(climaticCategory=without(climate, k)))
          for k in ("lowerCategoryTemperature", "upperCategoryTemperature")),
        ("reliability without an MTBF", sheet(reliability=without(mtbf, "mtbf"))),
        ("reliability standard as printed", sheet(reliability={**mtbf, "standard": "MIL-HB-217 F"})),
        ("empty approvals", part(approvals=[])),
        ("approvals not a list", part(approvals=vde)),
        ("approval without a mark", part(approvals=[without(vde, "mark")])),
        ("approval with an unknown mark", part(approvals=[{**vde, "mark": "CE"}])),
        ("approval as text", part(approvals=["VDE 40048805"])),
        ("current derating in percent", elec(currentDerating={**curve, "amplitude": [100, 100, 0]})),
        ("current derating just above 2", elec(currentDerating={**curve, "amplitude": [2.01, 1, 0]})),
        ("negative current derating", elec(currentDerating={**curve, "amplitude": [1, 1, -0.1]})),
        *((f"current derating without {k}", elec(currentDerating=without(curve, k)))
          for k in ("temperature", "amplitude")),
        ("current derating with one point", elec(currentDerating={"temperature": [40], "amplitude": [1]})),
        ("unknown current-derating key", elec(currentDerating={**curve, "unit": "%"})),
    ]
    errors = sum(report(f"powerLineFilter: {label}", v, inst) for label, inst in good)
    return errors + sum(expect_invalid(f"powerLineFilter: {label}", v, inst) for label, inst in bad)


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

    # shared PEAS bases
    errors += check_shared_bases(registry)

    # 6. power-line-filter field list
    errors += check_power_line_filter(registry)

    print("\n" + ("PASS" if errors == 0 else f"FAIL ({errors} errors)"))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
