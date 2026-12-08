# CombustionIQ – Documented DAX Measures

Create a dedicated display folder or measure table named `_Measures` in Power BI Desktop and add the following validated DAX expressions.

> **Important Unit Rule:** `[Total GWh_t]` represents **thermal energy** ($\text{MMBtu} \times 0.000293071$), never electrical generation.

## 1. Core Energy & Conversion Measures

```dax
Total MMBtu =
SUM ( fact_energy_consumption[energy_mmbtu] )
```

```dax
Total GWh_t =
SUM ( fact_energy_consumption[energy_gwh_t] )
```

```dax
Total MMBtu (Billions) =
DIVIDE ( [Total MMBtu], 1000000000, 0 )
```

## 2. Count & Distinct Entity Measures

```dax
Total Facilities =
CALCULATE (
    DISTINCTCOUNT ( fact_energy_consumption[facility_id] ),
    fact_energy_consumption[energy_mmbtu] > 0
)
```

```dax
Total Fuel Categories =
CALCULATE (
    DISTINCTCOUNT ( dim_fuel[fuel_code] ),
    FILTER (
        fact_energy_consumption,
        fact_energy_consumption[energy_mmbtu] > 0
    )
)
```

```dax
Total Applications =
CALCULATE (
    DISTINCTCOUNT ( dim_application[application_code] ),
    FILTER (
        fact_energy_consumption,
        fact_energy_consumption[energy_mmbtu] > 0
    )
)
```

## 3. Share & Average Measures

```dax
Fuel Consumption Share % =
VAR CurrentMMBtu = [Total MMBtu]
VAR AllFuelMMBtu =
    CALCULATE (
        [Total MMBtu],
        ALL ( dim_fuel )
    )
RETURN
DIVIDE ( CurrentMMBtu, AllFuelMMBtu, 0 )
```

```dax
Application Consumption Share % =
VAR CurrentMMBtu = [Total MMBtu]
VAR AllAppMMBtu =
    CALCULATE (
        [Total MMBtu],
        ALL ( dim_application )
    )
RETURN
DIVIDE ( CurrentMMBtu, AllAppMMBtu, 0 )
```

```dax
Primary Title Consumption Share % =
VAR CurrentMMBtu = [Total MMBtu]
VAR AllTitleMMBtu =
    CALCULATE (
        [Total MMBtu],
        ALL ( dim_primary_title )
    )
RETURN
DIVIDE ( CurrentMMBtu, AllTitleMMBtu, 0 )
```

```dax
Average Facility Consumption (MMBtu) =
DIVIDE ( [Total MMBtu], [Total Facilities], 0 )
```

```dax
Median Facility Consumption (MMBtu) =
MEDIANX (
    VALUES ( dim_facility[facility_id] ),
    [Total MMBtu]
)
```

## 4. Leader & Ranking Measures

```dax
Highest Energy-Consuming Facility =
VAR TopFac =
    TOPN (
        1,
        VALUES ( dim_facility[facility_name] ),
        [Total MMBtu], DESC
    )
RETURN
CONCATENATEX ( TopFac, dim_facility[facility_name], ", " )
```

```dax
Highest Energy-Consuming Fuel =
VAR TopFuel =
    TOPN (
        1,
        VALUES ( dim_fuel[fuel_name] ),
        [Total MMBtu], DESC
    )
RETURN
CONCATENATEX ( TopFuel, dim_fuel[fuel_name], ", " )
```

```dax
Facility Consumption Rank =
RANKX (
    ALLSELECTED ( dim_facility[facility_name] ),
    [Total MMBtu],
    ,
    DESC,
    DENSE
)
```

```dax
Top 10 Facility Contribution % =
VAR Top10MMBtu =
    SUMX (
        TOPN (
            10,
            VALUES ( dim_facility[facility_id] ),
            [Total MMBtu], DESC
        ),
        [Total MMBtu]
    )
RETURN
DIVIDE ( Top10MMBtu, [Total MMBtu], 0 )
```

## 5. Temporal / Reporting-Period Comparison Measures

```dax
Prior Year MMBtu =
CALCULATE (
    [Total MMBtu],
    SAMEPERIODLASTYEAR ( dim_date[date] )
)
```

```dax
YoY Energy Change % =
VAR Prev = [Prior Year MMBtu]
RETURN
IF (
    NOT ISBLANK ( Prev ) && Prev > 0,
    DIVIDE ( [Total MMBtu] - Prev, Prev ),
    BLANK ()
)
```
