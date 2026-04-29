"""
CrossTax AI — Pre-filing Tax Decision Support System
Cross-border SMEs operating across Mainland China, Hong Kong, and the United States.

Run:
    pip install flask
    python3 crosstax_app_final.py
Then open http://127.0.0.1:5051

Improved UI layout (3-row grid), Insights & Advisory tab, dynamic results.
"""

from __future__ import annotations

from flask import Flask, request, render_template_string, session, redirect, url_for
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)

# ---------------------------------------------------------------------------
# AI Tax Decision Engine (unchanged)
# ---------------------------------------------------------------------------

def run_simulation(inputs: dict) -> dict:
    # ---- constants ----
    USD_TO_HKD = 7.8
    USD_TO_RMB = 7.2
    US_FEDERAL_RATE = 0.21
    CN_WHT_RATE = 0.05          # simplified dividend WHT on China→HK repatriation
    US_STATE_RATES = {"CA": 0.0884, "NY": 0.0725, "IL": 0.095,
                      "TX": 0.0, "WA": 0.0, "other": 0.05, "none": 0.0}

    # ---- risk assessment (unchanged logic) ----
    us_risk = "low"
    if inputs.get("us_inventory") == "yes" or inputs.get("us_employees") == "yes":
        us_risk = "high"
    elif inputs.get("us_customer_ratio") == "high":
        us_risk = "medium"

    tp_risk = "high" if (inputs.get("manufacturing_location") == "China" and inputs.get("invoicing_entity") == "HK") else "low"

    overall_risk = "low"
    if us_risk == "high" or tp_risk == "high":
        overall_risk = "high"
    elif us_risk == "medium" or tp_risk == "medium":
        overall_risk = "medium"

    # ---- IP-driven profit allocation ----
    ip_loc = inputs.get("ip_location", "HK")
    mfg_loc = inputs.get("manufacturing_location", "China")

    if ip_loc == "China":
        # IP in China ⇒ China keeps at least 70 %
        scenarios = {
            "A": {"tax_burden": "low",    "risk": "high",     "profit_allocation": {"HK": 20, "China": 75, "US": 5}},
            "B": {"tax_burden": "medium", "risk": "low",      "profit_allocation": {"HK": 15, "China": 75, "US": 10}},
            "C": {"tax_burden": "high",   "risk": "very low", "profit_allocation": {"HK": 10, "China": 80, "US": 10}},
        }
    elif ip_loc == "US":
        # IP in US ⇒ US dominant
        scenarios = {
            "A": {"tax_burden": "low",    "risk": "high",     "profit_allocation": {"HK": 25, "China": 20, "US": 55}},
            "B": {"tax_burden": "medium", "risk": "low",      "profit_allocation": {"HK": 15, "China": 25, "US": 60}},
            "C": {"tax_burden": "high",   "risk": "very low", "profit_allocation": {"HK": 10, "China": 25, "US": 65}},
        }
    else:
        # IP in HK (default) — adjust if TP risk is high
        if tp_risk == "high":
            # Manufacturing in China + HK invoicing ⇒ tone down HK share to stay defensible
            scenarios = {
                "A": {"tax_burden": "low",    "risk": "high",     "profit_allocation": {"HK": 55, "China": 40, "US": 5}},
                "B": {"tax_burden": "medium", "risk": "low",      "profit_allocation": {"HK": 45, "China": 45, "US": 10}},
                "C": {"tax_burden": "high",   "risk": "very low", "profit_allocation": {"HK": 35, "China": 55, "US": 10}},
            }
        else:
            scenarios = {
                "A": {"tax_burden": "low",    "risk": "high",     "profit_allocation": {"HK": 70, "China": 25, "US": 5}},
                "B": {"tax_burden": "medium", "risk": "low",      "profit_allocation": {"HK": 50, "China": 40, "US": 10}},
                "C": {"tax_burden": "high",   "risk": "very low", "profit_allocation": {"HK": 40, "China": 50, "US": 10}},
            }

    # ---- recommendation ----
    risk_tolerance = inputs.get("risk_tolerance", "medium")
    if overall_risk == "high":
        recommended = "B"
    elif risk_tolerance == "low":
        recommended = "C"
    elif risk_tolerance == "high":
        recommended = "A"
    else:
        recommended = "B"

    summary = (
        "Scenario A offers the lowest tax burden but carries high risk. "
        "Scenario B presents a balanced approach with low risk. "
        "Scenario C is ultra‑conservative with very low risk but a higher tax cost. "
        f"Based on your risk profile, Scenario {recommended} is recommended."
    )

    # ---- key insights ----
    key_insights = []
    rec_text = f"✅ <b>Recommended Scenario: {recommended}</b> ({'Aggressive' if recommended=='A' else 'Balanced' if recommended=='B' else 'Conservative'}) — aligns with your risk tolerance and current structure."
    key_insights.append(rec_text)

    if overall_risk == "high":
        key_insights.append("⚠️ <b>Overall Risk: High</b> — Pay close attention to US nexus and/or transfer pricing exposure.")
    elif overall_risk == "medium":
        key_insights.append("🟡 <b>Overall Risk: Medium</b> — Manageable, but some areas need monitoring.")
    else:
        key_insights.append("🟢 <b>Overall Risk: Low</b> — Your structure is relatively safe under current indicators.")

    if us_risk == "high":
        key_insights.append("📌 <b>Main concern:</b> US inventory/employees create significant US tax nexus.")
        us_state = inputs.get("us_state", "none")
        if us_state not in ("none", "TX", "WA"):
            state_label = {"CA": "California", "NY": "New York", "IL": "Illinois", "other": "Other"}.get(us_state, us_state)
            state_pct = US_STATE_RATES.get(us_state, 0.05)
            key_insights.append(f"🏛️ <b>State tax exposure:</b> {state_label} adds ~{state_pct*100:.2f}% on top of 21% federal rate.")
    elif us_risk == "medium":
        key_insights.append("📌 <b>Note:</b> High US customer share may trigger economic nexus.")
    if tp_risk == "high":
        key_insights.append("🔁 <b>Transfer pricing risk detected:</b> China manufacturing + HK invoicing needs robust documentation.")

    strategy_map = {"minimize_tax": "minimize tax", "balanced": "a balanced approach", "compliance_first": "prioritize compliance"}
    key_insights.append(f"💡 <b>Your strategy:</b> {strategy_map.get(inputs.get('strategy', 'balanced'), 'balanced')}. Consider strengthening substance in key entities.")

    advisory_sections = generate_advisory_sections(inputs, us_risk, tp_risk, overall_risk, risk_tolerance, recommended, scenarios)

    # ---- numeric tax calculations ----
    rev_map = {"under_500k": 350000, "500k_2m": 1250000, "2m_5m": 3500000, "5m_10m": 7500000, "over_10m": 15000000}
    revenue = rev_map.get(inputs.get("annual_revenue", "2m_5m"), 3500000)

    # US combined rate
    us_state_key = inputs.get("us_state", "none")
    state_rate = US_STATE_RATES.get(us_state_key, 0.0)
    if us_risk == "high":
        us_combined_rate = US_FEDERAL_RATE + state_rate - (US_FEDERAL_RATE * state_rate)
    else:
        us_combined_rate = US_FEDERAL_RATE   # no nexus ⇒ federal only (theoretical)

    for code, s in scenarios.items():
        alloc = s["profit_allocation"]
        hk_profit = revenue * alloc["HK"] / 100
        cn_profit = revenue * alloc["China"] / 100
        us_profit = revenue * alloc["US"] / 100

        # HK two-tier profits tax
        hk_profit_hkd = hk_profit * USD_TO_HKD
        if hk_profit_hkd <= 2_000_000:
            hk_tax_hkd = hk_profit_hkd * 0.0825
        else:
            hk_tax_hkd = 2_000_000 * 0.0825 + (hk_profit_hkd - 2_000_000) * 0.165
        hk_tax = hk_tax_hkd / USD_TO_HKD

        # China CIT with small-profit enterprise check
        cn_profit_rmb = cn_profit * USD_TO_RMB
        if cn_profit_rmb <= 3_000_000:
            cn_tax_rmb = cn_profit_rmb * 0.05      # qualified small & low-profit
        else:
            cn_tax_rmb = cn_profit_rmb * 0.25       # standard CIT
        cn_tax_cit = cn_tax_rmb / USD_TO_RMB

        # China→HK dividend WHT (simplified repatriation friction)
        cn_wht = cn_profit * CN_WHT_RATE
        cn_tax = cn_tax_cit + cn_wht

        # US tax
        us_tax = us_profit * us_combined_rate

        total_tax = hk_tax + cn_tax + us_tax
        eff_rate = (total_tax / revenue * 100) if revenue > 0 else 0

        s["numbers"] = {
            "revenue": revenue,
            "hk_profit": hk_profit, "cn_profit": cn_profit, "us_profit": us_profit,
            "hk_tax": hk_tax, "cn_tax": cn_tax, "us_tax": us_tax,
            "total_tax": total_tax, "effective_rate": round(eff_rate, 1),
        }

    best_rate = min(s["numbers"]["effective_rate"] for s in scenarios.values())
    worst_rate = max(s["numbers"]["effective_rate"] for s in scenarios.values())
    rec_rate = scenarios[recommended]["numbers"]["effective_rate"]
    rec_tax = scenarios[recommended]["numbers"]["total_tax"]
    savings = max(s["numbers"]["total_tax"] for s in scenarios.values()) - rec_tax

    risk_count_high = sum(1 for r in [overall_risk, us_risk, tp_risk] if r == "high")
    risk_count_med = sum(1 for r in [overall_risk, us_risk, tp_risk] if r == "medium")

    kpi = {
        "optimal_rate": f"{best_rate}%",
        "recommended_rate": f"{rec_rate}%",
        "potential_savings": f"US${savings:,.0f}",
        "risk_summary": f"{risk_count_high} high · {risk_count_med} medium",
        "revenue_display": f"US${revenue:,.0f}",
    }

    return {
        "scenarios": scenarios,
        "recommended": recommended,
        "overall_risk": overall_risk,
        "us_risk": us_risk,
        "tp_risk": tp_risk,
        "comparison_summary": summary,
        "key_insights": key_insights,
        "advisory_sections": advisory_sections,
        "kpi": kpi,
    }


def generate_advisory_sections(inputs, us_risk, tp_risk, overall_risk, risk_tolerance, recommended, scenarios):
    sections = []

    # 1. Key Risk Drivers
    drivers = []
    if us_risk == "high":
        if inputs.get("us_inventory") == "yes" and inputs.get("us_employees") == "yes":
            drivers.append("You maintain inventory and have employees/offices in the United States. This creates significant US tax nexus, potentially triggering federal and state filing obligations.")
        elif inputs.get("us_inventory") == "yes":
            drivers.append("Storing inventory in the US (e.g., Amazon FBA) can create physical presence that leads to income tax nexus or sales tax collection duties.")
        elif inputs.get("us_employees") == "yes":
            drivers.append("Having US‑based employees or an office can constitute a permanent establishment, requiring US tax registration and profit attribution.")
    elif us_risk == "medium":
        if inputs.get("us_customer_ratio") == "high":
            drivers.append("Although you lack physical US assets, a high proportion of US customers may still create economic nexus, especially for sales & use tax or state‑level income tax.")

    if tp_risk == "high":
        drivers.append("Manufacturing is located in China while the contracting/invoicing entity is in Hong Kong. This structure attracts transfer pricing scrutiny as tax authorities may allege that profits are artificially shifted out of the manufacturing jurisdiction.")

    if not drivers:
        drivers.append("The current setup does not exhibit high‑risk flags. However, routine compliance with arm's‑length pricing and documentation requirements remains essential.")

    content = "\n".join(f"• {d}" for d in drivers)
    summary_text = "Transfer pricing exposure due to China manufacturing + HK invoicing" if tp_risk == "high" else "No critical red flags identified"
    sections.append({"title": "Key Risk Drivers", "summary": summary_text, "content": content})

    # 2. Trade-off Analysis
    trade_off = (
        "In the tax efficiency–risk spectrum:\n"
        "• Scenario A occupies the low‑tax / high‑risk quadrant. It maximizes profit allocation to low‑tax Hong Kong, but demands robust substance and exposes the group to transfer pricing and nexus challenges.\n"
        "• Scenario B lies in the medium‑tax / low‑risk zone, distributing profits more evenly and aligning with common industry benchmarks. It offers a sustainable middle path.\n"
        "• Scenario C is positioned at the high‑tax / very‑low‑risk extreme. Profits closely follow the location of value creation – manufacturing in China, market in the US – resulting in near‑zero audit friction but a higher effective tax rate.\n"
        "Generally, a lower tax burden comes with heightened regulatory exposure; the optimal point depends on the company's risk appetite and operational facts."
    )
    sections.append({"title": "Tax Burden vs. Risk Trade‑off", "summary": "Scenario A is aggressive (low tax / high risk), B balanced, C conservative (high tax / very low risk).", "content": trade_off})

    # 3. Scenario Interpretation
    interpretation = (
        "• Scenario A (Aggressive) – Suitable for groups with high risk tolerance and strong economic substance in Hong Kong (real offices, key decision‑makers). It delivers the lowest tax leakage but requires rigorous documentation and defense readiness.\n"
        "• Scenario B (Balanced) – The pragmatic choice for most SMEs. It acknowledges that value is created across multiple jurisdictions and allocates profits accordingly. This reduces TP risks while still benefiting from Hong Kong's lower corporate tax rate.\n"
        "• Scenario C (Conservative) – Ideal for pre‑IPO companies, regulated industries, or owners who prioritise peace of mind. The allocation mirrors the functional profile almost exactly, virtually eliminating re‑characterization risks."
    )
    sections.append({"title": "Scenario Interpretation", "summary": "A → aggressive, B → balanced, C → conservative. Real‑world use cases explained.", "content": interpretation})

    # 4. Recommendation Rationale
    if recommended == "A":
        rationale = (
            "Your risk tolerance is high, and you are willing to accept greater compliance complexity for maximum tax efficiency. "
            "Scenario A channels the majority of profits to Hong Kong, which is permissible only if the HK entity has genuine economic substance "
            "(e.g., strategic management, key supplier negotiations, intellectual property development). Make sure your transfer pricing documentation "
            "substantiates these functions."
        )
        summary_text = "High risk tolerance → maximize tax efficiency via HK profit allocation."
    elif recommended == "B":
        if overall_risk == "high":
            rationale = (
                "Although your risk tolerance might not be extremely low, the factual setup has already generated high overall risk indicators "
                "(US nexus or transfer‑pricing exposure). For this reason, Scenario B is recommended as a safe‑harbour. "
                "It reduces compliance risk to a manageable level while preserving a reasonable share of Hong Kong‑sourced profit."
            )
            summary_text = "High overall risk forces a balanced approach despite risk appetite."
        else:
            rationale = (
                "Your moderate risk appetite calls for a balanced approach. Scenario B reflects a sensible allocation of profits "
                "that can be defended under the arm's‑length principle. It leverages Hong Kong's tax advantages without "
                "aggressively concentrating profits there, thus keeping audit risks low."
            )
            summary_text = "Moderate risk → balanced profit allocation recommended."
    else:
        rationale = (
            "Because you prioritise compliance and have a low risk tolerance, Scenario C is the natural fit. "
            "It places the largest profit share in China (where most value‑adding activities occur) and a fair return in the US market. "
            "While the overall tax burden is higher, the arrangement is highly defensible and provides near‑immunity against tax authority challenges."
        )
        summary_text = "Low risk tolerance → conservative allocation, maximum compliance."
    sections.append({"title": "Recommendation Rationale", "summary": summary_text, "content": rationale})

    # 5. Strategic Suggestions
    suggestions = []
    if inputs.get("invoicing_entity") == "HK" and inputs.get("manufacturing_location") == "China":
        suggestions.append("• Strengthen Hong Kong's economic substance: hire qualified staff, lease dedicated office space, and hold board meetings in Hong Kong. This reinforces the HK entity as a principal, not a conduit.")
    if inputs.get("us_inventory") == "yes":
        suggestions.append("• Review US inventory strategy: consider using a third‑party logistics provider (3PL) to mitigate physical nexus, or ensure full compliance with sales tax registration in relevant states.")
    if inputs.get("us_employees") == "yes":
        suggestions.append("• Document the precise activities of US personnel. Where possible, limit their roles to auxiliary or preparatory functions to avoid triggering a taxable permanent establishment.")
    if not suggestions:
        suggestions.append("• Maintain intercompany agreements and contemporaneous transfer pricing documentation to evidence arm's‑length pricing for all cross‑border transactions.")
        suggestions.append("• Conduct an annual tax health check to capture changes in business model, revenue mix, or international tax rules affecting your structure.")

    content = "\n".join(suggestions)
    summary_text = "Strengthen HK substance, review US inventory/employee roles, maintain documentation." if suggestions else "Routine compliance and annual health checks advised."
    sections.append({"title": "Strategic Suggestions", "summary": summary_text, "content": content})

    # 6. Assumptions & Limitations
    limitations = (
        "• This analysis is based on simplified structural inputs and does not incorporate detailed financial data, contractual terms, or the specifics of tax treaties.\n"
        "• Actual tax outcomes depend on a full functional and risk analysis, local regulations, and the evolving practice of tax authorities in each jurisdiction.\n"
        "• The tool provides directional, pre‑filing decision support and should not be regarded as formal tax advice. "
        "A qualified tax professional should be consulted before implementing any cross‑border structure."
    )
    sections.append({"title": "Assumptions & Limitations", "summary": "Simplified model; not formal tax advice; consult a professional.", "content": limitations})

    return sections


# ---------------------------------------------------------------------------
# HTML & CSS (3‑row layout, proper spacing) — FIXED STYLES FOR TAX BREAKDOWN AND RISK ANALYSIS
# ---------------------------------------------------------------------------

BASE_CSS = """
<style>
 :root {
   --bg:#FAFCFB; --panel:#FFFFFF; --ink:#1A2F2A; --mut:#5F6B64;
   --acc:#0D9488; --acc2:#0F766E;
   --green:#059669; --yellow:#CA8A04; --red:#DC2626;
   --card-radius:16px;
 }
 *{box-sizing:border-box}
 body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;
      background: linear-gradient(135deg, #FAFCFB 0%, #F0F7F4 40%, #F5FAF7 100%);
      background-size: 400% 400%;
      animation: gradientBG 15s ease infinite;
      color:var(--ink); min-height:100vh;
      font-size:16px;}
 @keyframes gradientBG {
   0% { background-position: 0% 50%; }
   50% { background-position: 100% 50%; }
   100% { background-position: 0% 50%; }
 }
 .wrap{max-width:1100px;margin:0 auto;padding:32px 24px 80px;}
 header{display:flex;align-items:center;justify-content:space-between;margin-bottom:32px}
 .brand{font-weight:700;font-size:24px;letter-spacing:.3px;position:relative;overflow:hidden;}
 .brand span{background:linear-gradient(90deg,var(--acc),var(--acc2),var(--acc),var(--acc2));background-size:200% auto;
            -webkit-background-clip:text;color:transparent;animation: shimmer 3s linear infinite;}
 @keyframes shimmer {
   0% { background-position: 0% center; }
   100% { background-position: 200% center; }
 }
 .brand::after {
   content: '';
   position: absolute;
   top: 0;
   left: -100%;
   width: 100%;
   height: 100%;
   background: linear-gradient(90deg, transparent, rgba(13,148,136,0.06), transparent);
   animation: swipe 4s ease-in-out infinite;
 }
 @keyframes swipe {
   0% { left: -100%; }
   50% { left: 100%; }
   100% { left: 100%; }
 }
 nav{display:flex;align-items:center;gap:20px;}
 nav a{color:var(--mut);text-decoration:none;font-size:15px;font-weight:500}
 nav a:hover{color:var(--ink)}
 h1{font-size:34px;margin:0 0 12px;font-weight:700}
 h2{font-size:22px;margin:28px 0 14px;font-weight:600}
 h3{margin:0 0 8px;font-size:18px;font-weight:600}
 p{line-height:1.6;color:#3D5A50}
 .card{background:var(--panel);border:1px solid #D5E5E0;border-radius:var(--card-radius);padding:24px;margin:20px 0;
       box-shadow:0 2px 8px rgba(0,0,0,.04)}
 .grid{display:grid;gap:20px}
 .grid.cols-2{grid-template-columns:repeat(2,1fr)}
 .grid.cols-3{grid-template-columns:repeat(3,1fr)}
 @media(max-width:780px){.grid.cols-2,.grid.cols-3{grid-template-columns:1fr}}
 label{display:block;font-size:13px;color:var(--mut);margin:8px 0 4px;text-transform:uppercase;letter-spacing:.8px}
 select, input[type="number"]{width:100%;padding:11px 14px;border-radius:10px;border:1px solid #D5E5E0;
        background:#F5FAF7;color:var(--ink);font-size:15px}
 select:focus, input[type="number"]:focus{outline:none;border-color:var(--acc)}
 .btn{display:inline-block;padding:12px 22px;border-radius:10px;border:0;cursor:pointer;
      background:linear-gradient(90deg,var(--acc),var(--acc2));color:white;font-weight:600;font-size:15px;
      text-decoration:none;transition:opacity .2s}
 .btn:hover{opacity:.9}
 .btn.secondary{background:#F0F7F4;color:var(--ink);border:1px solid #D5E5E0}
 .pill{display:inline-block;padding:4px 12px;border-radius:999px;font-size:12px;font-weight:600;line-height:1.4}
 .pill.blue{background:rgba(13,148,136,.1);color:var(--acc);border:1px solid rgba(13,148,136,.3)}
 .pill.green{background:rgba(5,150,105,.1);color:var(--green);border:1px solid rgba(5,150,105,.3)}
 .pill.yellow{background:rgba(202,138,4,.1);color:var(--yellow);border:1px solid rgba(202,138,4,.3)}
 .pill.red{background:rgba(220,38,38,.1);color:var(--red);border:1px solid rgba(220,38,38,.3)}
 .kpi{display:flex;gap:16px;flex-wrap:wrap;margin-top:16px}
 .kpi div{background:#F0F7F4;border:1px solid #D5E5E0;padding:10px 16px;border-radius:10px;font-size:13px;color:var(--mut)}

 /* Form 3‑row grid */
 .form-container {
   display: flex;
   flex-direction: column;
   gap: 24px;
 }
 .form-row {
   display: grid;
   gap: 24px;
 }
 .form-row.cols-3 {
   grid-template-columns: repeat(3, 1fr);
 }
 .form-row.cols-1 {
   grid-template-columns: 1fr;
   justify-items: center;
 }
 .form-group {
   background: #F5FAF7;
   border: 1px solid #D5E5E0;
   border-radius: 14px;
   padding: 20px;
   display: flex;
   flex-direction: column;
 }
 .group-title {
   font-weight: 600;
   font-size: 18px;
   color: var(--ink);
   margin-bottom: 14px;
   display: flex;
   align-items: center;
   justify-content: center;
   gap: 10px;
 }
 .group-title .pill.blue {
   font-size: 20px;
   font-weight: 700;
   padding: 6px 14px;
   background: rgba(13,148,136,.12);
   border: 1px solid rgba(13,148,136,.4);
 }
 .fields {
   display: flex;
   flex-direction: column;
   gap: 14px;
 }
 .field-item {
   display: flex;
   flex-direction: column;
 }
 .field-item label {
   margin: 0 0 5px 0;
 }
 /* Revenue input centered */
 .revenue-center {
   max-width: 420px;
   width: 100%;
 }

 /* Dashboard tabs - professional box style */
 .tabs {
   display: flex;
   flex-wrap: wrap;
   gap: 8px;
   margin: 24px 0 16px;
   border-bottom: 2px solid #D5E5E0;
 }
 .tab-btn {
   background: var(--panel);
   border: 1px solid #D5E5E0;
   color: var(--mut);
   font-size: 14px;
   font-weight: 500;
   padding: 10px 18px;
   cursor: pointer;
   border-radius: 12px 12px 0 0;
   transition: .2s;
   margin-bottom: -2px;
 }
 .tab-btn.active {
   background: #F0FDFA;
   color: var(--acc);
   border-color: var(--acc);
   border-bottom: 2px solid var(--acc);
 }
 .tab-pane { display: none; }
 .tab-pane.active { display: block; }

 /* Insights */
 .insights-card { background: linear-gradient(135deg, #F0FDFA 0%, #F5FAF7 100%); border: 1px solid var(--acc); border-radius: var(--card-radius); padding: 24px; margin: 24px 0; }
 .insights-card h2 { margin-top: 0; color: var(--acc); display: flex; align-items: center; gap: 10px; }
 .insights-list { list-style: none; padding: 0; margin: 0; }
 .insights-list li { font-size: 16px; line-height: 1.6; margin: 8px 0; color: #3D5A50; }
 .insights-list li b { color: var(--ink); }

 /* Profit bars */
 .profit-bar{height:10px;background:#E8EFEB;border-radius:999px;overflow:hidden;margin:8px 0}
 .profit-fill{height:100%;display:block}
 .profit-fill.cn{background:#de2910}
 .profit-fill.hk{background:#059669}
 .profit-fill.us{background:#1e3a5f}

 /* Tradeoff chart */
 .tradeoff-2d { display: flex; gap: 24px; align-items: center; margin: 20px 0; }
 .axis-y { display: flex; flex-direction: column; align-items: flex-end; gap: 40px; font-size: 13px; color: var(--mut); }
 .chart-area { flex: 1; position: relative; height: 200px; border-left: 2px solid #D5E5E0; border-bottom: 2px solid #D5E5E0; margin-left: 10px; }
 .axis-x { display: flex; justify-content: space-between; font-size: 13px; color: var(--mut); margin-top: 8px; }
 .dot { position: absolute; width: 16px; height: 16px; border-radius: 50%; transform: translate(-50%, -50%); z-index: 2; }
 .dot-label { position: absolute; font-size: 12px; color: var(--mut); white-space: nowrap; transform: translate(-50%, 18px); }

 .hero{padding:48px 32px;border-radius:18px;background:
       radial-gradient(1200px 400px at 20% -10%, rgba(13,148,136,.08), transparent 60%),
       radial-gradient(800px 300px at 100% 10%, rgba(15,118,110,.08), transparent 55%),
       #FFFFFF; border:1px solid #D5E5E0; margin-bottom:24px}
 .hero h1{font-size:40px;line-height:1.15}
 .hero p{max-width:760px;font-size:17px}
 .rec-card{border:1px solid rgba(5,150,105,.35); background:rgba(5,150,105,.04)}

 .site-disclaimer{background:#F0F7F4;border:1px solid #D5E5E0;border-radius:12px;
                  padding:16px 20px;margin-top:32px;font-size:13px;color:var(--mut);line-height:1.6;text-align:center}
 footer{color:var(--mut);font-size:13px;margin-top:40px;text-align:center}

 /* Loading animation */
 .loading-container { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 60vh; text-align: center; }
 .loading-steps { margin: 32px 0; display: flex; flex-direction: column; gap: 16px; }
 .loading-step { display: flex; align-items: center; gap: 12px; font-size: 18px; color: var(--mut); animation: fadeInStep 0.5s ease forwards; opacity: 0; }
 .loading-step:nth-child(1) { animation-delay: 0.2s; }
 .loading-step:nth-child(2) { animation-delay: 0.8s; }
 .loading-step:nth-child(3) { animation-delay: 1.4s; }
 .loading-step:nth-child(4) { animation-delay: 2.0s; }
 @keyframes fadeInStep { 0% { opacity: 0; transform: translateY(10px); } 100% { opacity: 1; transform: translateY(0); } }
 .spinner { width: 60px; height: 60px; border: 6px solid rgba(13,148,136,.15); border-top: 6px solid var(--acc); border-radius: 50%; animation: spin 1s linear infinite; }
 @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

 /* ---------- FIX: Tax Breakdown bar chart styles ---------- */
 .bar-chart {
   display: flex;
   justify-content: space-around;
   align-items: flex-end;
   gap: 24px;
   padding: 20px 0;
   margin-bottom: 20px;
   background: #F5FAF7;
   border-radius: 16px;
   flex-wrap: wrap;
 }
 .bar-col {
   text-align: center;
   flex: 1;
   min-width: 80px;
 }
 .bar {
   width: 60px;
   margin: 0 auto 12px;
   background: var(--acc);
   border-radius: 8px 8px 4px 4px;
   transition: height 0.3s ease;
   min-height: 4px;
 }
 .bar-label {
   font-size: 13px;
   color: var(--mut);
   font-weight: 500;
   line-height: 1.4;
 }
 /* ---------- FIX: Risk Analysis grid styles ---------- */
 .risk-grid {
   display: grid;
   grid-template-columns: repeat(3, 1fr);
   gap: 20px;
   margin-top: 16px;
 }
 .risk-item {
   background: #F5FAF7;
   border: 1px solid #D5E5E0;
   border-radius: 16px;
   padding: 20px 16px;
   text-align: center;
   transition: transform 0.2s;
 }
 .risk-item:hover { transform: translateY(-4px); }
 .risk-label {
   font-size: 12px;
   text-transform: uppercase;
   letter-spacing: 1px;
   color: var(--mut);
   margin-bottom: 10px;
 }
 .risk-value {
   font-size: 28px;
   font-weight: 800;
   margin: 8px 0;
   text-transform: uppercase;
 }
 .risk-desc {
   font-size: 12px;
   color: var(--mut);
   line-height: 1.4;
 }
 @media (max-width: 780px) {
   .risk-grid { grid-template-columns: 1fr; gap: 16px; }
   .bar-chart { flex-direction: column; align-items: center; }
   .bar { width: 80px; }
 }

 /* ---------- FIX: Pricing plans (Revenue page) ---------- */
 .pricing-grid {
   display: grid;
   grid-template-columns: repeat(3, 1fr);
   gap: 24px;
   margin: 32px 0 16px;
 }
 .pricing-card {
   background: #FFFFFF;
   backdrop-filter: blur(4px);
   border: 1px solid #D5E5E0;
   border-radius: 24px;
   padding: 28px 20px 32px;
   text-align: center;
   transition: all 0.25s ease;
   position: relative;
 }
 .pricing-card:hover {
   transform: translateY(-6px);
   border-color: var(--acc);
   box-shadow: 0 8px 24px -8px rgba(13,148,136,0.12);
 }
 .pricing-card.popular {
   border: 1px solid var(--green);
   background: linear-gradient(160deg, rgba(5,150,105,0.04), #FFFFFF);
 }
 .badge {
   position: absolute;
   top: -12px;
   left: 50%;
   transform: translateX(-50%);
   font-size: 12px;
   font-weight: 600;
   background: var(--green);
   color: #FFFFFF;
   padding: 4px 14px;
   border-radius: 40px;
   white-space: nowrap;
 }
 .pricing-card h3 {
   font-size: 24px;
   margin: 16px 0 12px;
 }
 .price {
   font-size: 36px;
   font-weight: 800;
   color: var(--acc);
   margin: 16px 0;
 }
 .price span {
   font-size: 14px;
   font-weight: 400;
   color: var(--mut);
 }
 .pricing-card ul {
   list-style: none;
   padding: 0;
   margin: 24px 0;
   text-align: left;
   display: inline-block;
 }
 .pricing-card li {
   margin: 12px 0;
   font-size: 14px;
   color: #3D5A50;
   padding-left: 24px;
   position: relative;
 }
 .pricing-card li::before {
   content: "✓";
   position: absolute;
   left: 0;
   color: var(--green);
   font-weight: bold;
 }
 .btn-block {
   display: block;
   width: 100%;
   text-align: center;
   margin-top: 12px;
 }
 .revenue-allocation-card {
   background: #FFFFFF;
   border: 1px solid #D5E5E0;
   border-radius: 24px;
   padding: 24px;
   margin-bottom: 32px;
 }

 /* ---------- About Us page: Mission & Team card styles ---------- */
 .mission-grid {
   display: grid;
   grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
   gap: 24px;
   margin: 28px 0 20px;
 }
 .mission-item {
   background: #FFFFFF;
   backdrop-filter: blur(4px);
   border: 1px solid #D5E5E0;
   border-radius: 24px;
   padding: 24px 20px;
   transition: all 0.2s;
 }
 .mission-item:hover {
   border-color: var(--acc);
   transform: translateY(-4px);
 }
 .mission-item h3 {
   font-size: 22px;
   margin-bottom: 16px;
   color: var(--acc);
 }
 .mission-item ul {
   margin: 0;
   padding-left: 20px;
 }
 .mission-item li {
   margin: 10px 0;
   color: #3D5A50;
   line-height: 1.5;
 }

 .team-grid {
   display: grid;
   grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
   gap: 28px;
   margin-top: 32px;
 }
 .team-card {
   background: #FFFFFF;
   border: 1px solid #D5E5E0;
   border-radius: 28px;
   padding: 28px 20px 24px;
   text-align: center;
   transition: all 0.25s ease;
 }
 .team-card:hover {
   transform: translateY(-8px);
   border-color: var(--acc);
   box-shadow: 0 8px 20px -8px rgba(13,148,136,0.12);
 }
 .avatar {
   font-size: 56px;
   margin-bottom: 16px;
   display: inline-block;
   background: rgba(13,148,136,0.06);
   width: 90px;
   height: 90px;
   line-height: 90px;
   border-radius: 60px;
   text-align: center;
   border: 1px solid rgba(13,148,136,0.2);
 }
 .team-card h3 {
   font-size: 24px;
   margin: 12px 0 6px;
   color: var(--ink);
 }
 .role {
   font-size: 13px;
   font-weight: 600;
   letter-spacing: 0.8px;
   color: var(--acc);
   text-transform: uppercase;
   margin-bottom: 18px;
 }
 .team-card p {
   font-size: 14px;
   line-height: 1.55;
   color: var(--mut);
   margin: 0;
   padding: 0 8px;
 }
</style>
"""

DISCLAIMER_BLOCK = """
<div class="site-disclaimer">
  This system is for pre‑filing decision support only and does not constitute tax advice. It is not a tax filing tool. Please consult a professional tax advisor for final filing positions.
</div>
"""

LAYOUT = """
<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }} — CrossTax AI</title>
""" + BASE_CSS + """
</head><body>
<div class="wrap">
<header>
 <div class="brand">Cross<span>Tax</span> AI</div>
 <nav>
   <a href="{{ url_for('index') }}">Home</a>
   <a href="{{ url_for('analyze') }}">New Analysis</a>
   <a href="{{ url_for('revenue') }}">Revenue Model</a>
   <a href="{{ url_for('about') }}">How It Works</a>
   <a href="{{ url_for('about_us') }}">About Us</a>
 </nav>
</header>
{{ body|safe }}
""" + DISCLAIMER_BLOCK + """
<footer>CrossTax AI · Pre‑filing decision support for CN / HK / US cross‑border SMEs · Illustrative only — not tax advice.</footer>
</div></body></html>
"""

# ---------------------------------------------------------------------------
# Pages (updated FORM and DASHBOARD tab label)
# ---------------------------------------------------------------------------

HOME = """
<div class="hero">
 <h1>Where should your revenue and profit be booked — legally?</h1>
 <p>CrossTax AI analyses your cross‑border structure across Mainland China, Hong Kong, and the United States,
 generating three compliant scenarios and recommending the best balance between tax efficiency and audit risk.</p>
 <div class="kpi">
   <div>6‑factor input model</div>
   <div>Scenarios A / B / C</div>
   <div>Risk‑adjusted recommendation</div>
 </div>
 <p style="margin-top:24px"><a class="btn" href="{{ url_for('analyze') }}">Start new analysis →</a></p>
</div>
<div class="grid cols-3">
 <div class="card"><h3>1 · Entity & Value Chain</h3><p>Tell us where your companies, manufacturing, IP and invoicing sit.</p></div>
 <div class="card"><h3>2 · Sales & US Exposure</h3><p>Define your market, channel, US inventory, employees and customer share.</p></div>
 <div class="card"><h3>3 · Strategy & Risk</h3><p>Choose your tax strategy and risk appetite — we do the rest.</p></div>
</div>
"""

ABOUT = """
<h1>How CrossTax AI works</h1>
<div class="card"><h2>1 · Structured Input</h2><p>Six simple groups capture entity structure, value chain, sales, US exposure, strategy and risk tolerance.</p></div>
<div class="card"><h2>2 · Risk Assessment</h2><p>We automatically evaluate US tax nexus and transfer pricing risk based on your facts.</p></div>
<div class="card"><h2>3 · Scenario Generation</h2><p>Three pre‑calibrated scenarios (Aggressive, Balanced, Conservative) are compared on tax burden and risk.</p></div>
<div class="card"><h2>4 · Profit Allocation & Recommendation</h2><p>Profits are allocated according to value creation, and the system recommends the scenario best aligned with your risk profile.</p></div>
"""

REVENUE = """
<h1>Revenue & Profit Sourcing Model</h1>
<div class="revenue-allocation-card">
  <h2>Illustrative Allocation for a US$2M+ SME</h2>
  <div class="grid cols-3" style="margin-top:16px">
    <div class="card" style="text-align:center; background: #F5FAF7;">
      <b>Mainland China</b><br>
      <span style="font-size:26px;font-weight:700">US$900,000</span><br>
      <div class="profit-bar"><span class="profit-fill cn" style="width:45%"></span></div>
      <span style="font-size:13px;color:var(--mut)">45%</span>
    </div>
    <div class="card" style="text-align:center; background: #F5FAF7;">
      <b>Hong Kong</b><br>
      <span style="font-size:26px;font-weight:700">US$700,000</span><br>
      <div class="profit-bar"><span class="profit-fill hk" style="width:35%"></span></div>
      <span style="font-size:13px;color:var(--mut)">35%</span>
    </div>
    <div class="card" style="text-align:center; background: #F5FAF7;">
      <b>United States</b><br>
      <span style="font-size:26px;font-weight:700">US$400,000</span><br>
      <div class="profit-bar"><span class="profit-fill us" style="width:20%"></span></div>
      <span style="font-size:13px;color:var(--mut)">20%</span>
    </div>
  </div>
</div>
<div class="card" style="background: linear-gradient(160deg, #FFFFFF 0%, #F5FAF7 100%);">
  <h2>Pricing Plans</h2>
  <div class="pricing-grid">
    <div class="pricing-card">
      <h3>Explorer</h3>
      <div class="price">Free<span>/mo</span></div>
      <ul>
        <li>Basic exposure check</li>
        <li>10 analyses / day</li>
        <li>Pre‑defined scenarios only</li>
      </ul>
      <a class="btn secondary btn-block" href="{{ url_for('analyze') }}">Get started</a>
    </div>
    <div class="pricing-card popular">
      <span class="badge pill green">Most Popular</span>
      <h3>Pro</h3>
      <div class="price">US$39<span>/mo</span></div>
      <ul>
        <li>Full scenario comparison (5 scenarios)</li>
        <li>Risk alerts & AI checklist</li>
        <li>PDF report export</li>
        <li>50 analyses / day</li>
      </ul>
      <a class="btn btn-block" href="{{ url_for('analyze') }}">Try Pro</a>
    </div>
    <div class="pricing-card">
      <h3>Enterprise</h3>
      <div class="price">US$199<span>/mo</span></div>
      <ul>
        <li>Unlimited analysis</li>
        <li>Multi‑entity support</li>
        <li>Historical tracking & API</li>
        <li>Priority support & admin dashboard</li>
      </ul>
      <a class="btn secondary btn-block" href="{{ url_for('analyze') }}">Contact us</a>
    </div>
  </div>
</div>
<p style="margin-top:24px"><a class="btn" href="{{ url_for('analyze') }}">Launch analysis now →</a></p>
"""

FORM = """
<div style="text-align:center;margin-bottom:28px">
  <h1 style="font-size:32px;margin-bottom:6px">New Analysis</h1>
  <p style="color:var(--mut);font-size:15px;margin:0">Describe your cross‑border structure. The AI engine will generate three scenarios and a risk‑based recommendation.</p>
</div>
<form method="POST" action="{{ url_for('analyze') }}" class="card" style="border:1px solid #D5E5E0;background:#FFFFFF;">
  <div class="form-container">
    <!-- Row 1: 3 columns -->
    <div class="form-row cols-3">
      <div class="form-group">
        <div class="group-title"><span class="pill blue">①</span> Entity Structure</div>
        <div class="fields">
          <div class="field-item"><label>🏢 HK entity</label><select name="hk_entity"><option value="yes" selected>Yes</option><option value="no">No</option></select></div>
          <div class="field-item"><label>🏭 China entity</label><select name="china_entity"><option value="yes" selected>Yes</option><option value="no">No</option></select></div>
          <div class="field-item"><label>🌎 US entity</label><select name="us_entity"><option value="no" selected>No</option><option value="yes">Yes</option></select></div>
        </div>
      </div>
      <div class="form-group">
        <div class="group-title"><span class="pill blue">②</span> Value Chain</div>
        <div class="fields">
          <div class="field-item"><label>⚙️ Manufacturing</label><select name="manufacturing_location"><option value="China" selected>China</option><option value="Other">Other</option></select></div>
          <div class="field-item"><label>💡 IP ownership</label><select name="ip_location"><option value="HK" selected>HK</option><option value="China">China</option><option value="US">US</option></select></div>
          <div class="field-item"><label>📄 Invoicing entity</label><select name="invoicing_entity"><option value="HK" selected>HK</option><option value="China">China</option><option value="US">US</option></select></div>
        </div>
      </div>
      <div class="form-group">
        <div class="group-title"><span class="pill blue">③</span> Sales Flow</div>
        <div class="fields">
          <div class="field-item"><label>🛒 Market</label><select name="sales_market"><option value="US" selected>US</option><option value="EU">EU</option><option value="Global">Global</option></select></div>
          <div class="field-item"><label>📦 Channel</label><select name="sales_channel"><option value="Amazon" selected>Amazon</option><option value="DTC">DTC</option><option value="Wholesale">Wholesale</option></select></div>
        </div>
      </div>
    </div>
    <!-- Row 2: 3 columns -->
    <div class="form-row cols-3">
      <div class="form-group">
        <div class="group-title"><span class="pill blue">④</span> US Exposure</div>
        <div class="fields">
          <div class="field-item"><label>📍 US inventory</label><select name="us_inventory"><option value="no" selected>No</option><option value="yes">Yes</option></select></div>
          <div class="field-item"><label>👥 US employees</label><select name="us_employees"><option value="no" selected>No</option><option value="yes">Yes</option></select></div>
          <div class="field-item"><label>📊 US customer ratio</label><select name="us_customer_ratio"><option value="low">Low</option><option value="medium" selected>Medium</option><option value="high">High</option></select></div>
          <div class="field-item"><label>🏛️ US state (if nexus)</label><select name="us_state"><option value="none" selected>N/A (No physical presence)</option><option value="CA">California (8.84%)</option><option value="NY">New York (7.25%)</option><option value="IL">Illinois (9.50%)</option><option value="TX">Texas (0% corp. income tax)</option><option value="WA">Washington (0% corp. income tax)</option><option value="other">Other State (≈5% proxy)</option></select></div>
        </div>
      </div>
      <div class="form-group">
        <div class="group-title"><span class="pill blue">⑤</span> Tax Strategy</div>
        <div class="fields">
          <div class="field-item"><label>🎯 Primary goal</label><select name="strategy"><option value="minimize_tax">Minimize tax</option><option value="balanced" selected>Balanced</option><option value="compliance_first">Compliance first</option></select></div>
        </div>
      </div>
      <div class="form-group">
        <div class="group-title"><span class="pill blue">⑥</span> Risk Tolerance</div>
        <div class="fields">
          <div class="field-item"><label>⚖️ Risk appetite</label><select name="risk_tolerance"><option value="low">Low</option><option value="medium" selected>Medium</option><option value="high">High</option></select></div>
        </div>
      </div>
    </div>
    <!-- Row 3: 1 column centered -->
    <div class="form-row cols-1">
      <div class="form-group revenue-center">
        <div class="group-title"><span class="pill blue">⑦</span> Annual Revenue</div>
        <div class="fields">
          <div class="field-item"><label>💰 Annual revenue (US$)</label><input type="number" name="annual_revenue_amount" placeholder="e.g. 3500000" min="0" step="any" style="text-align:center;font-size:18px;padding:14px;" value="3500000"></div>
        </div>
      </div>
    </div>
  </div>
  <div style="text-align:center;margin-top:28px">
    <button class="btn" type="submit" style="padding:14px 40px;font-size:16px;">🔍 Analyze Tax Structure →</button>
  </div>
</form>
"""

LOADING = """
<div class="loading-container">
  <div class="spinner"></div>
  <h2 style="margin-top:24px;color:var(--acc)">AI Analyzing Your Tax Structure</h2>
  <div class="loading-steps">
    <div class="loading-step">📊 Mapping income sourcing rules...</div>
    <div class="loading-step">💰 Calculating profit allocation...</div>
    <div class="loading-step">⚖️ Evaluating compliance risks...</div>
    <div class="loading-step">✅ Generating recommendations...</div>
  </div>
  <p style="color:var(--mut);margin-top:32px">You will be redirected to the dashboard shortly...</p>
</div>
<script>
  setTimeout(function() {
    window.location.href = "{{ url_for('results') }}";
  }, 3500);
</script>
"""

DASHBOARD_FULL = """
<h1 style="text-align:center;margin-bottom:6px">Analysis Result</h1>
<div style="text-align:center;margin-bottom:24px">
  <span class="pill green" style="font-size:13px;padding:5px 16px;">Analysis Complete</span>
  <div style="margin-top:8px;font-size:13px;color:var(--mut)">Based on annual revenue of <b style="color:var(--ink)">{{ result.kpi.revenue_display }}</b></div>
</div>

<!-- KPI Stat Cards -->
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:24px">
  <div style="background:#FFFFFF;border:1px solid rgba(5,150,105,.2);border-radius:14px;padding:18px 16px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:44px;opacity:.06;font-weight:900">◎</div>
    <div style="font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:4px">Optimal Tax Rate</div>
    <div style="font-size:28px;font-weight:800;color:var(--green)">{{ result.kpi.optimal_rate }}</div>
    <div style="font-size:11px;color:var(--mut);margin-top:3px">Best available scenario</div>
  </div>
  <div style="background:#FFFFFF;border:1px solid rgba(13,148,136,.2);border-radius:14px;padding:18px 16px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:44px;opacity:.06;font-weight:900">◉</div>
    <div style="font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:4px">Recommended Rate</div>
    <div style="font-size:28px;font-weight:800;color:var(--acc)">{{ result.kpi.recommended_rate }}</div>
    <div style="font-size:11px;color:var(--mut);margin-top:3px">Scenario {{ result.recommended }}</div>
  </div>
  <div style="background:#FFFFFF;border:1px solid rgba(5,150,105,.2);border-radius:14px;padding:18px 16px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:44px;opacity:.06;font-weight:900">$</div>
    <div style="font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:4px">Potential Savings</div>
    <div style="font-size:28px;font-weight:800;color:var(--green)">{{ result.kpi.potential_savings }}</div>
    <div style="font-size:11px;color:var(--mut);margin-top:3px">vs worst-case scenario</div>
  </div>
  <div style="background:#FFFFFF;border:1px solid rgba(202,138,4,.2);border-radius:14px;padding:18px 16px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:44px;opacity:.06;font-weight:900">!</div>
    <div style="font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:4px">Risk Alerts</div>
    <div style="font-size:28px;font-weight:800;color:var(--yellow)">{{ result.kpi.risk_summary }}</div>
    <div style="font-size:11px;color:var(--mut);margin-top:3px">Across 3 dimensions</div>
  </div>
</div>

<!-- Tabs -->
<div class="tabs">
  <button class="tab-btn active" onclick="switchTab(event, 'tab1')">1. Scenario Comparison</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab2')">2. Tax Breakdown</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab3')">3. Risk Analysis</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab4')">4. Trade-off Analysis</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab5')">5. Insights & Advisory</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab6')">6. Suggestions</button>
</div>

<!-- Tab 1: Scenario Comparison -->
<div id="tab1" class="tab-pane active">
  <div class="grid cols-3">
    {% for code in ['A','B','C'] %}
    {% set s = result.scenarios[code] %}
    {% set n = s.numbers %}
    <div class="card {{ 'rec-card' if code == result.recommended else '' }}" style="position:relative;{% if code == result.recommended %}border:1px solid rgba(5,150,105,.4);background:linear-gradient(160deg,rgba(5,150,105,.04) 0%,#FFFFFF 100%);{% endif %}">
      {% if code == result.recommended %}<div style="position:absolute;top:-10px;right:16px;"><span class="pill green" style="font-size:10px;padding:3px 10px;">RECOMMENDED</span></div>{% endif %}
      <h3 style="display:flex;align-items:center;gap:8px;margin-bottom:14px">
        Scenario {{ code }}
        <span class="pill {{ 'green' if s.risk == 'very low' or s.risk == 'low' else ('red' if s.risk == 'high' else 'yellow') }}">{{ s.risk }} risk</span>
      </h3>
      <div style="display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:14px">
        <div>
          <div style="font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px">Effective Tax Rate</div>
          <div style="font-size:30px;font-weight:800;color:{% if code == result.recommended %}var(--green){% elif s.risk == 'high' %}var(--red){% else %}var(--acc){% endif %}">{{ n.effective_rate }}%</div>
        </div>
        <div style="text-align:right">
          <div style="font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px">Est. Tax</div>
          <div style="font-size:20px;font-weight:700;color:var(--ink)">US${{ "{:,.0f}".format(n.total_tax) }}</div>
        </div>
      </div>
      <div style="border-top:1px solid #D5E5E0;padding-top:12px;margin-top:4px">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">
          <span style="color:var(--mut)">🇭🇰 HK {{ s.profit_allocation.HK }}%</span>
          <span style="color:var(--ink);font-weight:600">US${{ "{:,.0f}".format(n.hk_profit) }}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px">
          <span style="color:var(--mut)">🇨🇳 CN {{ s.profit_allocation.China }}%</span>
          <span style="color:var(--ink);font-weight:600">US${{ "{:,.0f}".format(n.cn_profit) }}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:8px">
          <span style="color:var(--mut)">🇺🇸 US {{ s.profit_allocation.US }}%</span>
          <span style="color:var(--ink);font-weight:600">US${{ "{:,.0f}".format(n.us_profit) }}</span>
        </div>
        <div class="profit-bar" style="height:10px;border-radius:6px;overflow:hidden;display:flex">
          <span class="profit-fill hk" style="width:{{ s.profit_allocation.HK }}%"></span>
          <span class="profit-fill cn" style="width:{{ s.profit_allocation.China }}%"></span>
          <span class="profit-fill us" style="width:{{ s.profit_allocation.US }}%"></span>
        </div>
      </div>
    </div>
    {% endfor %}
  </div>
</div>

<!-- Tab 2: Tax Breakdown (fixed bar chart) -->
<div id="tab2" class="tab-pane">
  <div class="card">
    <h2>Tax Burden Comparison</h2>
    <div class="bar-chart">
      {% set max_tax = [result.scenarios.A.numbers.total_tax, result.scenarios.B.numbers.total_tax, result.scenarios.C.numbers.total_tax] | max %}
      {% for code in ['A','B','C'] %}
      {% set n = result.scenarios[code].numbers %}
      <div class="bar-col">
        <div class="bar" style="height: {{ (n.total_tax / max_tax * 140) | int }}px; background: {% if code == result.recommended %}var(--green){% elif result.scenarios[code].risk == 'high' %}var(--red){% else %}var(--acc){% endif %};"></div>
        <div class="bar-label">Scenario {{ code }}<br>US${{ "{:,.0f}".format(n.total_tax) }}</div>
      </div>
      {% endfor %}
    </div>
    <p style="margin-top:16px; color:var(--mut);">Scenario {{ result.recommended }} offers the best balance between tax efficiency and risk, with an effective rate of {{ result.scenarios[result.recommended].numbers.effective_rate }}%.</p>
  </div>
  <div class="card">
    <h2>AI Income Sourcing Recommendation</h2>
    <p>Based on your value chain (manufacturing in {{ inputs.manufacturing_location }}, IP in {{ inputs.ip_location }}, invoicing by {{ inputs.invoicing_entity }}), the optimal profit allocation should reflect:</p>
    <ul style="color:var(--ink);padding-left:20px;">
      <li>China manufacturing entity should retain a base profit margin (routine manufacturing return).</li>
      <li>Hong Kong entity, as the IP holder and principal, should earn the residual profit from intangibles.</li>
      <li>US market contribution should be compensated with a limited marketing services fee.</li>
    </ul>
    <p style="margin-top:12px;">This aligns with the recommended Scenario {{ result.recommended }} allocation: HK {{ result.scenarios[result.recommended].profit_allocation.HK }}% / CN {{ result.scenarios[result.recommended].profit_allocation.China }}% / US {{ result.scenarios[result.recommended].profit_allocation.US }}%.</p>
  </div>
</div>

<!-- Tab 3: Risk Analysis (fixed grid) -->
<div id="tab3" class="tab-pane">
  <div class="card" style="border:1px solid rgba(5,150,105,.25);background:linear-gradient(160deg,rgba(5,150,105,.03) 0%,#FFFFFF 100%);">
    <h2 style="margin-top:0;font-size:20px">Risk Dashboard</h2>
    <div class="risk-grid">
      <div class="risk-item">
        <div class="risk-label">Overall Risk</div>
        <div class="risk-value" style="color:{% if result.overall_risk == 'high' %}var(--red){% elif result.overall_risk == 'medium' %}var(--yellow){% else %}var(--green){% endif %}">{{ result.overall_risk }}</div>
        <div class="risk-desc">{% if result.overall_risk == 'high' %}Multiple risk factors detected{% elif result.overall_risk == 'medium' %}Some risk areas need monitoring{% else %}Low exposure{% endif %}</div>
      </div>
      <div class="risk-item">
        <div class="risk-label">US Nexus Risk</div>
        <div class="risk-value" style="color:{% if result.us_risk == 'high' %}var(--red){% elif result.us_risk == 'medium' %}var(--yellow){% else %}var(--green){% endif %}">{{ result.us_risk }}</div>
        <div class="risk-desc">{% if result.us_risk == 'high' %}Physical/employee presence{% elif result.us_risk == 'medium' %}High customer share{% else %}No physical nexus{% endif %}</div>
      </div>
      <div class="risk-item">
        <div class="risk-label">Transfer Pricing Risk</div>
        <div class="risk-value" style="color:{% if result.tp_risk == 'high' %}var(--red){% else %}var(--green){% endif %}">{{ result.tp_risk }}</div>
        <div class="risk-desc">{% if result.tp_risk == 'high' %}China manufacturing + HK invoicing{% else %}Low TP exposure{% endif %}</div>
      </div>
    </div>
  </div>
  <div class="card">
    <h2>Detailed Risk Drivers</h2>
    {% for section in result.advisory_sections if section.title == 'Key Risk Drivers' %}
    <p style="white-space:pre-wrap">{{ section.content }}</p>
    {% endfor %}
  </div>
</div>

<!-- Tab 4: Trade-off Analysis -->
<div id="tab4" class="tab-pane">
  <div class="card">
    <h2>Tax Burden vs. Risk Trade‑off</h2>
    <p style="color:var(--mut);margin-bottom:16px;">The chart below illustrates the relative position of each scenario on the tax efficiency‑compliance risk spectrum.</p>
    <div class="tradeoff-2d">
      <div class="axis-y">
        <span>Low Risk</span>
        <span>High Risk</span>
      </div>
      <div class="chart-area">
        <div class="dot" style="left:15%;top:25%;background:var(--green);" title="Scenario A"></div>
        <div class="dot-label" style="left:15%;top:calc(25% + 14px);">Scenario A<br>(Aggressive)</div>
        <div class="dot" style="left:50%;top:50%;background:var(--acc);" title="Scenario B"></div>
        <div class="dot-label" style="left:50%;top:calc(50% + 14px);">Scenario B<br>(Balanced)</div>
        <div class="dot" style="left:85%;top:80%;background:var(--yellow);" title="Scenario C"></div>
        <div class="dot-label" style="left:85%;top:calc(80% + 14px);">Scenario C<br>(Conservative)</div>
      </div>
    </div>
    <div class="axis-x" style="margin-left:50px;">
      <span>Low Tax Burden</span>
      <span>High Tax Burden</span>
    </div>
    {% for section in result.advisory_sections if section.title == 'Tax Burden vs. Risk Trade‑off' %}
    <p style="white-space:pre-wrap;margin-top:24px;font-size:14px;color:#3D5A50;">{{ section.content }}</p>
    {% endfor %}
  </div>
</div>

<!-- Tab 5: Insights & Advisory -->
<div id="tab5" class="tab-pane">
  <div class="card">
    <h2>Why Scenario {{ result.recommended }}?</h2>
    {% for section in result.advisory_sections if section.title == 'Recommendation Rationale' %}
    <p style="font-size:16px;line-height:1.7">{{ section.content }}</p>
    {% endfor %}
    <div style="margin-top:24px;background:#F0FDFA;border-radius:12px;padding:20px;">
      <span style="color:var(--acc);font-weight:600;">Key Insight:</span> {{ result.key_insights[0]|safe }}
    </div>
  </div>
  <div class="card">
    <h2>Assumptions & Limitations</h2>
    {% for section in result.advisory_sections if section.title == 'Assumptions & Limitations' %}
    <p style="white-space:pre-wrap;font-size:14px;line-height:1.6;">{{ section.content }}</p>
    {% endfor %}
  </div>
</div>

<!-- Tab 6: Suggestions -->
<div id="tab6" class="tab-pane">
  <div class="card">
    <h2>Actionable Improvements</h2>
    {% for section in result.advisory_sections if section.title == 'Strategic Suggestions' %}
    <p style="white-space:pre-wrap;font-size:15px;line-height:1.7">{{ section.content }}</p>
    {% endfor %}
  </div>
  <div class="card">
    <h2>Scenario Interpretation</h2>
    {% for section in result.advisory_sections if section.title == 'Scenario Interpretation' %}
    <p style="white-space:pre-wrap;font-size:14px;line-height:1.6;">{{ section.content }}</p>
    {% endfor %}
  </div>
</div>

<script>
function switchTab(evt, tabId) {
  var tabcontents = document.getElementsByClassName("tab-pane");
  for (var i = 0; i < tabcontents.length; i++) {
    tabcontents[i].classList.remove("active");
  }
  var tablinks = document.getElementsByClassName("tab-btn");
  for (var i = 0; i < tablinks.length; i++) {
    tablinks[i].classList.remove("active");
  }
  document.getElementById(tabId).classList.add("active");
  evt.currentTarget.classList.add("active");
}
</script>
"""

# ===================== 全新改版的 About Us 页面 =====================
ABOUT_US = """
<h1>About Us</h1>

<div id="mission">
  <h2>Our Mission & Values</h2>
  <div class="mission-grid">
    <div class="mission-item">
      <h3>Integrity</h3>
      <ul>
        <li>We deliver honest, transparent analysis</li>
        <li>We stand by our recommendations with courage</li>
        <li>We safeguard your reputation as if it were our own</li>
      </ul>
    </div>
    <div class="mission-item">
      <h3>Expertise</h3>
      <ul>
        <li>Deep specialization in CN‑HK‑US tax rules</li>
        <li>Continuous learning and staying ahead of regulatory changes</li>
        <li>Turning complexity into clear, actionable insights</li>
      </ul>
    </div>
    <div class="mission-item">
      <h3>Client Commitment</h3>
      <ul>
        <li>We put your business goals at the center of our analysis</li>
        <li>We communicate in plain language, not jargon</li>
        <li>We help you build a resilient, future‑proof tax structure</li>
      </ul>
    </div>
  </div>
</div>

<div id="team">
  <h2>Meet Our Team</h2>
  <div class="team-grid">
    <div class="team-card">
      <div class="avatar">🇨🇳</div>
      <h3>Wayne</h3>
      <div class="role">Head of China Operations</div>
      <p>Oversees mainland regulatory compliance and manufacturing‑linked tax strategies.</p>
    </div>
    <div class="team-card">
      <div class="avatar">🇭🇰</div>
      <h3>Katherine</h3>
      <div class="role">Head of Hong Kong Operations</div>
      <p>Manages HKSAR corporate structuring, IP holding, and cross‑border financing.</p>
    </div>
    <div class="team-card">
      <div class="avatar">🇺🇸</div>
      <h3>Dovis</h3>
      <div class="role">Head of US Operations</div>
      <p>Handles US nexus, federal and state tax reporting, and treaty analysis.</p>
    </div>
    <div class="team-card">
      <div class="avatar">📊</div>
      <h3>Lorena</h3>
      <div class="role">Lead Tax Analyst</div>
      <p>Builds quantitative models for transfer pricing and scenario simulations.</p>
    </div>
    <div class="team-card">
      <div class="avatar">💻</div>
      <h3>Zhang</h3>
      <div class="role">Technology & Product Lead</div>
      <p>Architects the CrossTax AI platform and ensures a seamless user experience.</p>
    </div>
    <div class="team-card">
      <div class="avatar">⚖️</div>
      <h3>Tyouann</h3>
      <div class="role">Compliance & Regulatory Counsel</div>
      <p>Monitors evolving tax legislation and keeps our solutions compliant across jurisdictions.</p>
    </div>
  </div>
</div>
"""

# ---------------------------------------------------------------------------
# Flask routes (with numeric-to-range mapping)
# ---------------------------------------------------------------------------

def render_page(title: str, body_template: str, **ctx):
    body = render_template_string(body_template, **ctx)
    return render_template_string(LAYOUT, title=title, body=body)


@app.route("/")
def index():
    return render_page("Home", HOME)


@app.route("/about")
def about():
    return render_page("How It Works", ABOUT)


@app.route("/revenue")
def revenue():
    return render_page("Revenue Model", REVENUE)


@app.route("/about_us")
def about_us():
    return render_page("About Us", ABOUT_US)


@app.route("/analyze", methods=["GET", "POST"])
def analyze():
    if request.method == "GET":
        return render_page("New Analysis", FORM)

    inputs = {
        "hk_entity": request.form.get("hk_entity", "yes"),
        "china_entity": request.form.get("china_entity", "yes"),
        "us_entity": request.form.get("us_entity", "no"),
        "manufacturing_location": request.form.get("manufacturing_location", "China"),
        "ip_location": request.form.get("ip_location", "HK"),
        "invoicing_entity": request.form.get("invoicing_entity", "HK"),
        "sales_market": request.form.get("sales_market", "US"),
        "sales_channel": request.form.get("sales_channel", "Amazon"),
        "us_inventory": request.form.get("us_inventory", "no"),
        "us_employees": request.form.get("us_employees", "no"),
        "us_customer_ratio": request.form.get("us_customer_ratio", "medium"),
        "us_state": request.form.get("us_state", "none"),
        "strategy": request.form.get("strategy", "balanced"),
        "risk_tolerance": request.form.get("risk_tolerance", "medium"),
    }

    revenue_str = request.form.get("annual_revenue_amount", "").strip()
    if revenue_str:
        try:
            revenue_value = float(revenue_str)
        except ValueError:
            revenue_value = 3500000
    else:
        revenue_value = 3500000

    if revenue_value < 500000:
        range_key = "under_500k"
    elif revenue_value < 2000000:
        range_key = "500k_2m"
    elif revenue_value < 5000000:
        range_key = "2m_5m"
    elif revenue_value < 10000000:
        range_key = "5m_10m"
    else:
        range_key = "over_10m"
    inputs["annual_revenue"] = range_key

    session["inputs"] = inputs
    return render_page("AI Analyzing", LOADING)


@app.route("/results")
def results():
    inputs = session.get("inputs")
    if not inputs:
        return redirect(url_for("analyze"))
    result = run_simulation(inputs)
    return render_page("Analysis Result", DASHBOARD_FULL, result=result, inputs=inputs)


if __name__ == "__main__":
    import os, socket, threading, webbrowser

    def find_free_port(start=5050, tries=40):
        for p in range(start, start + tries):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(("127.0.0.1", p))
                    return p
                except OSError:
                    continue
        raise RuntimeError("No free port found")

    port = find_free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"CrossTax AI running at {url}")
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(debug=False, port=port)