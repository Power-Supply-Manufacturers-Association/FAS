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
| `powerLineFilter` | `powerLineFilter.json` | EMI power-line filter module (chassis, PCB, IEC inlet). Field list verified against makers' documents, see below. |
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
in **dB** (positive = attenuation, as printed), temperatures in °C. `dimensionWithTolerance` keeps the sheet's columns: `minimum` = Min.,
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

## powerLineFilter

Field list verified on 2026-12-29 against makers' documents (evidence below).

`electrical` (closed):

| Field | Type | Required | Description |
|---|---|---|---|
| `configuration` | string (enum: `singlePhase`, `threePhase`, `threePhaseNeutral`, `dc`) | No | Supply the filter is built for: singlePhase (1-phase, 2-line), threePhase (3-line), threePhaseNeutral (3-phase with neutral, 4-line), dc (sold for DC only). A single-phase filter that is also rated for DC is singlePhase with ratedVoltageDC. |
| `numberOfStages` | integer | No | Number of filter stages, as printed. |
| `ratedVoltageAC` | number | No | Rated AC voltage, RMS, in V. A single-phase filter prints one value (line to neutral). When a multi-phase document prints a pair such as '305/530 V AC' (TDK labels it [L–PE / L–L]), this is the higher, line-to-line value and the lower one goes to ratedVoltageACLineToEarth. A slash is not always such a pair: '520/760 VAC' (SCHURTER FMBC EP) lists two versions, each with its own rated voltage. |
| `ratedVoltageACLineToEarth` | number | No | Rated AC voltage from line to earth (or neutral), RMS, in V: the lower value of a printed pair such as 305/530 V AC [L–PE / L–L]. Needs ratedVoltageAC. |
| `ratedVoltageDC` | number | No | Rated DC voltage, in V. |
| `lineFrequency` | `dimensionWithTolerance` | No | Rated mains frequency, in Hz: '50/60 Hz' and '50-60 Hz' are minimum 50, maximum 60; a single printed frequency is nominal. |
| `ratedCurrents` | array of `ratedCurrent` | No | Rated current per line at the stated ambient temperature, one entry per printed condition (sheets print e.g. 10 A at 40 °C and 8.5 A at 50 °C). |
| `currentDerating` | PEAS `deratingCurve`, `amplitude` 0 to 2 | No | Allowed current as a fraction of the rated current against temperature, from the printed derating curve: 1 = rated current, so a percent plot is divided by 100. The temperature is the temperature as printed: SCHURTER labels it ambient air temperature, Würth only 'Temperature'. An amplitude above 2 is rejected, because it is a percentage copied without dividing. |
| `overloads` | array of `overload` | No | Thermal overload capability, one entry per printed condition. |
| `leakageCurrents` | array of `leakageCurrent` | No | Earth leakage current, one entry per printed condition (TE prints one at 120 V / 60 Hz and one at 250 V / 50 Hz). |
| `leakageCompensation` | `leakageCompensation` | No | Active leakage-current compensation. The block is present only on an active filter: one whose electronics measure the earth leakage current of the load and inject a compensating current ('active filter for leakage current compensation'). Absent = the document describes no active compensation. |
| `testVoltages` | array of `testVoltage` | No | Printed dielectric (hipot) test voltages, one entry per terminal pair and voltage type. |
| `inductances` | array of `inductance` | No | Chokes in the lines, one entry per printed value ('2 x 0.27 + 2 x 16 mH' is two entries). |
| `capacitancesX` | array of `capacitance` | No | X capacitors (line to line), one entry per printed value. |
| `capacitancesY` | array of `capacitance` | No | Y capacitors (line to earth), one entry per printed value. Absent for a version printed without Y capacitors. |
| `earthLineChoke` | boolean | No | Whether the filter has a choke in the earth line, as stated ('Ground Choke Option: No', 'Version with ground line choke'). Absent = not stated. |
| `dischargeResistance` | `dimensionWithTolerance` | No | Discharge (bleeder) resistor, in ohms. |
| `dcResistance` | `dimensionWithTolerance` | No | DC resistance as printed, in ohms: nominal = Rtyp, maximum = max. Only stated per line if the document says so. |
| `powerLoss` | number | No | Power loss, in W, at the rated current unless the document says otherwise. |
| `insertionLossPoints` | array of `insertionLossPoint` | No | Insertion loss vs frequency, in dB, per mode and test system. Negative only where the printed graph runs below 0 dB. |

`ratedCurrents[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `current` | number | **Yes** | Rated current per line, RMS, in A. |
| `ambientTemperature` | number | No | Ambient temperature at which `current` is rated, in degrees Celsius. Absent = not stated. |
| `temperatureRise` | number | No | Temperature-rise limit stated with the rated current, in K (e.g. '@ 40 °C / ΔT < 60 K'). Absent = not stated. |

`overloads[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `currentRatio` | number | **Yes** | Overload current as a multiple of the rated current (1.5 = '1.5 x IR'). |
| `duration` | number | **Yes** | Allowed duration, in s. |
| `repetitionPeriod` | number | No | Period in which the overload may occur once, in s ('per hour' = 3600). Absent = not stated. |

`leakageCurrents[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `current` | `dimensionWithTolerance` | **Yes** | Leakage current, in A: maximum = printed as Max. or '<', nominal = printed as typical or without either word. 0 is a valid printed value (no Y capacitor). |
| `voltage` | number | No | Test voltage, RMS, in V. Absent = not printed as one number (e.g. 'at VR' of a three-phase filter). |
| `frequency` | number | No | Test frequency, in Hz. Absent = not stated. |

`leakageCompensation` (closed). A filter with this block is active, one without it is not stated to be:

| Field | Type | Required | Description |
|---|---|---|---|
| `peakLoadLeakageCurrent` | `dimensionWithTolerance`, `maximum` required | **Yes** | Largest earth leakage current of the load that the filter can compensate, PEAK value, in A: 'Peak load side leakage current up to 1 A' is maximum 1. An RMS figure does not go here. |
| `frequencyRange` | `dimensionWithTolerance`, `minimum` and `maximum` required | No | Frequency range of the load leakage current that is compensated, in Hz: '150 Hz … 30 kHz' is minimum 150, maximum 30000. Both ends are needed. |
| `attenuation` | `dimensionWithTolerance` | No | Attenuation of the load leakage current inside `frequencyRange`, in dB, positive: 'more than 35 dB' is minimum 35 with excludeMinimum. Not the insertion loss of a CISPR 17 measurement, which goes in `insertionLossPoints`. Needs frequencyRange. |
| `minimumOperatingVoltageAC` | number | No | Lowest AC mains voltage at which the compensation works, RMS, in V. Of a printed pair such as '208/360 V AC' [L–PE / L–L] this is the higher, line-to-line value, as in ratedVoltageAC. |
| `minimumOperatingVoltageACLineToEarth` | number | No | Lowest AC mains voltage from line to earth at which the compensation works, RMS, in V: the lower value of a printed pair such as 208/360 V AC [L–PE / L–L]. Needs minimumOperatingVoltageAC. |

Example 11 (TDK LeaXield B84233A1500R000) prints "Peak load side leakage current up to 1 A", "150 Hz … 30 kHz",
"Attenuation of more than 35 dB is possible" and a minimum operating voltage of "208/360 V AC":

```json
{"leakageCompensation": {"peakLoadLeakageCurrent": {"maximum": 1}, "frequencyRange": {"minimum": 150, "maximum": 30000},
  "attenuation": {"minimum": 35, "excludeMinimum": true},
  "minimumOperatingVoltageAC": 360, "minimumOperatingVoltageACLineToEarth": 208}}
```

`testVoltages[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `between` | string (enum: `lineToLine`, `lineToNeutral`, `lineToEarth`, `neutralToEarth`) | **Yes** | Terminals the voltage is applied to: lineToLine ('line/line', 'L-L'), lineToNeutral ('L-N'), lineToEarth ('lines/case', 'L/N-PE', 'L-PE'), neutralToEarth ('N-PE', printed on its own). |
| `voltage` | number | **Yes** | Test voltage, in V (RMS when ac). |
| `voltageType` | string (enum: `ac`, `dc`) | **Yes** |  |
| `duration` | number | No | Test duration, in s. Absent = not stated. |

`inductances[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `inductance` | `dimensionWithTolerance` | **Yes** | Inductance of one winding, in H, with the printed tolerance. |
| `count` | integer | No | Number of windings of this value the document prints ('2 x ...'). Absent = not stated. |

`capacitancesX[]` and `capacitancesY[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `capacitance` | `dimensionWithTolerance` | **Yes** | Capacitance of one capacitor, in F, with the printed tolerance. |
| `count` | integer | No | Number of capacitors of this value the document prints ('2 x ...'). Absent = not stated. |

`insertionLossPoints[]` items:

| Field | Type | Required | Description |
|---|---|---|---|
| `frequency` | `dimensionWithTolerance` | **Yes** | Frequency (nominal) or range (minimum / maximum), in Hz. |
| `attenuation` | `dimensionWithTolerance` | **Yes** | Insertion loss in dB; minimum = guaranteed, nominal = typical. Positive = attenuation; 0.1/100 ohm and 100/0.1 ohm curves can go below 0 dB. |
| `mode` | `attenuationMode` | **Yes** | Interference mode of the measurement. |
| `system` | string (enum: `50Ohm/50Ohm`, `0.1Ohm/100Ohm`, `100Ohm/0.1Ohm`) | No | Source / load impedance of the CISPR 17 test system. Absent = not stated. |

The insertion-loss row is FAS-local because the closed PEAS `rfAttenuationPoint` has no mode or test system. `mode` is `commonMode`, `differentialMode` or `unsymmetrical`.

`part` adds to the PEAS base:

| Field | Type | Required | Description |
|---|---|---|---|
| `safetyStandards` | array of `complianceTarget` | No | Filter standards the document names for the part (e.g. 'IEC 60939', 'UL 1283', 'CSA C22.2 No.8'), as approved to or as designed to. It does not prove a certificate: an approval the part holds, with its mark and certificate number, goes in `approvals`. |
| `approvals` | array of PEAS `approval` | No | Approvals the part holds, one entry per printed mark and certificate number ('cURus Approval E502193', 'VDE Approval 40048805'). A standard the part is only designed according to belongs in `safetyStandards` alone. Absent = no approval printed. |
| `terminals` | `terminals` | No |  |
| `fuseholderPoles` | integer | No | Power-entry module: number of fused poles of the built-in fuse holder (printed '1-pole' / '2-pole', or 'Single' / 'Dual'). Absent = none or not stated. |
| `lineSwitchPoles` | integer | No | Power-entry module: number of poles of the built-in line switch (printed '2-pole' or 'DPST'). Absent = none or not stated. |

`part.terminals` holds `line` and `load`, each a `terminal`:

| Field | Type | Required | Description |
|---|---|---|---|
| `type` | `terminalType` | **Yes** |  |
| `iecInletType` | string (enum: `C8`, `C14`, `C18`, `C20`) | No | IEC 60320 inlet type. Only with type iecInlet. |
| `tabWidth` | number | No | Tab width, in m (a 6.3 x 0.8 mm or 0.250 inch tab = 0.0063). Only with type tab. |
| `tabThickness` | number | No | Tab thickness, in m. Only with type tab. |
| `threadSize` | string | No | Metric thread of the stud, as printed (e.g. 'M4'). Only with type threadedStud. |
| `wireCrossSection` | number | No | Terminal (largest conductor) cross-section, in m^2 (a printed 4 mm² = 4e-6). |

Terminal types: Terminal type. tab = tab connector, quick-connect or FASTON; wireLead; threadedStud = stud, or bolt and nut; terminalBlock = finger-safe terminals, screw clamps or terminal block; springClamp = spring cage terminal; busbar = busbar or copper bar; pcbPin = pin soldered into a board; solder = solder lug; iecInlet = IEC 60320 appliance inlet.

`environmental` is the PEAS `environmentalQualification` (`ipRating`, `altitudeMax`, `vibrationStandard`, ...) without
`ambientTemperature` and `storageTemperature`, which stay in `thermal`. Mounting uses the PEAS `connectionType` in
`mechanical.assemblyType`: `chassis` or `tht`. Weight is `mechanical.weight`.

Two more blocks of the power-line `datasheetInfo`, beside `thermal`:

| Field | Type | Required | Description |
|---|---|---|---|
| `climaticCategory` | PEAS `climaticCategory` | No | Climatic category per IEC 60068-1 as printed ('25/100/21'). Not the operating temperature range, which stays in `thermal`. Absent = not stated. |
| `reliability` | PEAS `reliabilityDeclaration` | No | Predicted MTBF as printed, in hours, with its standard ('MTBF > 200'000 h acc. to MIL-HB-217 F'). Absent = not stated. |

Example 10 (SCHURTER FMBC NEO) uses all four shared PEAS types; its sheet prints them as:

```json
{"climaticCategory": {"lowerCategoryTemperature": -25, "upperCategoryTemperature": 100, "dampHeatDays": 21},
 "approvals": [{"mark": "VDE", "certificateNumber": "40029853"}, {"mark": "UR", "certificateNumber": "E72928"}],
 "reliability": {"mtbf": 200000, "mtbfIsMinimum": true, "standard": "MIL-HDBK-217F"},
 "currentDerating": {"temperature": [0, 50, 100], "amplitude": [1, 1, 0]}}
```

### Evidence

Documents read: 41 TDK Electronics B84 sheets, 34 Würth Elektronik WE-CLFS sheets, 41 TE Connectivity (Corcom)
product pages, 96 SCHURTER filter and power-entry sheets, and the parameter tables of 238 KEMET product pages. No
Schaffner document was available. Examples 04 to 11 hold one real part per maker (three for TDK, two for SCHURTER) and cite their page.

`leakageCompensation` was read on 2026-12-30 from the only two active-filter sheets available: TDK LeaXield
B84233A1500R000 (3-line) and B84234A1500R000 (4-line). Both print the same values. Left out: the contactor connection
(24 V DC / 250 V AC, 2 A, 4 mm²) and 'no external power supply needed'.

Printed by one maker only and left out: trip current of the test voltage (Würth), rated voltage for IT mains (TDK),
varistor data and protection class (SCHURTER). DIN-rail and panel snap-in mounting have no `connectionType` value.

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
`differentialMode` / `unsymmetrical`), sealed.

## Validation

`python3 scripts/validate.py` (meta-schema + every `$ref` resolves + module rule + examples +
family coverage + PEAS citizenship + negative cases + power-line-filter rules; a gate that cannot run fails).
