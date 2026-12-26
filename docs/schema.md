# FAS schema reference

Filter Agnostic Structure, JSON Schema draft 2020-12, `$id` base `https://psma.com/fas/`.
Created 2026-11-29 (Alf's approval of `TAS/docs/proposals/2026-11-29-filters.md`). The same day
Alf moved RF filters (`rfFilter`) to RFAS: FAS is the EMI-filter module (IEC 60939 world), RFAS
the RF module.

## Document and record shape

A FAS document is `{inputs, filter, outputs}` (`FAS.json`; `inputs` and `filter` required, plus
the optional PEAS `schemaVersion`). `filter` (`filter.json`) holds **exactly one family key** or
is the empty pre-sourcing seed `{}`:

| Family key | File | What it is |
|---|---|---|
| `powerLineFilter` | `powerLineFilter.json` | EMI power-line filter module (chassis, PCB, IEC inlet). **Provisional field set**, see the TODO below. |
| `signalLineFilter` | `signalLineFilter.json` | Feedthrough / signal-line EMI filter: pi, T, L, LC networks and arrays. |

Every FAS document is also a PEAS document under the `filter` discriminator; PEAS pins
`inputs.designRequirements` to `https://psma.com/fas/inputs/designRequirements.json`. A catalogue
record is `{"filter": {"<family>": {...}}}` in `TAS/data/filters.ndjson`. Boundaries: simple 3-terminal feedthrough capacitors stay CAS; filtered connectors stay
CONAS; baluns are MAS; RF filters and antennas are RFAS (`{"rf": {"rfFilter" | "antenna": ...}}`).

Each family object is `{manufacturerInfo, distributorsInfo, substitutesInfo}`, closed, or the
empty kind-naming seed `{}` (e.g. `{"filter": {"signalLineFilter": {}}}`). `manufacturerInfo` is the PEAS
manufacturerInfo (`utils.json#/$defs/manufacturerInfoBase`: all its fields except `spiceModel` and
`provenance`, `name` required)
plus a required `datasheetInfo`, sealed with `unevaluatedProperties: false`. `datasheetInfo` is
closed with `part` required:

| Field | Type | Required | Description |
|---|---|---|---|
| `part` | PEAS `datasheetInfoPartBase` (`partNumber` required, `series`, `case`, `description`, `aecQualification`), sealed | **Yes** | Identity |
| `electrical` | family block (below) | No | Ratings and performance |
| `thermal` | PEAS `datasheetInfoThermal` (`operatingTemperature`, `storageTemperature`, °C), sealed | No | |
| `mechanical` | PEAS `datasheetInfoMechanical` (m, kg; `pinout` and `landPattern` included), sealed | No | |
| `provenance` | PEAS `provenance` | No | Data-source trail |

## Units

SI, with the documented exception shared with the PEAS RF types: attenuation and insertion loss
in **dB** (positive magnitudes as printed), temperatures in °C. `dimensionWithTolerance` keeps the sheet's columns: `minimum` = Min.,
`nominal` = Typ., `maximum` = Max.

## signalLineFilter

`electrical` (closed):

| Field | Type | Required | Description |
|---|---|---|---|
| `topology` | string (enum: `pi`, `t`, `l`, `lc`, `feedthrough`, `array`) | No | Filter network. |
| `numberOfLines` | integer | No | Number of filtered lines in the package. |
| `capacitance` | dimensionWithTolerance | No | Filter capacitance per line, in F. |
| `ratedVoltageDC` | number | No | Rated DC voltage, in V. |
| `ratedCurrent` | number | No | Rated current per line, in A. |
| `dcResistance` | dimensionWithTolerance | No | DC resistance per line, in ohms. |
| `insulationResistance` | number | No | Minimum insulation resistance, in ohms. |
| `cutOffFrequency` | number | No | Cut-off frequency at the printed attenuation (normally 3 dB), in Hz. |
| `attenuationPoints` | array of PEAS `rfAttenuationPoint` | No | Attenuation vs frequency rows, in dB (positive). |

No sheet was read for this family yet; `examples/02_seed_signal_line_filter_requirement.json` is
a requirement with a kind-naming seed, not a part.

## powerLineFilter (provisional)

`electrical` (closed), the fields kept as certain:

| Field | Type | Required | Description |
|---|---|---|---|
| `ratedVoltageAC` | number | No | Rated AC voltage, RMS, in V, as printed (line to line for a three-phase filter, line to neutral for a single-phase one). |
| `ratedVoltageDC` | number | No | Rated DC voltage, in V. |
| `lineFrequency` | dimensionWithTolerance | No | Rated mains frequency range, in Hz (minimum / maximum = the printed range, nominal = a single printed frequency). |
| `ratedCurrents` | array of `ratedCurrent` | No | Rated current per line at the stated ambient temperature, one entry per printed condition (sheets print e.g. 10 A at 40 °C and 8.5 A at 50 °C). |
| `insertionLossPoints` | array of `insertionLossPoint` | No | Insertion loss vs frequency, in dB (positive), per mode and test system. |

`ratedCurrents[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `current` | number | **Yes** | Rated current per line, RMS, in A. |
| `ambientTemperature` | number | No | Ambient temperature at which `current` is rated, in degrees Celsius. Absent = not stated. |

`insertionLossPoints[]` items (FAS-local, because the closed PEAS `rfAttenuationPoint` has no mode
or test system):

| Field | Type | Required | Description |
|---|---|---|---|
| `frequency` | dimensionWithTolerance | **Yes** | Frequency (nominal) or range (minimum / maximum), in Hz. |
| `attenuation` | dimensionWithTolerance | **Yes** | Insertion loss in dB (positive); minimum = guaranteed, nominal = typical. |
| `mode` | string (enum: `commonMode`, `differentialMode`) | **Yes** | Common-mode (asymmetric) or differential-mode (symmetric) measurement. |
| `system` | string (enum: `50Ohm/50Ohm`, `0.1Ohm/100Ohm`, `100Ohm/0.1Ohm`) | No | Source / load impedance of the CISPR 17 test system. Absent = not stated. |

> **TODO (main session, before any power-line-filter data is loaded):** the proposal's
> power-line-filter field list was written from memory; neither the Schaffner FN2010 nor the
> Würth WE-CLFS sheet could be fetched when it was drafted. Only the fields above are in the
> schema. Verify the following against one fetched Schaffner and one Würth datasheet, then add
> them (a schema change, so with Alf's approval) or drop them:
>
> - `electrical.configuration` (`singlePhase`, `threePhase`, `threePhaseNeutral`, `dc`)
> - `electrical.leakageCurrent` (A, maximum) and `electrical.leakageCurrentCondition`
> - `electrical.hipotTests[]` (`between` lineToEarth / lineToLine, `voltage`, `voltageType` ac / dc, `duration` s)
> - `electrical.inductance` (common-mode choke, H), `electrical.capacitanceX`, `electrical.capacitanceY` (F)
> - `electrical.dischargeResistance` (bleeder, Ω), `electrical.dcResistance` (per line, Ω)
> - `part.terminals` (`faston`, `screw`, `wireLeads`, `iecInletC14`, `iecInletC20`, `pcbPins`, `studBolt`)
> - `part.safetyApprovals[]`, `part.climaticCategory` (e.g. "25/100/21")
> - `reliability.mtbf` (h, with its standard and temperature)
> - `mechanical.mountingType` (`chassis`, `pcb`, `dinRail`), or the PEAS `mountingStyle` enum instead
>
> Also check the CISPR 17 `system` labels and the `ratedVoltageAC` line-to-line / line-to-neutral
> convention against the sheets. `examples/03_seed_power_line_filter_requirement.json` is a
> requirement with a kind-naming seed; no power-line-filter part example exists, because one
> built from memory would be fabricated data.

## inputs

`inputs.json`: `designRequirements` (required) and `operatingPoints[]` (each: `conditions`
required, PEAS operatingConditions; `name`, `lineVoltage` V, `lineCurrent` A, `frequency` (Hz,
the frequency attenuation is evaluated at).

`inputs/designRequirements.json`: allOf PEAS `designRequirementsBase` plus `family` (required,
`utils.json#/$defs/family`) and one requirement sub-object named after the family; a sub-object
for another family is rejected. Sealed with top-level `unevaluatedProperties: false`.

| Sub-object | Fields |
|---|---|
| `powerLineFilter` | `minimumRatedVoltageAC` (V), `minimumRatedVoltageDC` (V), `minimumRatedCurrent` (A), `ambientTemperature` (°C) |
| `signalLineFilter` | `numberOfLines`, `minimumRatedVoltageDC` (V), `minimumRatedCurrent` (A), `maximumCutOffFrequency` (Hz) |

## outputs

`outputs.json`, one object per operating point: `attenuation` = PEAS `outputBase` +
`frequency` (Hz, required), `attenuation` (dB, required), `mode` (`commonMode` /
`differentialMode`), sealed.

## Validation

`python3 scripts/validate.py` (meta-schema + every `$ref` resolves + module rule + examples +
family coverage + PEAS citizenship + negative cases; a gate that cannot run fails).
