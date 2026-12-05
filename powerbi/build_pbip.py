"""Generate the Power BI Project (PBIP) for the South African Retail Sales report.

Report-as-code: this script writes the semantic model (TMDL) and the report
(PBIR JSON) so the whole Power BI report lives in Git as readable text.

"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

NAME = "SARetailSales"
ROOT = Path(__file__).resolve().parent
REPORT = ROOT / f"{NAME}.Report"
MODEL = ROOT / f"{NAME}.SemanticModel"
RAW = "https://raw.githubusercontent.com/Khoro2001/sa-retail-sales-dbt/main/data/marts/"
S = "https://developer.microsoft.com/json-schemas/fabric"
NS = uuid.UUID("5a1e2f90-7c3b-4d8e-9f12-a6b7c8d9e0f1")


def gid(*parts: str) -> str:
    """Stable GUID so regenerating the project produces no noise in Git diffs."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def write(path: Path, content) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(content, str):
        content = json.dumps(content, indent=2, ensure_ascii=False)
    path.write_text(content + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Semantic model (TMDL)
# ---------------------------------------------------------------------------
TABLES = {
    "dim_retailer_type": [("retailer_type_code", "string"), ("retailer_type", "string"), ("short_name", "string"),
                          ("sort_order", "int64"), ("is_total", "boolean")],
    "dim_month": [("month_end", "dateTime"), ("year", "int64"), ("quarter", "string"), ("month_number", "int64"),
                  ("month_name", "string"), ("month_label", "string"), ("is_december", "boolean"),
                  ("is_festive_season", "boolean")],
    "fct_retail_sales_monthly": [("retailer_type_code", "string"), ("month_end", "dateTime"), ("sales_current_rm", "double"),
                                 ("sales_constant_rm", "double"), ("sales_current_sa_rm", "double"),
                                 ("sales_constant_sa_rm", "double"), ("implied_price_index", "double"),
                                 ("real_growth_yoy_pct", "double"), ("nominal_growth_yoy_pct", "double"),
                                 ("real_growth_mom_sa_pct", "double"), ("retail_price_inflation_pct", "double"),
                                 ("share_of_total_pct", "double")],
    "mart_retail_latest_kpis": [("retailer_type_code", "string"), ("latest_month", "dateTime"), ("sales_current_rm", "double"),
                                ("real_growth_yoy_pct", "double"), ("real_growth_mom_sa_pct", "double"),
                                ("retail_price_inflation_pct", "double"), ("share_of_total_pct", "double"),
                                ("real_growth_3m_yoy_pct", "double"), ("real_growth_ytd_pct", "double")],
    "mart_retail_annual": [("retailer_type_code", "string"), ("year", "int64"), ("sales_current_rm", "double"),
                           ("sales_constant_rm", "double"), ("real_growth_pct", "double"),
                           ("nominal_growth_pct", "double"), ("december_share_pct", "double")],
}
M_TYPES = {"string": "type text", "int64": "Int64.Type", "double": "type number", "dateTime": "type date",
           "boolean": "type logical"}
FORMATS = {"month_end": "mmm yyyy", "latest_month": "mmm yyyy", "year": "0", "sales_current_rm": "#,0",
           "sales_constant_rm": "#,0", "sales_current_sa_rm": "#,0", "sales_constant_sa_rm": "#,0"}
SORT_BY = {("dim_month", "month_label"): "month_end", ("dim_retailer_type", "short_name"): "sort_order",
           ("dim_retailer_type", "retailer_type"): "sort_order"}

F, K, A, R = "fct_retail_sales_monthly", "mart_retail_latest_kpis", "mart_retail_annual", "dim_retailer_type"
NOT_TOTAL = 'IF ( SELECTEDVALUE ( dim_retailer_type[retailer_type_code] ) = "TOTAL", BLANK (), {} )'
TOTAL_ONLY = 'CALCULATE ( {}, dim_retailer_type[retailer_type_code] = "TOTAL" )'
MEASURES = {
    F: [
        ("Sales R bn", "DIVIDE ( SUM ( fct_retail_sales_monthly[sales_current_rm] ), 1000 )", "0.0"),
        ("Real Sales SA R bn", "DIVIDE ( SUM ( fct_retail_sales_monthly[sales_constant_sa_rm] ), 1000 )", "0.0"),
        ("Real Sales Actual R bn", "DIVIDE ( SUM ( fct_retail_sales_monthly[sales_constant_rm] ), 1000 )", "0.0"),
        ("Real Growth YoY", "AVERAGE ( fct_retail_sales_monthly[real_growth_yoy_pct] )", "0.0"),
        ("Retail Price Inflation", "AVERAGE ( fct_retail_sales_monthly[retail_price_inflation_pct] )", "0.0"),
        ("Growth Colour", 'IF ( [Real Growth YoY] < 0, "#D64545", "#2A7F8E" )', None),
    ],
    K: [
        ("Latest Sales R bn", TOTAL_ONLY.format("DIVIDE ( SUM ( mart_retail_latest_kpis[sales_current_rm] ), 1000 )"), "0.0"),
        ("Latest Real Growth", TOTAL_ONLY.format("AVERAGE ( mart_retail_latest_kpis[real_growth_yoy_pct] )"), "0.0"),
        ("Latest Real Growth 3m", TOTAL_ONLY.format("AVERAGE ( mart_retail_latest_kpis[real_growth_3m_yoy_pct] )"), "0.0"),
        ("Latest Real Growth YTD", TOTAL_ONLY.format("AVERAGE ( mart_retail_latest_kpis[real_growth_ytd_pct] )"), "0.0"),
        ("Latest Price Inflation", TOTAL_ONLY.format("AVERAGE ( mart_retail_latest_kpis[retail_price_inflation_pct] )"), "0.0"),
        ("Growth by Type", NOT_TOTAL.format("AVERAGE ( mart_retail_latest_kpis[real_growth_yoy_pct] )"), "0.0"),
        ("Share of Sales", NOT_TOTAL.format("AVERAGE ( mart_retail_latest_kpis[share_of_total_pct] )"), "0.0"),
        ("Type Growth Colour", 'IF ( [Growth by Type] < 0, "#D64545", "#2E9E5B" )', None),
    ],
    A: [
        ("Annual Real Growth", "AVERAGE ( mart_retail_annual[real_growth_pct] )", "0.0"),
        ("December Share Latest Year",
         NOT_TOTAL.format("CALCULATE ( AVERAGE ( mart_retail_annual[december_share_pct] ), mart_retail_annual[year] = "
                          "CALCULATE ( MAX ( mart_retail_annual[year] ), ALL ( mart_retail_annual ) ) )"), "0.0"),
    ],
}
RELATIONSHIPS = [(F, "retailer_type_code", R, "retailer_type_code"), (F, "month_end", "dim_month", "month_end"),
                 (K, "retailer_type_code", R, "retailer_type_code"), (A, "retailer_type_code", R, "retailer_type_code")]


def q(name: str) -> str:
    return f"'{name}'" if any(c in name for c in " %()-") else name


def table_tmdl(table: str, cols: list[tuple[str, str]]) -> str:
    t = "\t"
    out = [f"table {table}", f"{t}lineageTag: {gid(table)}", ""]
    for mname, expr, fmt in MEASURES.get(table, []):
        out.append(f"{t}measure {q(mname)} = {expr}")
        if fmt:
            out.append(f"{t*2}formatString: {fmt}")
        out.append(f"{t*2}lineageTag: {gid(table, 'm', mname)}")
        out.append("")
    for col, dtype in cols:
        out.append(f"{t}column {col}")
        out.append(f"{t*2}dataType: {dtype}")
        if col in FORMATS:
            out.append(f"{t*2}formatString: {FORMATS[col]}")
        out.append(f"{t*2}lineageTag: {gid(table, col)}")
        out.append(f"{t*2}summarizeBy: none")
        out.append(f"{t*2}sourceColumn: {col}")
        if (table, col) in SORT_BY:
            out.append(f"{t*2}sortByColumn: {SORT_BY[(table, col)]}")
        out.append("")
        out.append(f"{t*2}annotation SummarizationSetBy = User")
        out.append("")
    names = ", ".join(f'"{c}"' for c, _ in cols)
    types = ", ".join(f'{{"{c}", {M_TYPES[d]}}}' for c, d in cols)
    m = [
        "let",
        f'    Source = Csv.Document(Web.Contents("{RAW}{table}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        f"    Selected = Table.SelectColumns(Promoted, {{{names}}}, MissingField.UseNull),",
        "    Blanks = Table.ReplaceValue(Selected, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(Selected)),",
        f'    Typed = Table.TransformColumnTypes(Blanks, {{{types}}}, "en-US")',
        "in",
        "    Typed",
    ]
    out.append(f"{t}partition {table} = m")
    out.append(f"{t*2}mode: import")
    out.append(f"{t*2}source =")
    out.extend(f"{t*4}{line}" for line in m)
    out.append("")
    return "\n".join(out)


def build_model() -> None:
    write(MODEL / "definition.pbism", {
        "$schema": f"{S}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}})
    write(MODEL / ".platform", {
        "$schema": f"{S}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid("model")}})
    d = MODEL / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    refs = "\n".join(f"ref table {t}" for t in TABLES)
    write(d / "model.tmdl",
          "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
          "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
          "annotation PBI_QueryOrder = " + json.dumps(list(TABLES)) + "\n\n"
          f"{refs}\n")
    for table, cols in TABLES.items():
        write(d / "tables" / f"{table}.tmdl", table_tmdl(table, cols))
    rels = [f"relationship {gid('rel', f, fc)}\n\tfromColumn: {f}.{fc}\n\ttoColumn: {t}.{tc}\n"
            for f, fc, t, tc in RELATIONSHIPS]
    write(d / "relationships.tmdl", "\n".join(rels))


# ---------------------------------------------------------------------------
# Report (PBIR)
# ---------------------------------------------------------------------------
def lit(v) -> dict:
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def col(table: str, column: str) -> dict:
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}},
            "queryRef": f"{table}.{column}", "nativeQueryRef": column}


def measure(table: str, name: str) -> dict:
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
            "queryRef": f"{table}.{name}", "nativeQueryRef": name}


def title(text: str) -> dict:
    return {"title": [{"properties": {"show": lit(True), "text": lit(text)}}]}


def visual(name, vtype, x, y, w, h, roles: dict, heading=None, objects=None, z=0):
    v = {"visualType": vtype,
         "query": {"queryState": {role: {"projections": projs} for role, projs in roles.items()}},
         "drillFilterOtherVisuals": True}
    if objects:
        v["objects"] = objects
    if heading:
        v["visualContainerObjects"] = title(heading)
    return name, {
        "$schema": f"{S}/item/report/definition/visualContainer/1.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": v,
    }


def slicer(name, x, y, w, h, table, column, heading):
    return visual(name, "slicer", x, y, w, h, {"Values": [col(table, column)]}, heading,
                  objects={"data": [{"properties": {"mode": lit("Dropdown")}}]})


def card(name, x, y, w, h, table, m, heading):
    return visual(name, "card", x, y, w, h, {"Values": [measure(table, m)]}, heading)


def colour_rule(table, colour_measure, prop="fill", obj="dataPoint", metadata=None):
    sel = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
    if metadata:
        sel["metadata"] = metadata
    return {obj: [{"properties": {prop: {"solid": {"color": {"expr": {"Measure": {
        "Expression": {"SourceRef": {"Entity": table}}, "Property": colour_measure}}}}}}, "selector": sel}]}


MONTH = col("dim_month", "month_label")
TYPE = col(R, "short_name")


def type_slicer(name):
    return slicer(name, 20, 16, 300, 64, R, "short_name", "Retailer type")


def year_slicer(name, x=336):
    return slicer(name, x, 16, 220, 64, "dim_month", "year", "Year")


PAGES = {
    "overview": ("Overview", [
        type_slicer("slicerType"), year_slicer("slicerYear"),
        card("cardSales", 572, 16, 132, 64, K, "Latest Sales R bn", "Sales R bn"),
        card("cardGrowth", 712, 16, 132, 64, K, "Latest Real Growth", "Real growth %"),
        card("cardGrowth3m", 852, 16, 132, 64, K, "Latest Real Growth 3m", "3-month %"),
        card("cardYtd", 992, 16, 132, 64, K, "Latest Real Growth YTD", "Year to date %"),
        card("cardPrice", 1132, 16, 128, 64, K, "Latest Price Inflation", "Price inflation %"),
        visual("colGrowth", "clusteredColumnChart", 20, 96, 1240, 300,
               {"Category": [MONTH], "Y": [measure(F, "Real Growth YoY")]},
               "Real sales growth, % year on year", objects=colour_rule(F, "Growth Colour")),
        visual("lineSales", "lineChart", 20, 412, 1240, 288,
               {"Category": [MONTH], "Y": [measure(F, "Real Sales Actual R bn"), measure(F, "Real Sales SA R bn")]},
               "Sales at constant prices, R billion: actual vs seasonally adjusted"),
    ]),
    "types": ("Retailer types", [
        visual("barTypeGrowth", "clusteredBarChart", 20, 20, 620, 680,
               {"Category": [TYPE], "Y": [measure(K, "Growth by Type")]},
               "Real growth by retailer type, latest month (%)", objects=colour_rule(K, "Type Growth Colour")),
        visual("donutShare", "donutChart", 660, 20, 600, 680,
               {"Category": [TYPE], "Y": [measure(K, "Share of Sales")]},
               "Share of total retail sales, latest month (%)"),
    ]),
    "prices": ("Prices & seasonality", [
        type_slicer("slicerTypePrices"), year_slicer("slicerYearPrices"),
        visual("linePrice", "lineChart", 20, 96, 1240, 300,
               {"Category": [MONTH], "Y": [measure(F, "Retail Price Inflation")]},
               "Retail price inflation: implied price index, % year on year"),
        visual("barDecember", "clusteredBarChart", 20, 412, 1240, 288,
               {"Category": [TYPE], "Y": [measure(A, "December Share Latest Year")]},
               "Share of the latest full year's sales made in December (%); an average month is 8.3%"),
    ]),
    "annual": ("Annual growth", [
        visual("matrixAnnual", "pivotTable", 20, 20, 1240, 680,
               {"Rows": [TYPE], "Columns": [col(A, "year")], "Values": [measure(A, "Annual Real Growth")]},
               "Annual real growth by retailer type (%)"),
    ]),
}


def build_report() -> None:
    write(REPORT / "definition.pbir", {
        "$schema": f"{S}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    write(REPORT / ".platform", {
        "$schema": f"{S}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid("report")}})
    d = REPORT / "definition"
    write(d / "version.json", {"$schema": f"{S}/item/report/definition/versionMetadata/1.0.0/schema.json",
                               "version": "2.0.0"})
    theme = json.loads((ROOT / "theme.json").read_text())
    write(REPORT / "StaticResources" / "RegisteredResources" / "SARetailSales.json", theme)
    write(REPORT / "StaticResources" / "SharedResources" / "BaseThemes" / "CY24SU10.json",
          {"name": "CY24SU10", "dataColors": theme["dataColors"], "foreground": "#252423",
           "background": "#FFFFFF", "tableAccent": theme["tableAccent"]})
    write(d / "report.json", {
        "$schema": f"{S}/item/report/definition/report/1.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"},
            "customTheme": {"name": "SARetailSales.json", "reportVersionAtImport": "5.61",
                            "type": "RegisteredResources"}},
        "layoutOptimization": "None",
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "SARetailSales.json", "path": "SARetailSales.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    })
    write(d / "pages" / "pages.json", {"$schema": f"{S}/item/report/definition/pagesMetadata/1.0.0/schema.json",
                                       "pageOrder": list(PAGES), "activePageName": "overview"})
    for page, (display, visuals) in PAGES.items():
        write(d / "pages" / page / "page.json", {
            "$schema": f"{S}/item/report/definition/page/1.0.0/schema.json",
            "name": page, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280})
        for i, (vname, body) in enumerate(visuals):
            body["position"]["z"] = i * 1000
            body["position"]["tabOrder"] = i * 1000
            write(d / "pages" / page / "visuals" / vname / "visual.json", body)


def main() -> None:
    for folder in (REPORT, MODEL):
        if folder.exists():
            shutil.rmtree(folder)
    build_model()
    build_report()
    write(ROOT / f"{NAME}.pbip", {
        "$schema": f"{S}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    write(ROOT / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print("Power BI project written to", ROOT / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
