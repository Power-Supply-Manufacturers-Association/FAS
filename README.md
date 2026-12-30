# FAS — Filter Agnostic Structure

JSON Schema (draft 2020-12) data model for filter parts used in power electronics:
**EMI power-line filters and signal-line (feedthrough) EMI filters**. FAS is a module of
the OpenConverters / PSMA *Agnostic Structure* family and is rooted at [PEAS](../PEAS): every
FAS document is also a valid PEAS document under the `filter` discriminator. `$id` base:
`https://psma.com/fas/`. Licence: MIT.

Boundaries: simple 3-terminal feedthrough capacitors stay in [CAS](../CAS), filtered connectors
in [CONAS](../CONAS), baluns in [MAS](../MAS), RF filters and antennas in [RFAS](../RFAS) (RF
filters moved there on 2026-11-29, Alf's decision). The signal-line attenuation row
(`rfAttenuationPoint`) is a PEAS type; the power-line family has its own row, with mode and test system.

## Layout

```
schemas/
  FAS.json                        root document {inputs, filter, outputs}
  filter.json                     the part: exactly one family key or the empty seed
  powerLineFilter.json            family
  signalLineFilter.json           family
  utils.json                      family enum, manufacturerInfoBase, thermal, mechanical
  inputs.json                     designRequirements + operating points
  inputs/designRequirements.json  PEAS designRequirementsBase + family + per-family requirement sub-object
  outputs.json                    attenuation per operating point (PEAS outputBase)
docs/schema.md                    field-by-field reference
examples/*.json                   whole FAS documents (two requirement seeds, eight power-line-filter parts)
scripts/validate.py               validation gate
```

## A part

Signal-line and power-line filter records are in `TAS/data/filters.ndjson`. Examples `04` to `11`
are real power-line filters (TDK, Würth, SCHURTER, TE, KEMET) with the page each value was read from; `11` is an
active filter and carries `electrical.leakageCompensation`. Examples `02` and
`03` are requirement seeds, `{"inputs": {...}, "filter": {"signalLineFilter": {}}}`.

```json
{"filter": {"powerLineFilter": {"manufacturerInfo": {"name": "TDK Electronics", "reference": "B84111A0000A060",
  "datasheetInfo": {"part": {"partNumber": "B84111A0000A060"},
    "electrical": {"configuration": "singlePhase", "ratedVoltageAC": 250,
      "ratedCurrents": [{"current": 6, "ambientTemperature": 40}],
      "leakageCurrents": [{"current": {"nominal": 0.000369}, "voltage": 250, "frequency": 50}]}}}}}}
```

## Units

SI throughout, except attenuation and insertion loss in dB (positive magnitudes). See `docs/schema.md`.

## Where the parts live

FAS holds no catalogue. Orderable parts live in `TAS/data/filters.ndjson`, one file for every
family (the family key is inside each record), PEAS-wrapped as `{"filter": {...}}`.

## Validate

```bash
pip install jsonschema referencing
python3 scripts/validate.py
```
