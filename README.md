# FAS — Filter Agnostic Structure

JSON Schema (draft 2020-12) data model for filter parts used in power electronics:
**EMI power-line filters, signal-line (feedthrough) filters and RF filters**. FAS is a module of
the OpenConverters / PSMA *Agnostic Structure* family and is rooted at [PEAS](../PEAS): every
FAS document is also a valid PEAS document under the `filter` discriminator. `$id` base:
`https://psma.com/fas/`. Licence: MIT.

Boundaries: simple 3-terminal feedthrough capacitors stay in [CAS](../CAS), filtered connectors
in [CONAS](../CONAS), baluns in [MAS](../MAS), antennas in [RFAS](../RFAS). The shared RF building
blocks (`rfBandBase`, `rfAttenuationPoint`, `rfPowerRating`) are PEAS types.

## Layout

```
schemas/
  FAS.json                        root document {inputs, filter, outputs}
  filter.json                     the part: exactly one family key or the empty seed
  powerLineFilter.json            family (provisional field set, see docs/schema.md)
  signalLineFilter.json           family
  rfFilter.json                   family
  utils.json                      family enum, manufacturerInfoBase, part, thermal, mechanical
  inputs.json                     designRequirements + operating points
  inputs/designRequirements.json  PEAS designRequirementsBase + family + per-family requirement sub-object
  outputs.json                    attenuation per operating point (PEAS outputBase)
docs/schema.md                    field-by-field reference
examples/*.json                   whole FAS documents (real parts, or requirement seeds)
scripts/validate.py               validation gate
```

## A part

```json
{
    "filter": {
        "rfFilter": {
            "manufacturerInfo": {
                "name": "Johanson Technology",
                "reference": "0400LP15A0122001E",
                "datasheetInfo": {
                    "part": {"partNumber": "0400LP15A0122001E", "case": "0805"},
                    "electrical": {
                        "response": "lowPass",
                        "passbands": [{"frequency": {"minimum": 312e6, "maximum": 434e6},
                                       "insertionLoss": {"nominal": 0.9, "maximum": 1.3}}]
                    }
                }
            }
        }
    }
}
```

See `examples/01_rf_filter_johanson_0400lp15a0122001e.json` for the full document.

## Units

SI throughout, except attenuation, insertion loss, return loss and ripple in dB (positive
magnitudes). See `docs/schema.md`.

## Where the parts live

FAS holds no catalogue. Orderable parts live in `TAS/data/filters.ndjson`, one file for every
family (the family key is inside each record), PEAS-wrapped as `{"filter": {...}}`.

## Validate

```bash
pip install jsonschema referencing
python3 scripts/validate.py
```
