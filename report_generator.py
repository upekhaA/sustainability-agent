"""
IFRS S2 Climate-Related Disclosures — Report Generator

Generates HTML reports aligned with IFRS S2 (ISSB) requirements:
- Cross-industry metric: GHG emissions (Scope 1, 2, 3)
- Measurement approach (location-based / market-based for Scope 2)
- Emission factors and methodology disclosure
- Period-over-period comparison (when available)

Reference: IFRS S2 paragraphs 29(a), Appendix B

Output: HTML report (can be converted to PDF via browser print or weasyprint)
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from emission_factors import (
    ELECTRICITY_FACTORS,
    GAS_FACTORS,
    FUEL_FACTORS,
    WATER_FACTORS,
    WASTE_FACTORS,
    SCOPE_MAP,
)


REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(exist_ok=True)


def _scope_colour(scope: str) -> str:
    return {
        "Scope 1": "#e74c3c",
        "Scope 2": "#f39c12",
        "Scope 3": "#3498db",
    }.get(scope, "#95a5a6")


def _format_num(val: float, decimals: int = 2) -> str:
    return f"{val:,.{decimals}f}"


def generate_report(
    emission_results: list[dict],
    entity_name: str = "Reporting Entity",
    reporting_period: Optional[str] = None,
    state: str = "SA",
    prior_period: Optional[list[dict]] = None,
    output_path: Optional[str] = None,
) -> str:
    """
    Generate an IFRS S2 aligned HTML emissions report.

    Args:
        emission_results: List of emission calculation outputs from emission_calculator
        entity_name: Name of the reporting entity
        reporting_period: e.g. "FY2025-26 Q3" or auto-derived from data
        state: Australian state for methodology notes
        prior_period: Optional prior period results for comparison
        output_path: Where to save the HTML file
    """

    # --- Aggregate data ---
    scope_totals = {"Scope 1": 0.0, "Scope 2": 0.0, "Scope 3": 0.0}
    category_totals = {}
    line_items_all = []
    suppliers = set()
    period_start = None
    period_end = None

    for result in emission_results:
        suppliers.add(result.get("supplier", "Unknown"))
        bp = result.get("billing_period") or {}
        if bp.get("start"):
            if not period_start or bp["start"] < period_start:
                period_start = bp["start"]
        if bp.get("end"):
            if not period_end or bp["end"] > period_end:
                period_end = bp["end"]

        for item in result.get("line_items", []):
            scope = item.get("scope", "Unknown")
            cat = item.get("category", "unknown")
            kg = item.get("emissions_kg_co2e", 0)

            scope_totals[scope] = scope_totals.get(scope, 0) + kg
            category_totals[cat] = category_totals.get(cat, 0) + kg
            line_items_all.append({**item, "supplier": result.get("supplier", "")})

    total_kg = sum(scope_totals.values())
    total_t = total_kg / 1000

    if not reporting_period and period_start and period_end:
        reporting_period = f"{period_start} to {period_end}"

    # --- Prior period comparison ---
    prior_scope_totals = None
    if prior_period:
        prior_scope_totals = {"Scope 1": 0.0, "Scope 2": 0.0, "Scope 3": 0.0}
        for result in prior_period:
            for item in result.get("line_items", []):
                scope = item.get("scope", "Unknown")
                kg = item.get("emissions_kg_co2e", 0)
                prior_scope_totals[scope] = prior_scope_totals.get(scope, 0) + kg

    # --- Build HTML ---
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>IFRS S2 Climate Disclosure — {entity_name}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    color: #2c3e50; background: #f8f9fa; line-height: 1.6;
    max-width: 1000px; margin: 0 auto; padding: 40px 24px;
  }}
  .header {{
    border-bottom: 3px solid #2c3e50; padding-bottom: 20px; margin-bottom: 32px;
  }}
  .header h1 {{ font-size: 28px; font-weight: 700; }}
  .header .subtitle {{ color: #7f8c8d; font-size: 14px; margin-top: 4px; }}
  .header .standard-ref {{
    display: inline-block; background: #2c3e50; color: white;
    padding: 4px 12px; border-radius: 4px; font-size: 12px;
    font-weight: 600; margin-top: 8px;
  }}
  .meta-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px; margin-bottom: 32px;
  }}
  .meta-card {{
    background: white; border-radius: 8px; padding: 16px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
  }}
  .meta-card .label {{ font-size: 12px; color: #7f8c8d; text-transform: uppercase; letter-spacing: 0.5px; }}
  .meta-card .value {{ font-size: 18px; font-weight: 600; margin-top: 4px; }}

  .section {{ margin-bottom: 36px; }}
  .section h2 {{
    font-size: 20px; font-weight: 600; margin-bottom: 16px;
    padding-bottom: 8px; border-bottom: 1px solid #e0e0e0;
  }}
  .section h3 {{ font-size: 16px; font-weight: 600; margin: 16px 0 8px; }}

  /* Scope summary cards */
  .scope-grid {{
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 24px;
  }}
  .scope-card {{
    background: white; border-radius: 8px; padding: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border-left: 4px solid;
  }}
  .scope-card .scope-name {{ font-size: 14px; font-weight: 600; }}
  .scope-card .scope-desc {{ font-size: 11px; color: #7f8c8d; margin-top: 2px; }}
  .scope-card .scope-value {{ font-size: 24px; font-weight: 700; margin-top: 8px; }}
  .scope-card .scope-unit {{ font-size: 12px; color: #7f8c8d; }}
  .scope-card .scope-change {{ font-size: 12px; margin-top: 4px; }}
  .change-up {{ color: #e74c3c; }}
  .change-down {{ color: #27ae60; }}

  /* Total banner */
  .total-banner {{
    background: #2c3e50; color: white; border-radius: 8px;
    padding: 20px 24px; margin-bottom: 24px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .total-banner .total-label {{ font-size: 16px; }}
  .total-banner .total-value {{ font-size: 32px; font-weight: 700; }}
  .total-banner .total-unit {{ font-size: 14px; opacity: 0.8; }}

  /* Bar chart */
  .bar-chart {{ margin: 16px 0; }}
  .bar-row {{ display: flex; align-items: center; margin-bottom: 8px; }}
  .bar-label {{ width: 100px; font-size: 13px; text-align: right; padding-right: 12px; }}
  .bar-track {{ flex: 1; background: #ecf0f1; border-radius: 4px; height: 28px; position: relative; }}
  .bar-fill {{ height: 100%; border-radius: 4px; display: flex; align-items: center; padding-left: 8px;
    font-size: 12px; color: white; font-weight: 600; min-width: 40px; }}
  .bar-value {{ width: 120px; font-size: 13px; padding-left: 12px; }}

  /* Tables */
  table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 8px;
    overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
  th {{ background: #f1f3f5; text-align: left; padding: 10px 14px; font-size: 12px;
    text-transform: uppercase; letter-spacing: 0.5px; color: #7f8c8d; font-weight: 600; }}
  td {{ padding: 10px 14px; font-size: 13px; border-top: 1px solid #f1f3f5; }}
  tr:hover td {{ background: #f8f9fa; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .scope-badge {{
    display: inline-block; padding: 2px 8px; border-radius: 3px;
    font-size: 11px; font-weight: 600; color: white;
  }}

  /* Methodology */
  .method-grid {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
  }}
  .method-card {{
    background: white; border-radius: 8px; padding: 16px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08); font-size: 13px;
  }}
  .method-card h4 {{ font-size: 14px; margin-bottom: 8px; }}
  .method-card code {{ background: #f1f3f5; padding: 2px 6px; border-radius: 3px; font-size: 12px; }}

  .footnote {{ font-size: 11px; color: #95a5a6; margin-top: 24px; border-top: 1px solid #e0e0e0; padding-top: 12px; }}
  .ifrs-ref {{ font-size: 11px; color: #7f8c8d; font-style: italic; }}

  @media print {{
    body {{ padding: 20px; }}
    .scope-card, .meta-card, .method-card {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>

<div class="header">
  <h1>Climate-Related Financial Disclosures</h1>
  <div class="subtitle">{entity_name} — Greenhouse Gas Emissions Report</div>
  <span class="standard-ref">IFRS S2 — Climate-related Disclosures</span>
</div>

<div class="meta-grid">
  <div class="meta-card">
    <div class="label">Reporting Entity</div>
    <div class="value">{entity_name}</div>
  </div>
  <div class="meta-card">
    <div class="label">Reporting Period</div>
    <div class="value">{reporting_period or 'Not specified'}</div>
  </div>
  <div class="meta-card">
    <div class="label">Jurisdiction</div>
    <div class="value">Australia ({state})</div>
  </div>
  <div class="meta-card">
    <div class="label">Report Generated</div>
    <div class="value">{now}</div>
  </div>
</div>

<!-- ═══════════════════════════════════════════ -->
<!-- IFRS S2 ¶29(a) — GHG Emissions            -->
<!-- ═══════════════════════════════════════════ -->

<div class="section">
  <h2>1. Greenhouse Gas Emissions</h2>
  <p class="ifrs-ref">IFRS S2 ¶29(a) — An entity shall disclose its absolute gross greenhouse gas emissions
  generated during the reporting period, expressed as metric tonnes of CO₂ equivalent, classified as Scope 1, Scope 2, and Scope 3.</p>

  <div class="total-banner">
    <div>
      <div class="total-label">Total GHG Emissions</div>
      <div class="total-unit">All scopes, metric tonnes CO₂-e</div>
    </div>
    <div>
      <div class="total-value">{_format_num(total_t, 4)}</div>
      <div class="total-unit">t CO₂-e</div>
    </div>
  </div>

  <div class="scope-grid">
"""

    scope_descriptions = {
        "Scope 1": "Direct emissions from owned/controlled sources",
        "Scope 2": "Indirect emissions from purchased energy",
        "Scope 3": "Other indirect emissions in the value chain",
    }

    for scope in ["Scope 1", "Scope 2", "Scope 3"]:
        kg = scope_totals.get(scope, 0)
        t = kg / 1000
        colour = _scope_colour(scope)

        change_html = ""
        if prior_scope_totals:
            prior_kg = prior_scope_totals.get(scope, 0)
            if prior_kg > 0:
                pct = ((kg - prior_kg) / prior_kg) * 100
                arrow = "▲" if pct > 0 else "▼"
                cls = "change-up" if pct > 0 else "change-down"
                change_html = f'<div class="scope-change {cls}">{arrow} {abs(pct):.1f}% vs prior period</div>'

        html += f"""
    <div class="scope-card" style="border-left-color: {colour};">
      <div class="scope-name">{scope}</div>
      <div class="scope-desc">{scope_descriptions[scope]}</div>
      <div class="scope-value">{_format_num(t, 4)}</div>
      <div class="scope-unit">t CO₂-e</div>
      {change_html}
    </div>
"""

    html += """
  </div>
"""

    # --- Scope breakdown bar chart ---
    html += """
  <h3>Emissions by Scope</h3>
  <div class="bar-chart">
"""
    for scope in ["Scope 1", "Scope 2", "Scope 3"]:
        kg = scope_totals.get(scope, 0)
        pct = (kg / total_kg * 100) if total_kg > 0 else 0
        colour = _scope_colour(scope)
        html += f"""
    <div class="bar-row">
      <div class="bar-label">{scope}</div>
      <div class="bar-track">
        <div class="bar-fill" style="width: {max(pct, 2):.1f}%; background: {colour};">{pct:.1f}%</div>
      </div>
      <div class="bar-value">{_format_num(kg)} kg</div>
    </div>
"""
    html += "  </div>\n"

    # --- Category breakdown bar chart ---
    if category_totals:
        html += """
  <h3>Emissions by Category</h3>
  <div class="bar-chart">
"""
        cat_colours = {
            "electricity": "#f39c12", "gas": "#e74c3c", "fuel": "#c0392b",
            "water": "#3498db", "waste": "#2ecc71",
        }
        for cat, kg in sorted(category_totals.items(), key=lambda x: -x[1]):
            pct = (kg / total_kg * 100) if total_kg > 0 else 0
            colour = cat_colours.get(cat, "#95a5a6")
            html += f"""
    <div class="bar-row">
      <div class="bar-label">{cat.title()}</div>
      <div class="bar-track">
        <div class="bar-fill" style="width: {max(pct, 2):.1f}%; background: {colour};">{pct:.1f}%</div>
      </div>
      <div class="bar-value">{_format_num(kg)} kg</div>
    </div>
"""
        html += "  </div>\n"

    html += "</div>\n"

    # ═══════════════════════════════════════════
    # IFRS S2 ¶29(a)(i-vi) — Detailed breakdown
    # ═══════════════════════════════════════════

    html += """
<div class="section">
  <h2>2. Detailed Emission Breakdown</h2>
  <p class="ifrs-ref">IFRS S2 ¶29(a)(iv) — An entity shall disclose the categories included within its
  Scope 3 greenhouse gas emissions measurement.</p>

  <table>
    <thead>
      <tr>
        <th>Supplier</th>
        <th>Category</th>
        <th>Consumption</th>
        <th>Unit</th>
        <th>Scope</th>
        <th>Factor</th>
        <th class="num">kg CO₂-e</th>
        <th class="num">t CO₂-e</th>
      </tr>
    </thead>
    <tbody>
"""

    for item in line_items_all:
        scope = item.get("scope", "")
        colour = _scope_colour(scope)
        html += f"""
      <tr>
        <td>{item.get('supplier', '')}</td>
        <td>{item.get('category', '').title()}</td>
        <td class="num">{_format_num(item.get('original_value', 0))}</td>
        <td>{item.get('original_unit', '')}</td>
        <td><span class="scope-badge" style="background:{colour}">{scope}</span></td>
        <td>{item.get('emission_factor', '')} {item.get('emission_factor_unit', '')}</td>
        <td class="num">{_format_num(item.get('emissions_kg_co2e', 0))}</td>
        <td class="num">{_format_num(item.get('emissions_t_co2e', 0), 6)}</td>
      </tr>
"""

    html += f"""
      <tr style="font-weight:700; background:#f1f3f5;">
        <td colspan="6">Total</td>
        <td class="num">{_format_num(total_kg)}</td>
        <td class="num">{_format_num(total_t, 6)}</td>
      </tr>
    </tbody>
  </table>
</div>
"""

    # ═══════════════════════════════════════════
    # IFRS S2 ¶29(a)(ii) — Measurement approach
    # ═══════════════════════════════════════════

    elec_factor = ELECTRICITY_FACTORS.get(state, ELECTRICITY_FACTORS["AU"])

    html += f"""
<div class="section">
  <h2>3. Measurement Approach & Methodology</h2>
  <p class="ifrs-ref">IFRS S2 ¶29(a)(ii) — An entity shall disclose whether it measures its Scope 2
  greenhouse gas emissions using a location-based approach, a market-based approach, or both.</p>

  <div class="method-grid">
    <div class="method-card">
      <h4>Scope 2 — Measurement Approach</h4>
      <p><strong>Location-based</strong> method applied.</p>
      <p>Grid average emission factors used for purchased electricity,
      reflecting the average emissions intensity of the {state} electricity grid.</p>
      <p>Factor: <code>{elec_factor} kg CO₂-e/kWh</code> ({state})</p>
    </div>

    <div class="method-card">
      <h4>Consolidation Approach</h4>
      <p><strong>Operational control</strong> approach applied per GHG Protocol Corporate Standard.</p>
      <p>All facilities under operational control of {entity_name} are included in the boundary.</p>
    </div>

    <div class="method-card">
      <h4>Emission Factors Source</h4>
      <p>Australian <strong>National Greenhouse Accounts (NGA) Factors 2024</strong></p>
      <p>Published by the Department of Climate Change, Energy, the Environment and Water (DCCEEW).</p>
    </div>

    <div class="method-card">
      <h4>Gases Included</h4>
      <p>CO₂, CH₄, N₂O expressed as CO₂ equivalent (CO₂-e) using IPCC AR5 GWP values.</p>
      <p>HFCs, PFCs, SF₆, NF₃ excluded (not material for reported categories).</p>
    </div>
  </div>
</div>
"""

    # ═══════════════════════════════════════════
    # IFRS S2 ¶29(b) — Climate-related targets
    # ═══════════════════════════════════════════

    html += """
<div class="section">
  <h2>4. Emission Factor Reference Table</h2>
  <p class="ifrs-ref">IFRS S2 ¶29(a)(vi) — An entity shall disclose the measurement inputs, assumptions and estimation techniques.</p>

  <table>
    <thead>
      <tr>
        <th>Category</th>
        <th>Scope</th>
        <th>Factor</th>
        <th>Unit</th>
        <th>Source</th>
      </tr>
    </thead>
    <tbody>
"""

    # Electricity by state
    for st, factor in sorted(ELECTRICITY_FACTORS.items()):
        marker = " ✦" if st == state else ""
        html += f"""
      <tr>
        <td>Electricity ({st}){marker}</td>
        <td><span class="scope-badge" style="background:{_scope_colour('Scope 2')}">Scope 2</span></td>
        <td class="num">{factor}</td>
        <td>kg CO₂-e / kWh</td>
        <td>NGA 2024</td>
      </tr>
"""

    # Gas
    for unit, factor in GAS_FACTORS.items():
        html += f"""
      <tr>
        <td>Natural Gas</td>
        <td><span class="scope-badge" style="background:{_scope_colour('Scope 1')}">Scope 1</span></td>
        <td class="num">{factor}</td>
        <td>kg CO₂-e / {unit}</td>
        <td>NGA 2024</td>
      </tr>
"""

    # Fuel
    for fuel, factor in FUEL_FACTORS.items():
        html += f"""
      <tr>
        <td>Fuel ({fuel.title()})</td>
        <td><span class="scope-badge" style="background:{_scope_colour('Scope 1')}">Scope 1</span></td>
        <td class="num">{factor}</td>
        <td>kg CO₂-e / L</td>
        <td>NGA 2024</td>
      </tr>
"""

    # Water
    for wtype, factor in WATER_FACTORS.items():
        html += f"""
      <tr>
        <td>Water ({wtype.title()})</td>
        <td><span class="scope-badge" style="background:{_scope_colour('Scope 3')}">Scope 3</span></td>
        <td class="num">{factor}</td>
        <td>kg CO₂-e / kL</td>
        <td>NGA 2024</td>
      </tr>
"""

    html += """
    </tbody>
  </table>
</div>
"""

    # ═══════════════════════════════════════════
    # Limitations & assurance
    # ═══════════════════════════════════════════

    html += f"""
<div class="section">
  <h2>5. Limitations & Assurance</h2>

  <div class="method-grid">
    <div class="method-card">
      <h4>Data Sources</h4>
      <p>Emissions data derived from supplier invoices processed through automated extraction.
      Data quality is dependent on invoice completeness and OCR accuracy.</p>
      <p>Suppliers: {', '.join(sorted(suppliers))}</p>
    </div>

    <div class="method-card">
      <h4>Scope 3 Coverage</h4>
      <p>Scope 3 currently includes: water supply and waste disposal only.
      Other Scope 3 categories (purchased goods, business travel, employee commuting, etc.)
      are not yet captured and should be considered for future reporting.</p>
    </div>

    <div class="method-card">
      <h4>Exclusions</h4>
      <p>This report covers operational emissions from utility invoices only.
      Fugitive emissions, process emissions, and embodied carbon are not included.</p>
    </div>

    <div class="method-card">
      <h4>Assurance</h4>
      <p>This report has <strong>not been subject to external assurance</strong>.
      IFRS S2 recommends independent verification of GHG emission disclosures.</p>
    </div>
  </div>
</div>

<div class="footnote">
  <p><strong>Standard reference:</strong> This report is prepared with reference to IFRS S2
  <em>Climate-related Disclosures</em> issued by the International Sustainability Standards Board (ISSB).
  Cross-industry metric disclosures follow ¶29(a). Measurement approach per ¶29(a)(ii).
  The GHG Protocol Corporate Accounting and Reporting Standard (Revised Edition) is used for
  Scope classification.</p>
  <p>Report generated on {now}. Emission factors: NGA 2024 (DCCEEW, Australia).</p>
</div>

</body>
</html>
"""

    # Save
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(REPORT_DIR / f"ifrs_s2_report_{timestamp}.html")

    Path(output_path).write_text(html)
    return output_path


if __name__ == "__main__":
    # Demo — import calculator and run with sample data
    from emission_calculator import process_extraction

    samples = [
        {
            "invoice_type": "electricity",
            "supplier": "AGL Energy",
            "billing_period": {"start": "2025-12-01", "end": "2026-02-28"},
            "consumption": [
                {"category": "electricity", "value": 1200, "unit": "kWh", "description": "Peak usage"},
                {"category": "electricity", "value": 650, "unit": "kWh", "description": "Off-peak usage"},
            ],
            "total_cost": {"amount": 450.00, "currency": "AUD"},
            "source_file": "agl_electricity.pdf",
        },
        {
            "invoice_type": "water",
            "supplier": "SA Water",
            "billing_period": {"start": "2025-12-01", "end": "2026-02-28"},
            "consumption": [
                {"category": "water", "value": 45, "unit": "kL", "description": "Water usage"},
            ],
            "total_cost": {"amount": 280.75, "currency": "AUD"},
            "source_file": "sa_water.pdf",
        },
        {
            "invoice_type": "gas",
            "supplier": "AGL Gas",
            "billing_period": {"start": "2025-12-01", "end": "2026-02-28"},
            "consumption": [
                {"category": "gas", "value": 8.5, "unit": "GJ", "description": "Natural gas"},
            ],
            "total_cost": {"amount": 195.00, "currency": "AUD"},
            "source_file": "agl_gas.pdf",
        },
    ]

    emission_results = [process_extraction(s, state="SA") for s in samples]

    path = generate_report(
        emission_results,
        entity_name="Demo Pty Ltd",
        state="SA",
    )
    print(f"✅ Report generated: {path}")
