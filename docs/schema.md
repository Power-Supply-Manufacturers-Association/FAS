# FAS schema reference

Filter Agnostic Structure, JSON Schema draft 2020-12, `$id` base `https://psma.com/fas/`.
Created 2026-11-29 (Alf's approval of `TAS/docs/proposals/2026-11-29-filters.md`; RF filters
live here rather than in RFAS, by his choice).

## Document and record shape

A FAS document is `{inputs, filter, outputs}` (`FAS.json`; `inputs` and `filter` required, plus
the optional PEAS `schemaVersion`). `filter` (`filter.json`) holds **exactly one family key** or
is the empty pre-sourcing seed `{}`:

| Family key | File | What it is |
|---|---|---|
| `powerLineFilter` | `powerLineFilter.json` | EMI power-line filter module (chassis, PCB, IEC inlet). **Provisional field set**, see the TODO below. |
| `signalLineFilter` | `signalLineFilter.json` | Feedthrough / signal-line EMI filter: pi, T, L, LC networks and arrays. |
| `rfFilter` | `rfFilter.json` | RF low-pass, high-pass, band-pass, band-stop filters, diplexers, multiplexers. |

Every FAS document is also a PEAS document under the `filter` discriminator; PEAS pins
`inputs.designRequirements` to `https://psma.com/fas/inputs/designRequirements.json`. A catalogue
record is `{"filter": {"<family>": {...}}}` in `TAS/data/filters.ndjson` (created when data is
loaded). Boundaries: simple 3-terminal feedthrough capacitors stay CAS; filtered connectors stay
CONAS; baluns are MAS; antennas are RFAS.

Each family object is `{manufacturerInfo, distributorsInfo, substitutesInfo}`, closed, or the
empty kind-naming seed `{}` (e.g. `{"filter": {"rfFilter": {}}}`). `manufacturerInfo` is the PEAS
manufacturerInfo fields (by pointer, `utils.json#/$defs/manufacturerInfoBase`, `name` required)
plus a required `datasheetInfo`, sealed with `unevaluatedProperties: false`. `datasheetInfo` is
closed with `part` required:

| Field | Type | Required | Description |
|---|---|---|---|
| `part` | PEAS `datasheetInfoPartBase` (`partNumber` required, `series`, `case`, `description`), sealed | **Yes** | Identity |
| `electrical` | family block (below) | No | Ratings and performance |
| `thermal` | PEAS `datasheetInfoThermal` (`operatingTemperature`, °C), sealed | No | |
| `mechanical` | PEAS `datasheetInfoMechanical` (m, kg) + PEAS `pinout`, `landPattern`, sealed | No | |
| `provenance` | PEAS `provenance` | No | Data-source trail |

## Units

SI, with the documented exceptions shared with the PEAS RF types: losses, attenuation, ripple
and rejection in **dB** (positive magnitudes as printed: "return loss < -10 dB" is stored as
`returnLoss.minimum = 10`), temperatures in °C. A sheet printing dBm is converted to W
(P = 10^(dBm/10) mW). `dimensionWithTolerance` keeps the sheet's columns: `minimum` = Min.,
`nominal` = Typ., `maximum` = Max.

## rfFilter

`electrical` (closed):

| Field | Type | Required | Description |
|---|---|---|---|
| `response` | string (enum: `lowPass`, `highPass`, `bandPass`, `bandStop`, `diplexer`, `multiplexer`; `$defs/response`) | No | Filter response. Anchor of the requirement-side `response`. |
| `technology` | string (enum: `ltcc`, `lumpedLc`, `ceramicMonoblock`, `saw`, `baw`, `thinFilm`, `cavity`, `microstrip`) | No | Construction, only when the sheet states it. |
| `characteristicImpedance` | number | No | Port impedance, in ohms. |
| `passbands` | array of `passband` | No | Pass-band performance, one entry per band / datasheet column. |
| `cutOffFrequency` | number | No | -3 dB edge, in Hz, when printed as a figure of its own. |
| `attenuationPoints` | array of PEAS `rfAttenuationPoint` | No | Stop-band rejection rows. |
| `powerRatings` | array of PEAS `rfPowerRating` | No | RF power handling, one entry per printed temperature / signal condition. |

`passbands[]` items (`rfFilterPassband`) are PEAS `rfBandBase` (`frequency` required: band edges in
Hz, `nominal` only for a printed centre frequency; `name`, `insertionLoss`, `returnLoss`, `vswr`)
plus the fields below, sealed with `unevaluatedProperties: false`. A sheet that prints VSWR uses
`vswr`; return loss and VSWR are never converted into each other.

| Field | Type | Required | Description |
|---|---|---|---|
| `passbandRipple` | dimensionWithTolerance | No | Pass-band ripple, in dB. |
| `groupDelay` | dimensionWithTolerance | No | Group delay, in s. |

`attenuationPoints[]` is PEAS `rfAttenuationPoint` (`frequency`: a point in `nominal` or a range in
`minimum`/`maximum`, Hz; `attenuation` in dB, `minimum` = guaranteed, `nominal` = typical).
`powerRatings[]` is PEAS `rfPowerRating` (`power` in W, optional `temperature` in °C and
`signal` ∈ `continuousWave`, `peak`, `average`). S-parameters are not stored (a future pointer via
PEAS `sParameterReference`).

Example: `examples/01_rf_filter_johanson_0400lp15a0122001e.json` (Johanson 0400LP15A0122001E,
values read from the maker's sheet on 2026-11-29; `technology` and `characteristicImpedance` are
left out because the sheet does not state them as spec rows).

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
required, PEAS operatingConditions; `name`, `lineVoltage` V, `lineCurrent` A, `frequency` Hz,
`inputPower` W).

`inputs/designRequirements.json`: allOf PEAS `designRequirementsBase` plus `family` (required,
`utils.json#/$defs/family`) and one requirement sub-object named after the family; a sub-object
for another family is rejected. Sealed with top-level `unevaluatedProperties: false`.

| Sub-object | Fields |
|---|---|
| `powerLineFilter` | `minimumRatedVoltageAC` (V), `minimumRatedVoltageDC` (V), `minimumRatedCurrent` (A), `ambientTemperature` (°C) |
| `signalLineFilter` | `numberOfLines`, `minimumRatedVoltageDC` (V), `minimumRatedCurrent` (A), `maximumCutOffFrequency` (Hz) |
| `rfFilter` | `response` (anchor `rfFilter.json#/$defs/response`), `passband` (Hz, dimensionWithTolerance), `maximumInsertionLoss` (dB), `characteristicImpedance` (Ω), `minimumPowerRating` (W) |

## outputs

`outputs.json`, one object per operating point: `attenuation` = PEAS `outputBase` +
`frequency` (Hz, required), `attenuation` (dB, required), `mode` (`commonMode` /
`differentialMode`), sealed.

## Validation

`python3 scripts/validate.py` (meta-schema + every `$ref` resolves + module rule + examples +
family coverage + PEAS citizenship + negative cases; a gate that cannot run fails).
