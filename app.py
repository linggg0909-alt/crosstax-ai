"""
CrossTax AI — Pre-filing Tax Decision Support System
Cross-border SMEs operating across Mainland China, Hong Kong, and the United States.

Run:
    pip install flask
    python3 crosstax_app_final.py
Then open http://127.0.0.1:5051

Updated:
    - Example content merged into "How It Works" page.
    - Fixed login logic (added demo user, better error handling).
    - Enlarged UI for better readability.
"""

from __future__ import annotations

from flask import Flask, request, render_template_string, session, redirect, url_for
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)

# ---------------------------------------------------------------------------
# Simple in-memory user store (for demo purposes)
# ---------------------------------------------------------------------------
users_db = {}  # {username: password}

# Add a default demo user so login always works out of the box
if not users_db:
    users_db["demo"] = "demo"

# ---------------------------------------------------------------------------
# i18n — Translations (EN / 简体中文 / 繁體中文)
# ---------------------------------------------------------------------------

TRANSLATIONS = {
    # -- Nav & Layout --
    "nav_home":          {"en": "Home",             "zh_cn": "首页",           "zh_tw": "首頁"},
    "nav_analysis":      {"en": "New Analysis",     "zh_cn": "新建分析",       "zh_tw": "新建分析"},
    "nav_pricing":       {"en": "Services & Pricing","zh_cn": "服务与定价",     "zh_tw": "服務與定價"},
    "nav_how":           {"en": "How It Works",     "zh_cn": "使用说明",       "zh_tw": "使用說明"},
    "nav_about":         {"en": "About Us",         "zh_cn": "关于我们",       "zh_tw": "關於我們"},
    "sign_in":           {"en": "Sign in",          "zh_cn": "登录",           "zh_tw": "登入"},
    "sign_out":          {"en": "Sign out",         "zh_cn": "退出",           "zh_tw": "登出"},
    "disclaimer":        {"en": "This system is for pre‑filing decision support only and does not constitute tax advice. It is not a tax filing tool. Please consult a professional tax advisor for final filing positions.",
                          "zh_cn": "本系统仅用于申报前决策支持，不构成税务建议。这不是报税工具。请在最终申报前咨询专业税务顾问。",
                          "zh_tw": "本系統僅用於申報前決策支持，不構成稅務建議。這不是報稅工具。請在最終申報前諮詢專業稅務顧問。"},
    "footer":            {"en": "CrossTax AI · Pre‑filing decision support for CN / HK / US cross‑border SMEs · Illustrative only — not tax advice.",
                          "zh_cn": "CrossTax AI · 中国/香港/美国跨境中小企业申报前决策支持 · 仅供参考，不构成税务建议。",
                          "zh_tw": "CrossTax AI · 中國/香港/美國跨境中小企業申報前決策支持 · 僅供參考，不構成稅務建議。"},

    # -- Home --
    "home_h1":           {"en": "Where should your revenue and profit be booked — legally?",
                          "zh_cn": "您的收入和利润应在哪里合法入账？",
                          "zh_tw": "您的收入和利潤應在哪裡合法入帳？"},
    "home_desc":         {"en": "CrossTax AI analyses your cross‑border structure across Mainland China, Hong Kong, and the United States, generating three compliant scenarios and recommending the best balance between tax efficiency and audit risk.",
                          "zh_cn": "CrossTax AI 分析您在中国大陆、香港和美国的跨境架构，生成三种合规方案，并推荐税务效率与审计风险之间的最佳平衡。",
                          "zh_tw": "CrossTax AI 分析您在中國大陸、香港和美國的跨境架構，生成三種合規方案，並推薦稅務效率與審計風險之間的最佳平衡。"},
    "home_kpi1":         {"en": "6‑factor input model",    "zh_cn": "六因素输入模型",    "zh_tw": "六因素輸入模型"},
    "home_kpi2":         {"en": "Scenarios A / B / C",     "zh_cn": "方案 A / B / C",    "zh_tw": "方案 A / B / C"},
    "home_kpi3":         {"en": "Risk‑adjusted recommendation","zh_cn": "风险调整后的推荐", "zh_tw": "風險調整後的推薦"},
    "home_start":        {"en": "Start new analysis →",    "zh_cn": "开始新分析 →",      "zh_tw": "開始新分析 →"},
    "home_card1_title":  {"en": "1 · Entity & Value Chain","zh_cn": "1 · 实体与价值链",  "zh_tw": "1 · 實體與價值鏈"},
    "home_card1_desc":   {"en": "Tell us where your companies, manufacturing, IP and invoicing sit.",
                          "zh_cn": "告诉我们您的公司、制造、知识产权和开票所在地。",
                          "zh_tw": "告訴我們您的公司、製造、智慧財產權和開票所在地。"},
    "home_card2_title":  {"en": "2 · Sales & US Exposure", "zh_cn": "2 · 销售与美国风险", "zh_tw": "2 · 銷售與美國風險"},
    "home_card2_desc":   {"en": "Define your market, channel, US inventory, employees and customer share.",
                          "zh_cn": "定义您的市场、渠道、美国库存、员工和客户比例。",
                          "zh_tw": "定義您的市場、渠道、美國庫存、員工和客戶比例。"},
    "home_card3_title":  {"en": "3 · Strategy & Risk",     "zh_cn": "3 · 策略与风险",    "zh_tw": "3 · 策略與風險"},
    "home_card3_desc":   {"en": "Choose your tax strategy and risk appetite — we do the rest.",
                          "zh_cn": "选择您的税务策略和风险偏好——其余交给我们。",
                          "zh_tw": "選擇您的稅務策略和風險偏好——其餘交給我們。"},

    # -- Pricing --
    "pricing_h1":        {"en": "Revenue & Profit Sourcing Model", "zh_cn": "收入与利润来源模型", "zh_tw": "收入與利潤來源模型"},
    "pricing_h2":        {"en": "Pricing Plans",          "zh_cn": "定价方案",           "zh_tw": "定價方案"},
    "pricing_explorer":  {"en": "Explorer",               "zh_cn": "探索版",             "zh_tw": "探索版"},
    "pricing_pro":       {"en": "Pro",                    "zh_cn": "专业版",             "zh_tw": "專業版"},
    "pricing_enterprise":{"en": "Enterprise",             "zh_cn": "企业版",             "zh_tw": "企業版"},
    "pricing_most_popular":{"en": "Most Popular",         "zh_cn": "最受欢迎",           "zh_tw": "最受歡迎"},
    "pricing_get_started":{"en": "Get started",           "zh_cn": "开始使用",           "zh_tw": "開始使用"},
    "pricing_launch":    {"en": "Launch analysis now →",  "zh_cn": "立即开始分析 →",     "zh_tw": "立即開始分析 →"},
    "pricing_feat_basic":{"en": "Basic exposure check",   "zh_cn": "基础风险检测",       "zh_tw": "基礎風險檢測"},
    "pricing_feat_10":   {"en": "10 analyses / day",      "zh_cn": "每日10次分析",       "zh_tw": "每日10次分析"},
    "pricing_feat_pre":  {"en": "Pre‑defined scenarios only","zh_cn": "仅预设方案",       "zh_tw": "僅預設方案"},
    "pricing_feat_full": {"en": "Full scenario comparison (5 scenarios)","zh_cn": "完整方案对比（5种方案）","zh_tw": "完整方案對比（5種方案）"},
    "pricing_feat_risk": {"en": "Risk alerts & AI checklist","zh_cn": "风险警报与AI检查清单","zh_tw": "風險警報與AI檢查清單"},
    "pricing_feat_pdf":  {"en": "PDF report export",      "zh_cn": "PDF报告导出",        "zh_tw": "PDF報告導出"},
    "pricing_feat_50":   {"en": "50 analyses / day",      "zh_cn": "每日50次分析",       "zh_tw": "每日50次分析"},
    "pricing_feat_unlim":{"en": "Unlimited analysis",     "zh_cn": "无限分析",           "zh_tw": "無限分析"},
    "pricing_feat_multi":{"en": "Multi‑entity support",   "zh_cn": "多实体支持",         "zh_tw": "多實體支持"},
    "pricing_feat_hist": {"en": "Historical tracking & API","zh_cn": "历史追踪与API",    "zh_tw": "歷史追蹤與API"},
    "pricing_feat_prio": {"en": "Priority support & admin dashboard","zh_cn": "优先支持与管理面板","zh_tw": "優先支持與管理面板"},

    # -- Form --
    "form_h1":           {"en": "New Analysis",           "zh_cn": "新建分析",           "zh_tw": "新建分析"},
    "form_desc":         {"en": "Describe your cross‑border structure. The AI engine will generate three scenarios and a risk‑based recommendation.",
                          "zh_cn": "描述您的跨境架构。AI引擎将生成三种方案和基于风险的建议。",
                          "zh_tw": "描述您的跨境架構。AI引擎將生成三種方案和基於風險的建議。"},
    "form_analyze":      {"en": "🔍 Analyze Tax Structure →","zh_cn": "🔍 分析税务结构 →", "zh_tw": "🔍 分析稅務結構 →"},

    # -- Auth --
    "auth_sign_in":      {"en": "Sign in to CrossTax AI", "zh_cn": "登录 CrossTax AI",  "zh_tw": "登入 CrossTax AI"},
    "auth_register":     {"en": "Create an account",      "zh_cn": "创建账户",           "zh_tw": "建立帳戶"},
    "auth_username":     {"en": "Username",               "zh_cn": "用户名",             "zh_tw": "用戶名"},
    "auth_password":     {"en": "Password",               "zh_cn": "密码",               "zh_tw": "密碼"},
    "auth_confirm":      {"en": "Confirm password",       "zh_cn": "确认密码",           "zh_tw": "確認密碼"},
    "auth_no_account":   {"en": "Don't have an account?", "zh_cn": "没有账户？",         "zh_tw": "沒有帳戶？"},
    "auth_create":       {"en": "Create one",             "zh_cn": "立即注册",           "zh_tw": "立即註冊"},
    "auth_has_account":  {"en": "Already have an account?","zh_cn": "已有账户？",        "zh_tw": "已有帳戶？"},
    "auth_register_btn": {"en": "Register",               "zh_cn": "注册",               "zh_tw": "註冊"},

    # -- Version selection --
    "ver_h1":            {"en": "Choose your plan",       "zh_cn": "选择您的方案",       "zh_tw": "選擇您的方案"},
    "ver_desc":          {"en": "Select the version that best fits your business needs",
                          "zh_cn": "选择最适合您业务需求的版本",
                          "zh_tw": "選擇最適合您業務需求的版本"},
    "ver_select":        {"en": "Select",                 "zh_cn": "选择",               "zh_tw": "選擇"},

    # -- Dashboard --
    "dash_h1":           {"en": "Analysis Result",        "zh_cn": "分析结果",           "zh_tw": "分析結果"},
    "dash_complete":     {"en": "Analysis Complete",      "zh_cn": "分析完成",           "zh_tw": "分析完成"},
    "dash_based_on":     {"en": "Based on annual revenue of","zh_cn": "基于年收入",      "zh_tw": "基於年收入"},
    "dash_est_profit":   {"en": "Est. profit",            "zh_cn": "预估利润",           "zh_tw": "預估利潤"},
    "dash_cost_ratio":   {"en": "cost ratio",             "zh_cn": "成本比率",           "zh_tw": "成本比率"},
    "dash_us_share":     {"en": "US sales share",         "zh_cn": "美国销售占比",       "zh_tw": "美國銷售佔比"},
    "dash_optimal":      {"en": "Optimal Tax Rate",       "zh_cn": "最优税率",           "zh_tw": "最優稅率"},
    "dash_recommended":  {"en": "Recommended Rate",       "zh_cn": "推荐税率",           "zh_tw": "推薦稅率"},
    "dash_savings":      {"en": "Potential Savings",      "zh_cn": "潜在节省",           "zh_tw": "潛在節省"},
    "dash_risk_alerts":  {"en": "Risk Alerts",            "zh_cn": "风险警报",           "zh_tw": "風險警報"},
    "dash_tab1":         {"en": "1. Scenario Comparison",  "zh_cn": "1. 方案对比",       "zh_tw": "1. 方案對比"},
    "dash_tab2":         {"en": "2. Tax Breakdown",        "zh_cn": "2. 税务明细",       "zh_tw": "2. 稅務明細"},
    "dash_tab3":         {"en": "3. Risk Analysis",        "zh_cn": "3. 风险分析",       "zh_tw": "3. 風險分析"},
    "dash_tab4":         {"en": "4. Trade-off Analysis",   "zh_cn": "4. 权衡分析",       "zh_tw": "4. 權衡分析"},
    "dash_tab5":         {"en": "5. Insights & Advisory",  "zh_cn": "5. 洞察与建议",     "zh_tw": "5. 洞察與建議"},
    "dash_tab6":         {"en": "6. Suggestions",          "zh_cn": "6. 改进建议",       "zh_tw": "6. 改進建議"},

    # -- Loading --
    "loading_h2":        {"en": "AI Analyzing Your Tax Structure","zh_cn": "AI正在分析您的税务结构","zh_tw": "AI正在分析您的稅務結構"},
    "loading_s1":        {"en": "📊 Mapping income sourcing rules...","zh_cn": "📊 正在映射收入来源规则...","zh_tw": "📊 正在映射收入來源規則..."},
    "loading_s2":        {"en": "💰 Calculating profit allocation...","zh_cn": "💰 正在计算利润分配...","zh_tw": "💰 正在計算利潤分配..."},
    "loading_s3":        {"en": "⚖️ Evaluating compliance risks...","zh_cn": "⚖️ 正在评估合规风险...","zh_tw": "⚖️ 正在評估合規風險..."},
    "loading_s4":        {"en": "✅ Generating recommendations...","zh_cn": "✅ 正在生成推荐方案...","zh_tw": "✅ 正在生成推薦方案..."},
    "loading_redirect":  {"en": "You will be redirected to the dashboard shortly...","zh_cn": "即将跳转到仪表板...","zh_tw": "即將跳轉到儀表板..."},

    # -- How it works --
    "how_h1":            {"en": "How CrossTax AI works",  "zh_cn": "CrossTax AI 如何运作","zh_tw": "CrossTax AI 如何運作"},
    "how_s1_title":      {"en": "1 · Structured Input",   "zh_cn": "1 · 结构化输入",    "zh_tw": "1 · 結構化輸入"},
    "how_s1_desc":       {"en": "Six simple groups capture entity structure, value chain, sales, US exposure, strategy and risk tolerance.",
                          "zh_cn": "六个简单分组涵盖实体架构、价值链、销售、美国风险、策略和风险偏好。",
                          "zh_tw": "六個簡單分組涵蓋實體架構、價值鏈、銷售、美國風險、策略和風險偏好。"},
    "how_s2_title":      {"en": "2 · Risk Assessment",    "zh_cn": "2 · 风险评估",      "zh_tw": "2 · 風險評估"},
    "how_s2_desc":       {"en": "We automatically evaluate US tax nexus and transfer pricing risk based on your facts.",
                          "zh_cn": "我们根据您的实际情况自动评估美国税务关联和转让定价风险。",
                          "zh_tw": "我們根據您的實際情況自動評估美國稅務關聯和轉讓定價風險。"},
    "how_s3_title":      {"en": "3 · Scenario Generation","zh_cn": "3 · 方案生成",      "zh_tw": "3 · 方案生成"},
    "how_s3_desc":       {"en": "Three pre‑calibrated scenarios (Aggressive, Balanced, Conservative) are compared on tax burden and risk.",
                          "zh_cn": "三种预校准方案（激进型、平衡型、保守型）在税务负担和风险方面进行比较。",
                          "zh_tw": "三種預校準方案（激進型、平衡型、保守型）在稅務負擔和風險方面進行比較。"},
    "how_s4_title":      {"en": "4 · Profit Allocation & Recommendation","zh_cn": "4 · 利润分配与推荐","zh_tw": "4 · 利潤分配與推薦"},
    "how_s4_desc":       {"en": "Profits are allocated according to value creation, and the system recommends the scenario best aligned with your risk profile.",
                          "zh_cn": "利润根据价值创造进行分配，系统推荐最符合您风险偏好的方案。",
                          "zh_tw": "利潤根據價值創造進行分配，系統推薦最符合您風險偏好的方案。"},
    "how_example_btn":   {"en": "🔍 Analyze This Example →","zh_cn": "🔍 分析此示例 →", "zh_tw": "🔍 分析此範例 →"},
    "how_example_note":  {"en": "Pre‑filled with the exact structure above. You'll see the full dashboard immediately.",
                          "zh_cn": "已预填上述结构。您将立即看到完整仪表板。",
                          "zh_tw": "已預填上述結構。您將立即看到完整儀表板。"},
}

def get_lang():
    """Return current language code from session, default 'en'."""
    return session.get("lang", "en")

def t(key):
    """Translate a key using current session language."""
    lang = get_lang()
    entry = TRANSLATIONS.get(key, {})
    return entry.get(lang, entry.get("en", key))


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

    # ---- risk assessment ----
    us_risk = "low"
    if inputs.get("us_inventory") == "yes" or inputs.get("us_employees") == "yes":
        us_risk = "high"
    elif inputs.get("us_customer_ratio") == "high":
        us_risk = "medium"

    # Quantitative US sales ratio can elevate US risk
    us_sales_ratio = float(inputs.get("us_sales_ratio", 0.5))
    if us_sales_ratio > 0.6 and us_risk != "high":
        # High US revenue concentration increases risk even without physical nexus
        us_risk = "high" if us_risk == "medium" else "medium"

    tp_risk = "high" if (inputs.get("manufacturing_location") == "China" and inputs.get("invoicing_entity") == "HK") else "low"

    # ---- scale risk (revenue-based) ----
    revenue = float(inputs.get("annual_revenue_amount", 3500000))
    if revenue > 5_000_000:
        scale_risk = "high"
    elif revenue > 1_000_000:
        scale_risk = "medium"
    else:
        scale_risk = "low"

    # ---- profitability risk (cost_ratio-based) ----
    cost_ratio = float(inputs.get("cost_ratio", 0.65))
    if cost_ratio > 0.8:
        profitability_risk = "high"   # Low margin → scrutiny if profits shifted
    elif cost_ratio < 0.5:
        profitability_risk = "high"   # High margin → TP sensitivity
    else:
        profitability_risk = "low"

    overall_risk = "low"
    if us_risk == "high" or tp_risk == "high":
        overall_risk = "high"
    elif us_risk == "medium" or tp_risk == "medium" or (scale_risk == "high" and profitability_risk == "high"):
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
        if us_sales_ratio > 0.6:
            key_insights.append(f"📈 <b>US revenue concentration:</b> {us_sales_ratio*100:.0f}% of sales originate from the US — this heightens audit likelihood and tax enforcement attention.")
    elif us_risk == "medium":
        key_insights.append("📌 <b>Note:</b> High US customer share may trigger economic nexus.")
        if us_sales_ratio > 0.6:
            key_insights.append(f"📈 <b>US revenue concentration:</b> {us_sales_ratio*100:.0f}% of sales from the US increases the probability of state-level economic nexus triggers.")

    # Scale-driven insight
    if scale_risk == "high":
        key_insights.append(f"📊 <b>Revenue scale (US${revenue/1e6:.1f}M):</b> Larger companies face higher scrutiny from tax authorities. Aggressive structures become harder to defend at this scale.")
    elif scale_risk == "low" and revenue > 0:
        key_insights.append(f"📊 <b>Revenue scale (US${revenue/1e6:.1f}M):</b> Lower audit risk at this revenue level, but compliance obligations still apply.")

    # Profitability-driven insight
    if cost_ratio > 0.8:
        key_insights.append(f"💸 <b>Cost ratio ({cost_ratio:.0%}):</b> Low profit margin reduces flexibility in profit allocation. Any profit shifted to HK may attract scrutiny when margins are thin.")
    elif cost_ratio < 0.5:
        key_insights.append(f"💸 <b>Cost ratio ({cost_ratio:.0%}):</b> High profit margin increases transfer pricing sensitivity. Substantial profits flowing to HK require robust economic substance.")
    if tp_risk == "high":
        key_insights.append("🔁 <b>Transfer pricing risk detected:</b> China manufacturing + HK invoicing needs robust documentation.")

    strategy_map = {"minimize_tax": "minimize tax", "balanced": "a balanced approach", "compliance_first": "prioritize compliance"}
    key_insights.append(f"💡 <b>Your strategy:</b> {strategy_map.get(inputs.get('strategy', 'balanced'), 'balanced')}. Consider strengthening substance in key entities.")

    advisory_sections = generate_advisory_sections(inputs, us_risk, tp_risk, overall_risk, risk_tolerance, recommended, scenarios, scale_risk, profitability_risk, us_sales_ratio, cost_ratio, revenue)

    # ---- numeric tax calculations ----
    revenue = float(inputs.get("annual_revenue_amount", 3500000))

    # US combined rate
    us_state_key = inputs.get("us_state", "none")
    state_rate = US_STATE_RATES.get(us_state_key, 0.0)
    if us_risk == "high":
        us_combined_rate = US_FEDERAL_RATE + state_rate - (US_FEDERAL_RATE * state_rate)
    else:
        us_combined_rate = US_FEDERAL_RATE   # no nexus ⇒ federal only (theoretical)

    for code, s in scenarios.items():
        alloc = s["profit_allocation"]
        # Use cost_ratio to derive taxable profit (revenue × (1 - cost_ratio))
        total_profit = revenue * (1.0 - cost_ratio)
        hk_profit = total_profit * alloc["HK"] / 100
        cn_profit = total_profit * alloc["China"] / 100
        us_profit = total_profit * alloc["US"] / 100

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
            "total_profit": total_profit,
            "cost_ratio": cost_ratio,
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

    total_profit = revenue * (1.0 - cost_ratio)
    kpi = {
        "optimal_rate": f"{best_rate}%",
        "recommended_rate": f"{rec_rate}%",
        "potential_savings": f"US${savings:,.0f}",
        "risk_summary": f"{risk_count_high} high · {risk_count_med} medium",
        "revenue_display": f"US${revenue:,.0f}",
        "profit_display": f"US${total_profit:,.0f}",
        "cost_ratio_display": f"{cost_ratio:.0%}",
        "us_sales_ratio_display": f"{us_sales_ratio*100:.0f}%",
    }

    return {
        "scenarios": scenarios,
        "recommended": recommended,
        "overall_risk": overall_risk,
        "us_risk": us_risk,
        "tp_risk": tp_risk,
        "scale_risk": scale_risk,
        "profitability_risk": profitability_risk,
        "comparison_summary": summary,
        "key_insights": key_insights,
        "advisory_sections": advisory_sections,
        "kpi": kpi,
    }


def generate_advisory_sections(inputs, us_risk, tp_risk, overall_risk, risk_tolerance, recommended, scenarios, scale_risk, profitability_risk, us_sales_ratio, cost_ratio, revenue):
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
        if us_sales_ratio > 0.6:
            drivers.append(f"Your US sales represent {us_sales_ratio*100:.0f}% of total revenue. This high concentration increases the likelihood of IRS audit attention and state‑level tax enforcement. When a majority of economic benefit flows from US customers, tax authorities have a stronger basis to assert that taxable value is being created within US borders.")
    elif us_risk == "medium":
        if inputs.get("us_customer_ratio") == "high" or us_sales_ratio > 0.6:
            drivers.append("Although you lack physical US assets, a high proportion of US customers may still create economic nexus, especially for sales & use tax or state‑level income tax.")
            if us_sales_ratio > 0.6:
                drivers.append(f"With {us_sales_ratio*100:.0f}% of revenue from the US, state economic nexus thresholds (typically $100K–$500K in sales) are likely exceeded in multiple states.")

    if tp_risk == "high":
        drivers.append("Manufacturing is located in China while the contracting/invoicing entity is in Hong Kong. This structure attracts transfer pricing scrutiny as tax authorities may allege that profits are artificially shifted out of the manufacturing jurisdiction.")

    # Scale Effect
    if scale_risk == "high":
        drivers.append(f"At US${revenue/1e6:.1f}M in annual revenue, the company exceeds typical SME thresholds that afford lower audit frequency. Tax authorities in all three jurisdictions are more likely to select larger taxpayers for review, and aggressive profit allocation structures face closer examination at this scale.")
    elif scale_risk == "low" and revenue > 0:
        drivers.append(f"At US${revenue/1e6:.1f}M in annual revenue, the company falls below the threshold where aggressive audit programs typically focus. However, compliance with filing and documentation requirements remains mandatory regardless of size.")

    # Profitability Risk
    if cost_ratio > 0.8:
        drivers.append(f"The cost ratio of {cost_ratio:.0%} indicates a low‑margin business. When the cost base consumes most of the revenue, there is very little profit available to allocate across jurisdictions. Attempting to shift even modest profits to a low‑tax entity like Hong Kong may appear disproportionate relative to the thin margins in the operating entity, triggering transfer pricing scrutiny from Chinese tax authorities.")
    elif cost_ratio < 0.5:
        drivers.append(f"The cost ratio of {cost_ratio:.0%} indicates a high‑margin business. Significant residual profit creates heightened transfer pricing sensitivity — tax authorities may question why the bulk of value capture occurs in a low‑tax jurisdiction (Hong Kong) rather than where manufacturing (China) or consumption (US) takes place. Robust functional analysis and contemporaneous documentation are essential to defend the allocation.")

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

    # 4. Recommendation Rationale (with quantitative context)
    rec_scenario = scenarios[recommended]
    rec_eff_rate = rec_scenario.get("numbers", {}).get("effective_rate", "N/A") if "numbers" in rec_scenario else "N/A"

    if recommended == "A":
        rationale = (
            "Your risk tolerance is high, and you are willing to accept greater compliance complexity for maximum tax efficiency. "
            "Scenario A channels the majority of profits to Hong Kong, which is permissible only if the HK entity has genuine economic substance "
            "(e.g., strategic management, key supplier negotiations, intellectual property development)."
        )
        # Cost ratio impact
        if cost_ratio < 0.5:
            rationale += (
                f" However, your cost ratio of {cost_ratio:.0%} produces high profit margins that amplify transfer pricing risk. "
                "When a large residual profit flows to HK, tax authorities in China and the US will demand clear evidence that the HK entity "
                "performs functions, assumes risks, and employs assets commensurate with that return. Without this, the allocation is vulnerable to re‑characterisation."
            )
        # Revenue scale impact
        if revenue > 5_000_000:
            rationale += (
                f" At US${revenue/1e6:.1f}M in revenue, the company's size places it within the audit threshold of most tax authorities. "
                "Aggressive structures are harder to defend at scale because the absolute tax savings attract more scrutiny. "
                "Ensure your transfer pricing documentation is contemporaneous and benchmarked."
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
        # Add quantitative context for B
        rationale += f" At a cost ratio of {cost_ratio:.0%}, "
        if cost_ratio > 0.8:
            rationale += (
                "your thin margins mean there is limited profit to allocate in the first place. "
                "The balanced approach ensures that whatever profit exists is distributed in a pattern that mirrors actual value creation — "
                "the China entity retains a fair manufacturing return, while HK earns a proportionate residual. "
                "This is more sustainable than stretching a small margin across an aggressive structure."
            )
        elif cost_ratio < 0.5:
            rationale += (
                "your high margins produce substantial residual profit. The balanced approach captures a meaningful tax benefit from HK's lower rate "
                "while distributing enough profit to China and the US to satisfy the arm's‑length standard. "
                "This reduces the risk that any single jurisdiction's authority perceives a disproportionate profit shift."
            )
        else:
            rationale += (
                "your moderate margins produce a manageable level of profit to allocate. "
                "The balanced approach distributes this sensibly across jurisdictions, reflecting the actual value chain."
            )
        if revenue > 5_000_000:
            rationale += f" With US${revenue/1e6:.1f}M in revenue, the balanced approach is particularly prudent — it offers tax efficiency that remains defensible under audit."

    else:  # C
        rationale = (
            "Because you prioritise compliance and have a low risk tolerance, Scenario C is the natural fit. "
            "It places the largest profit share in China (where most value‑adding activities occur) and a fair return in the US market. "
            "While the overall tax burden is higher, the arrangement is highly defensible and provides near‑immunity against tax authority challenges."
        )
        if revenue > 5_000_000:
            rationale += (
                f" At US${revenue/1e6:.1f}M in revenue, this conservative posture is well‑justified: the absolute tax cost is higher, "
                "but the company avoids the reputational and financial risk of a tax authority challenge at scale."
            )
        if cost_ratio > 0.8:
            rationale += (
                f" With a cost ratio of {cost_ratio:.0%}, the minimal profit available naturally aligns with a conservative allocation — "
                "there simply isn't enough margin to justify an aggressive offshore structure. "
                "The allocation mirrors the real economics of the value chain."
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
# HTML & CSS (enlarged for better readability)
# ---------------------------------------------------------------------------

BASE_CSS = """
<style>
 :root {
   --bg:#F7F4EF; --panel:#FFFFFF; --ink:#123033; --mut:#66736F;
   --acc:#0F766E; --acc2:#134E4A;
   --green:#16A34A; --yellow:#D97706; --red:#DC2626;
   --border:#D8E3DE; --soft:#EEF7F4;
   --card-radius:20px;
 }
 *{box-sizing:border-box}
 body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;
      background: #F7F4EF;
      color:var(--ink); min-height:100vh;
      font-size:18px;}
 .wrap{max-width:1300px;margin:0 auto;padding:40px 32px 80px;}
 header{display:flex;align-items:center;justify-content:space-between;margin-bottom:40px}
 .brand{font-weight:700;font-size:28px;letter-spacing:.3px;position:relative;overflow:hidden;}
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
   background: linear-gradient(90deg, transparent, rgba(15,118,110,0.05), transparent);
   animation: swipe 4s ease-in-out infinite;
 }
 @keyframes swipe {
   0% { left: -100%; }
   50% { left: 100%; }
   100% { left: 100%; }
 }
 nav{display:flex;align-items:center;gap:24px;}
 nav a{color:var(--mut);text-decoration:none;font-size:16px;font-weight:500}
 nav a:hover{color:var(--ink)}
 .auth-area {
   display: flex;
   align-items: center;
   gap: 15px;
 }
 .signin-btn {
   background: transparent;
   border: 1px solid var(--acc);
   border-radius: 40px;
   padding: 8px 22px;
   font-size: 15px;
   font-weight: 500;
   color: var(--acc);
   cursor: pointer;
   transition: all 0.2s ease;
   text-decoration: none;
   display: inline-block;
 }
 .signin-btn:hover {
   background: var(--acc);
   color: white;
   border-color: var(--acc);
 }
 .user-menu {
   display: flex;
   align-items: center;
   gap: 12px;
   background: var(--panel);
   border: 1px solid var(--border);
   border-radius: 40px;
   padding: 6px 16px 6px 20px;
 }
 .user-name {
   font-size: 15px;
   font-weight: 500;
   color: var(--ink);
 }
 .logout-btn {
   background: transparent;
   border: none;
   font-size: 14px;
   color: var(--mut);
   cursor: pointer;
   padding: 4px 8px;
   border-radius: 30px;
   transition: 0.2s;
 }
 .logout-btn:hover {
   background: rgba(220,38,38,0.1);
   color: var(--red);
 }
 h1{font-size:44px;margin:0 0 16px;font-weight:700}
 h2{font-size:30px;margin:32px 0 18px;font-weight:600}
 h3{margin:0 0 10px;font-size:22px;font-weight:600}
 p{line-height:1.6;color:var(--mut)}
 .card{background:var(--panel);border:1px solid var(--border);border-radius:var(--card-radius);padding:32px;margin:28px 0;
       box-shadow:0 1px 3px rgba(0,0,0,.04)}
 .grid{display:grid;gap:28px}
 .grid.cols-2{grid-template-columns:repeat(2,1fr)}
 .grid.cols-3{grid-template-columns:repeat(3,1fr)}
 @media(max-width:780px){.grid.cols-2,.grid.cols-3{grid-template-columns:1fr}}
 label{display:block;font-size:14px;color:var(--mut);margin:10px 0 5px;text-transform:uppercase;letter-spacing:.8px}
 select, input[type="number"], input[type="text"], input[type="password"]{width:100%;padding:12px 16px;border-radius:12px;border:1px solid var(--border);
        background:#FAFAF7;color:var(--ink);font-size:16px}
 select:focus, input:focus{outline:none;border-color:var(--acc)}
 .btn{display:inline-block;padding:14px 28px;border-radius:12px;border:0;cursor:pointer;
      background:linear-gradient(90deg,var(--acc),var(--acc2));color:white;font-weight:600;font-size:16px;
      text-decoration:none;transition:opacity .2s}
 .btn:hover{opacity:.9}
 .btn.secondary{background:#F2F0EB;color:var(--ink);border:1px solid var(--border)}
 .pill{display:inline-block;padding:5px 14px;border-radius:999px;font-size:13px;font-weight:600;line-height:1.4}
 .pill.blue{background:rgba(15,118,110,.08);color:var(--acc);border:1px solid rgba(15,118,110,.25)}
 .pill.green{background:rgba(22,163,74,.08);color:var(--green);border:1px solid rgba(22,163,74,.25)}
 .pill.yellow{background:rgba(217,119,6,.08);color:var(--yellow);border:1px solid rgba(217,119,6,.25)}
 .pill.red{background:rgba(220,38,38,.08);color:var(--red);border:1px solid rgba(220,38,38,.25)}
 .kpi{display:flex;gap:20px;flex-wrap:wrap;margin-top:20px}
 .kpi div{background:#F2F0EB;border:1px solid var(--border);padding:12px 20px;border-radius:12px;font-size:14px;color:var(--mut)}

 /* Form 3‑row grid */
 .form-container {
   display: flex;
   flex-direction: column;
   gap: 28px;
 }
 .form-row {
   display: grid;
   gap: 28px;
 }
 .form-row.cols-3 {
   grid-template-columns: repeat(3, 1fr);
 }
 .form-row.cols-1 {
   grid-template-columns: 1fr;
   justify-items: center;
 }
 .form-group {
   background: #FAFAF7;
   border: 1px solid var(--border);
   border-radius: 18px;
   padding: 24px;
   display: flex;
   flex-direction: column;
 }
 .group-title {
   font-weight: 600;
   font-size: 20px;
   color: var(--ink);
   margin-bottom: 18px;
   display: flex;
   align-items: center;
   justify-content: center;
   gap: 12px;
 }
 .group-title .pill.blue {
   font-size: 22px;
   font-weight: 700;
   padding: 8px 16px;
   background: rgba(15,118,110,.08);
   border: 1px solid rgba(15,118,110,.3);
 }
 .fields {
   display: flex;
   flex-direction: column;
   gap: 18px;
 }
 .field-item {
   display: flex;
   flex-direction: column;
 }
 .field-item label {
   margin: 0 0 6px 0;
 }
 /* Revenue input centered */
 .revenue-center {
   max-width: 460px;
   width: 100%;
 }

 /* Dashboard tabs */
 .tabs {
   display: flex;
   flex-wrap: wrap;
   gap: 10px;
   margin: 28px 0 20px;
   border-bottom: 2px solid var(--border);
 }
 .tab-btn {
   background: var(--panel);
   border: 1px solid var(--border);
   color: var(--mut);
   font-size: 15px;
   font-weight: 500;
   padding: 12px 22px;
   cursor: pointer;
   border-radius: 16px 16px 0 0;
   transition: .2s;
   margin-bottom: -2px;
 }
 .tab-btn.active {
   background: var(--soft);
   color: var(--acc);
   border-color: var(--acc);
   border-bottom: 2px solid var(--acc);
 }
 .tab-pane { display: none; }
 .tab-pane.active { display: block; }

 /* Insights */
 .insights-card { background: var(--panel); border: 1px solid var(--acc); border-radius: var(--card-radius); padding: 28px; margin: 28px 0; }
 .insights-card h2 { margin-top: 0; color: var(--acc); display: flex; align-items: center; gap: 12px; }
 .insights-list { list-style: none; padding: 0; margin: 0; }
 .insights-list li { font-size: 17px; line-height: 1.6; margin: 10px 0; color: var(--mut); }
 .insights-list li b { color: var(--ink); }

 /* Profit bars */
 .profit-bar{height:12px;background:#E8E4DE;border-radius:999px;overflow:hidden;margin:10px 0}
 .profit-fill{height:100%;display:block}
 .profit-fill.cn{background:#de2910}
 .profit-fill.hk{background:#0F766E}
 .profit-fill.us{background:#1e3a5f}

 /* Tradeoff chart */
 .tradeoff-2d { display: flex; gap: 28px; align-items: center; margin: 24px 0; }
 .axis-y { display: flex; flex-direction: column; align-items: flex-end; gap: 45px; font-size: 14px; color: var(--mut); }
 .chart-area { flex: 1; position: relative; height: 220px; border-left: 2px solid var(--border); border-bottom: 2px solid var(--border); margin-left: 12px; }
 .axis-x { display: flex; justify-content: space-between; font-size: 14px; color: var(--mut); margin-top: 10px; }
 .dot { position: absolute; width: 18px; height: 18px; border-radius: 50%; transform: translate(-50%, -50%); z-index: 2; }
 .dot-label { position: absolute; font-size: 13px; color: var(--mut); white-space: nowrap; transform: translate(-50%, 20px); }

 .hero{padding:64px 48px;border-radius:24px;background:
       radial-gradient(1200px 400px at 20% -10%, rgba(15,118,110,.06), transparent 60%),
       radial-gradient(800px 300px at 100% 10%, rgba(19,78,74,.05), transparent 55%),
       #FFFFFF; border:1px solid var(--border); margin-bottom:32px}
 .hero h1{font-size:48px;line-height:1.15}
 .hero p{max-width:800px;font-size:18px}
 .rec-card{border:1px solid rgba(15,118,110,.3); background:rgba(15,118,110,.03)}

 .site-disclaimer{background:#F2F0EB;border:1px solid var(--border);border-radius:16px;
                  padding:20px 28px;margin-top:40px;font-size:14px;color:var(--mut);line-height:1.6;text-align:center}
 footer{color:var(--mut);font-size:14px;margin-top:48px;text-align:center}

 /* Loading animation */
 .loading-container { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 60vh; text-align: center; }
 .loading-steps { margin: 40px 0; display: flex; flex-direction: column; gap: 20px; }
 .loading-step { display: flex; align-items: center; gap: 14px; font-size: 20px; color: var(--mut); animation: fadeInStep 0.5s ease forwards; opacity: 0; }
 .loading-step:nth-child(1) { animation-delay: 0.2s; }
 .loading-step:nth-child(2) { animation-delay: 0.8s; }
 .loading-step:nth-child(3) { animation-delay: 1.4s; }
 .loading-step:nth-child(4) { animation-delay: 2.0s; }
 @keyframes fadeInStep { 0% { opacity: 0; transform: translateY(10px); } 100% { opacity: 1; transform: translateY(0); } }
 .spinner { width: 70px; height: 70px; border: 7px solid rgba(15,118,110,.1); border-top: 7px solid var(--acc); border-radius: 50%; animation: spin 1s linear infinite; }
 @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

 /* Tax Breakdown bar chart */
 .bar-chart {
   display: flex;
   justify-content: space-around;
   align-items: flex-end;
   gap: 28px;
   padding: 24px 0;
   margin-bottom: 24px;
   background: #FAFAF7;
   border-radius: 20px;
   flex-wrap: wrap;
 }
 .bar-col {
   text-align: center;
   flex: 1;
   min-width: 100px;
 }
 .bar {
   width: 70px;
   margin: 0 auto 14px;
   background: var(--acc);
   border-radius: 10px 10px 5px 5px;
   transition: height 0.3s ease;
   min-height: 5px;
 }
 .bar-label {
   font-size: 14px;
   color: var(--mut);
   font-weight: 500;
   line-height: 1.5;
 }
 /* Risk Analysis grid */
 .risk-grid {
   display: grid;
   grid-template-columns: repeat(3, 1fr);
   gap: 24px;
   margin-top: 20px;
 }
 .risk-item {
   background: #FAFAF7;
   border: 1px solid var(--border);
   border-radius: 20px;
   padding: 24px 20px;
   text-align: center;
   transition: transform 0.2s;
 }
 .risk-item:hover { transform: translateY(-5px); }
 .risk-label {
   font-size: 13px;
   text-transform: uppercase;
   letter-spacing: 1px;
   color: var(--mut);
   margin-bottom: 12px;
 }
 .risk-value {
   font-size: 32px;
   font-weight: 800;
   margin: 10px 0;
   text-transform: uppercase;
 }
 .risk-desc {
   font-size: 13px;
   color: var(--mut);
   line-height: 1.4;
 }
 @media (max-width: 780px) {
   .risk-grid { grid-template-columns: 1fr; gap: 20px; }
   .bar-chart { flex-direction: column; align-items: center; }
   .bar { width: 90px; }
 }

 /* Pricing & Version grids */
 .pricing-grid, .version-grid {
   display: grid;
   grid-template-columns: repeat(3, 1fr);
   gap: 28px;
   margin: 36px 0 20px;
 }
 .pricing-card, .version-card {
   background: #FFFFFF;
   border: 1px solid var(--border);
   border-radius: 28px;
   padding: 32px 24px 36px;
   text-align: center;
   transition: all 0.25s ease;
   position: relative;
   display: flex;
   flex-direction: column;
 }
 .pricing-card ul, .version-card ul {
   flex: 1;
 }
 .pricing-btn-wrap {
   margin-top: auto;
 }
 .version-card {
   cursor: pointer;
 }
 .pricing-card:hover, .version-card:hover {
   transform: translateY(-8px);
   border-color: var(--acc);
   box-shadow: 0 12px 28px -12px rgba(15,118,110,0.15);
 }
 .pricing-card.popular, .version-card.popular {
   border: 2px solid var(--acc);
   background: linear-gradient(160deg, rgba(15,118,110,0.03), #FFFFFF);
 }
 .badge {
   position: absolute;
   top: -14px;
   left: 50%;
   transform: translateX(-50%);
   font-size: 13px;
   font-weight: 600;
   background: var(--acc);
   color: #FFFFFF;
   padding: 5px 16px;
   border-radius: 40px;
   white-space: nowrap;
 }
 .pricing-card h3, .version-card h3 {
   font-size: 28px;
   margin: 18px 0 14px;
 }
 .price {
   font-size: 42px;
   font-weight: 800;
   color: var(--acc);
   margin: 20px 0;
 }
 .price span {
   font-size: 16px;
   font-weight: 400;
   color: var(--mut);
 }
 .pricing-card ul, .version-card ul {
   list-style: none;
   padding: 0;
   margin: 28px 0;
   text-align: left;
   display: inline-block;
 }
 .pricing-card li, .version-card li {
   margin: 14px 0;
   font-size: 15px;
   color: var(--mut);
   padding-left: 28px;
   position: relative;
 }
 .pricing-card li::before, .version-card li::before {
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
   margin-top: 16px;
 }
 .revenue-allocation-card {
   background: #FFFFFF;
   border: 1px solid var(--border);
   border-radius: 28px;
   padding: 28px;
   margin-bottom: 36px;
 }

 /* About Us: Mission & Team */
 .mission-grid {
   display: grid;
   grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
   gap: 28px;
   margin: 32px 0 24px;
 }
 .mission-item {
   background: #FFFFFF;
   border: 1px solid var(--border);
   border-radius: 28px;
   padding: 28px 24px;
   transition: all 0.2s;
 }
 .mission-item:hover {
   border-color: var(--acc);
   transform: translateY(-5px);
 }
 .mission-item h3 {
   font-size: 26px;
   margin-bottom: 20px;
   color: var(--acc);
 }
 .mission-item ul {
   margin: 0;
   padding-left: 24px;
 }
 .mission-item li {
   margin: 12px 0;
   color: var(--mut);
   line-height: 1.6;
 }

 .team-grid {
   display: grid;
   grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
   gap: 32px;
   margin-top: 36px;
 }
 .team-card {
   background: #FFFFFF;
   border: 1px solid var(--border);
   border-radius: 32px;
   padding: 32px 24px 28px;
   text-align: center;
   transition: all 0.25s ease;
 }
 .team-card:hover {
   transform: translateY(-8px);
   border-color: var(--acc);
   box-shadow: 0 12px 24px -12px rgba(15,118,110,0.1);
 }
 .avatar {
   font-size: 64px;
   margin-bottom: 20px;
   display: inline-block;
   background: rgba(15,118,110,0.05);
   width: 110px;
   height: 110px;
   line-height: 110px;
   border-radius: 60px;
   text-align: center;
   border: 1px solid rgba(15,118,110,0.15);
 }
 .team-card h3 {
   font-size: 26px;
   margin: 16px 0 8px;
   color: var(--ink);
 }
 .role {
   font-size: 14px;
   font-weight: 600;
   letter-spacing: 1px;
   color: var(--acc);
   text-transform: uppercase;
   margin-bottom: 22px;
 }
 .team-card p {
   font-size: 15px;
   line-height: 1.6;
   color: var(--mut);
   margin: 0;
   padding: 0 8px;
 }

 /* Auth form */
 .auth-card {
   max-width: 520px;
   margin: 50px auto;
   text-align: center;
 }
 .auth-toggle {
   margin-top: 28px;
   font-size: 16px;
 }
 .auth-toggle a {
   color: var(--acc);
   text-decoration: none;
   font-weight: 500;
 }
 .error-msg {
   background: rgba(220,38,38,0.08);
   border: 1px solid var(--red);
   border-radius: 14px;
   padding: 14px;
   color: var(--red);
   font-size: 15px;
   margin-bottom: 24px;
 }
</style>
"""


LAYOUT = """
<!doctype html>
<html lang="{{ lang }}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }} — CrossTax AI</title>
""" + BASE_CSS + """
<style>
 .lang-switch { display:flex; gap:0; border:1px solid var(--border); border-radius:8px; overflow:hidden; margin-right:8px; }
 .lang-btn { background:transparent; border:none; padding:6px 12px; font-size:13px; font-weight:500; color:var(--mut); cursor:pointer; transition:all .15s; white-space:nowrap; }
 .lang-btn:hover { background:var(--soft); color:var(--ink); }
 .lang-btn.active { background:var(--acc); color:#fff; }
</style>
</head><body>
<div class="wrap">
<header>
 <div class="brand">Cross<span>Tax</span> AI</div>
 <nav>
   <a href="{{ url_for('index') }}">{{ t('nav_home') }}</a>
   <a href="{{ url_for('analyze') }}">{{ t('nav_analysis') }}</a>
   <a href="{{ url_for('revenue') }}">{{ t('nav_pricing') }}</a>
   <a href="{{ url_for('about') }}">{{ t('nav_how') }}</a>
   <a href="{{ url_for('about_us') }}">{{ t('nav_about') }}</a>
 </nav>
 <div class="auth-area">
   <div class="lang-switch">
     <button class="lang-btn {{ 'active' if lang == 'en' else '' }}" onclick="setLang('en')">EN</button>
     <button class="lang-btn {{ 'active' if lang == 'zh_cn' else '' }}" onclick="setLang('zh_cn')">简中</button>
     <button class="lang-btn {{ 'active' if lang == 'zh_tw' else '' }}" onclick="setLang('zh_tw')">繁中</button>
   </div>
   {% if session.get('logged_in') %}
   <div class="user-menu">
     <span class="user-name">{{ session.get('username', 'User') }}</span>
     <form method="POST" action="{{ url_for('logout') }}" style="margin:0">
       <button type="submit" class="logout-btn">{{ t('sign_out') }}</button>
     </form>
   </div>
   {% else %}
   <a href="{{ url_for('login_page') }}" class="signin-btn">{{ t('sign_in') }}</a>
   {% endif %}
 </div>
</header>
{{ body|safe }}
<div class="site-disclaimer">{{ t('disclaimer') }}</div>
<footer>{{ t('footer') }}</footer>
</div>
<script>
function setLang(code) {
  fetch("{{ url_for('set_lang') }}", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lang: code })
  }).then(function(res) { if (res.ok) location.reload(); });
}
</script>
</body></html>
"""

# ---------------------------------------------------------------------------
# Auth Pages Templates
# ---------------------------------------------------------------------------

LOGIN_PAGE = """
<div class="auth-card card">
  <h1>{{ t('auth_sign_in') }}</h1>
  {% if error %}
    <div class="error-msg">{{ error }}</div>
  {% endif %}
  <form method="POST" action="{{ url_for('login_page') }}">
    <div class="field-item">
      <label>{{ t('auth_username') }}</label>
      <input type="text" name="username" required autofocus>
    </div>
    <div class="field-item">
      <label>{{ t('auth_password') }}</label>
      <input type="password" name="password" required>
    </div>
    <button type="submit" class="btn" style="width:100%; margin-top:24px;">{{ t('sign_in') }}</button>
  </form>
  <div class="auth-toggle">
    {{ t('auth_no_account') }} <a href="{{ url_for('register_page') }}">{{ t('auth_create') }}</a>
  </div>
</div>
"""

REGISTER_PAGE = """
<div class="auth-card card">
  <h1>{{ t('auth_register') }}</h1>
  {% if error %}
    <div class="error-msg">{{ error }}</div>
  {% endif %}
  <form method="POST" action="{{ url_for('register_page') }}">
    <div class="field-item">
      <label>{{ t('auth_username') }}</label>
      <input type="text" name="username" required autofocus>
    </div>
    <div class="field-item">
      <label>{{ t('auth_password') }}</label>
      <input type="password" name="password" required>
    </div>
    <div class="field-item">
      <label>{{ t('auth_confirm') }}</label>
      <input type="password" name="confirm_password" required>
    </div>
    <button type="submit" class="btn" style="width:100%; margin-top:24px;">{{ t('auth_register_btn') }}</button>
  </form>
  <div class="auth-toggle">
    {{ t('auth_has_account') }} <a href="{{ url_for('login_page') }}">{{ t('sign_in') }}</a>
  </div>
</div>
"""

VERSION_SELECTION = """
<h1 style="text-align:center; margin-bottom:12px;">{{ t('ver_h1') }}</h1>
<p style="text-align:center; color:var(--mut); margin-bottom:40px;">{{ t('ver_desc') }}</p>
<div class="version-grid">
  <div class="version-card" onclick="selectVersion('regular')">
    <h3>Regular</h3>
    <div class="price">Free<span></span></div>
    <ul>
      <li>Basic scenario comparison (A/B/C)</li>
      <li>Risk dashboard</li>
      <li>5 analyses per day</li>
      <li>Email support</li>
    </ul>
    <button class="btn secondary btn-block" onclick="event.stopPropagation(); selectVersion('regular')">{{ t('ver_select') }}</button>
  </div>
  <div class="version-card popular" onclick="selectVersion('pro')">
    <span class="badge pill green">{{ t('pricing_most_popular') }}</span>
    <h3>{{ t('pricing_pro') }}</h3>
    <div class="price">US$39<span>/mo</span></div>
    <ul>
      <li>Full scenario comparison + recommendations</li>
      <li>Priority risk alerts</li>
      <li>PDF report export</li>
      <li>Unlimited analyses</li>
    </ul>
    <button class="btn btn-block" onclick="event.stopPropagation(); selectVersion('pro')">{{ t('ver_select') }}</button>
  </div>
  <div class="version-card" onclick="selectVersion('enterprise')">
    <h3>{{ t('pricing_enterprise') }}</h3>
    <div class="price">US$199<span>/mo</span></div>
    <ul>
      <li>Multi‑entity & group structures</li>
      <li>API access & custom integration</li>
      <li>Dedicated account manager</li>
      <li>SLA & compliance monitoring</li>
    </ul>
    <button class="btn secondary btn-block" onclick="event.stopPropagation(); selectVersion('enterprise')">{{ t('ver_select') }}</button>
  </div>
</div>
<script>
function selectVersion(version) {
  fetch("{{ url_for('select_version') }}", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ version: version })
  }).then(res => {
    if (res.ok) window.location.href = "{{ url_for('index') }}";
  });
}
</script>
"""

# ---------------------------------------------------------------------------
# Site pages
# ---------------------------------------------------------------------------

HOME = """
<div class="hero">
 <h1>{{ t('home_h1') }}</h1>
 <p>{{ t('home_desc') }}</p>
 <div class="kpi">
   <div>{{ t('home_kpi1') }}</div>
   <div>{{ t('home_kpi2') }}</div>
   <div>{{ t('home_kpi3') }}</div>
 </div>
 <p style="margin-top:28px"><a class="btn" href="{{ url_for('analyze') }}">{{ t('home_start') }}</a></p>
</div>
<div class="grid cols-3">
 <div class="card"><h3>{{ t('home_card1_title') }}</h3><p>{{ t('home_card1_desc') }}</p></div>
 <div class="card"><h3>{{ t('home_card2_title') }}</h3><p>{{ t('home_card2_desc') }}</p></div>
 <div class="card"><h3>{{ t('home_card3_title') }}</h3><p>{{ t('home_card3_desc') }}</p></div>
</div>
"""

# Combined "How It Works" page (original 4 modules + Example content)
HOW_IT_WORKS_WITH_EXAMPLE = """
<h1>{{ t('how_h1') }}</h1>
<div class="card"><h2>{{ t('how_s1_title') }}</h2><p>{{ t('how_s1_desc') }}</p></div>
<div class="card"><h2>{{ t('how_s2_title') }}</h2><p>{{ t('how_s2_desc') }}</p></div>
<div class="card"><h2>{{ t('how_s3_title') }}</h2><p>{{ t('how_s3_desc') }}</p></div>
<div class="card"><h2>{{ t('how_s4_title') }}</h2><p>{{ t('how_s4_desc') }}</p></div>

<!-- Example section (moved from separate Example page) -->
<div class="card">
  <h2>Example: Shenzhen E‑Commerce Seller</h2>
  <p>A Shenzhen‑based company manufactures products in mainland China, invoices through a Hong Kong entity, and sells primarily to US customers via Amazon. It has <b>no US inventory or employees</b>, but a <b>high share of US customers</b> creates potential economic nexus.</p>
  <div class="grid cols-2" style="margin-top:24px">
    <div>
      <h3>Structure Snapshot</h3>
      <table style="width:100%;border-collapse:collapse">
        <tr><td style="padding:6px 0;color:var(--mut)">🇭🇰 HK Entity</td><td><b>Yes</b></td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">🇨🇳 China Entity</td><td><b>Yes</b></td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">🇺🇸 US Entity</td><td>No</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">⚙️ Manufacturing</td><td>China</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">💡 IP Location</td><td>Hong Kong</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">📄 Invoicing</td><td>Hong Kong</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">🛒 Market</td><td>United States</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">📦 Channel</td><td>Amazon</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">📍 US Inventory</td><td>No</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">👥 US Employees</td><td>No</td></tr>
        <tr><td style="padding:6px 0;color:var(--mut)">📊 US Customer Ratio</td><td><b>High</b></td></tr>
      </table>
    </div>
    <div>
      <h3>Risk Exposure (Automatic)</h3>
      <div class="risk-grid" style="grid-template-columns:1fr;margin-top:0">
        <div class="risk-item">
          <div class="risk-label">US Nexus Risk</div>
          <div class="risk-value" style="color:var(--yellow)">MEDIUM</div>
          <div class="risk-desc">High US customer share may trigger economic nexus</div>
        </div>
        <div class="risk-item">
          <div class="risk-label">Transfer Pricing Risk</div>
          <div class="risk-value" style="color:var(--red)">HIGH</div>
          <div class="risk-desc">China manufacturing + HK invoicing</div>
        </div>
        <div class="risk-item">
          <div class="risk-label">Overall Risk</div>
          <div class="risk-value" style="color:var(--red)">HIGH</div>
          <div class="risk-desc">Multiple factors → Scenario B recommended</div>
        </div>
      </div>
      <p style="margin-top:20px">The system evaluates trade‑offs and <b>recommends Scenario B</b> — balanced tax efficiency with manageable compliance risk. It also suggests strengthening Hong Kong substance and preparing transfer pricing documentation.</p>
    </div>
  </div>
  <div style="text-align:center;margin-top:36px">
    <a href="{{ url_for('example_run') }}" class="btn" style="padding:14px 40px;font-size:16px">{{ t('how_example_btn') }}</a>
    <p style="margin-top:14px;color:var(--mut)">{{ t('how_example_note') }}</p>
  </div>
</div>
"""

REVENUE = """
<h1>{{ t('pricing_h1') }}</h1>
<div class="revenue-allocation-card">
  <h2>Illustrative Allocation for a US$2M+ SME</h2>
  <div class="grid cols-3" style="margin-top:20px">
    <div class="card" style="text-align:center; background: #FAFAF7;">
      <b>Mainland China</b><br>
      <span style="font-size:28px;font-weight:700">US$900,000</span><br>
      <div class="profit-bar"><span class="profit-fill cn" style="width:45%"></span></div>
      <span style="font-size:14px;color:var(--mut)">45%</span>
    </div>
    <div class="card" style="text-align:center; background: #FAFAF7;">
      <b>Hong Kong</b><br>
      <span style="font-size:28px;font-weight:700">US$700,000</span><br>
      <div class="profit-bar"><span class="profit-fill hk" style="width:35%"></span></div>
      <span style="font-size:14px;color:var(--mut)">35%</span>
    </div>
    <div class="card" style="text-align:center; background: #FAFAF7;">
      <b>United States</b><br>
      <span style="font-size:28px;font-weight:700">US$400,000</span><br>
      <div class="profit-bar"><span class="profit-fill us" style="width:20%"></span></div>
      <span style="font-size:14px;color:var(--mut)">20%</span>
    </div>
  </div>
</div>
<div class="card" style="background: linear-gradient(160deg, #FFFFFF 0%, #FAFAF7 100%);">
  <h2>{{ t('pricing_h2') }}</h2>
  <div class="pricing-grid">
    <div class="pricing-card">
      <h3>{{ t('pricing_explorer') }}</h3>
      <div class="price">Free<span>/mo</span></div>
      <ul>
        <li>{{ t('pricing_feat_basic') }}</li>
        <li>{{ t('pricing_feat_10') }}</li>
        <li>{{ t('pricing_feat_pre') }}</li>
      </ul>
      <div class="pricing-btn-wrap"><a class="btn secondary btn-block" href="{{ url_for('analyze') }}">{{ t('pricing_get_started') }}</a></div>
    </div>
    <div class="pricing-card popular">
      <span class="badge pill green">{{ t('pricing_most_popular') }}</span>
      <h3>{{ t('pricing_pro') }}</h3>
      <div class="price">US$39<span>/mo</span></div>
      <ul>
        <li>{{ t('pricing_feat_full') }}</li>
        <li>{{ t('pricing_feat_risk') }}</li>
        <li>{{ t('pricing_feat_pdf') }}</li>
        <li>{{ t('pricing_feat_50') }}</li>
      </ul>
      <div class="pricing-btn-wrap"><a class="btn btn-block" href="{{ url_for('analyze') }}">{{ t('pricing_get_started') }}</a></div>
    </div>
    <div class="pricing-card">
      <h3>{{ t('pricing_enterprise') }}</h3>
      <div class="price">US$199<span>/mo</span></div>
      <ul>
        <li>{{ t('pricing_feat_unlim') }}</li>
        <li>{{ t('pricing_feat_multi') }}</li>
        <li>{{ t('pricing_feat_hist') }}</li>
        <li>{{ t('pricing_feat_prio') }}</li>
      </ul>
      <div class="pricing-btn-wrap"><a class="btn secondary btn-block" href="{{ url_for('analyze') }}">{{ t('pricing_get_started') }}</a></div>
    </div>
  </div>
</div>
<p style="margin-top:28px"><a class="btn" href="{{ url_for('analyze') }}">{{ t('pricing_launch') }}</a></p>
"""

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
      <h3>Christina</h3>
      <div class="role">Technology & Product Lead</div>
      <p>Architects the CrossTax AI platform and ensures a seamless user experience.</p>
    </div>
    <div class="team-card">
      <div class="avatar">⚖️</div>
      <h3>Stella</h3>
      <div class="role">Compliance & Regulatory Counsel</div>
      <p>Monitors evolving tax legislation and keeps our solutions compliant across jurisdictions.</p>
    </div>
  </div>
</div>
"""

FORM = """
<div style="text-align:center;margin-bottom:32px">
  <h1 style="font-size:38px;margin-bottom:8px">{{ t('form_h1') }}</h1>
  <p style="color:var(--mut);font-size:17px;margin:0">{{ t('form_desc') }}</p>
</div>
<form method="POST" action="{{ url_for('analyze') }}" class="card" style="border:1px solid var(--border);background:#FFFFFF;">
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
    <!-- Row 3: Quantitative Inputs -->
    <div class="form-row cols-3">
      <div class="form-group">
        <div class="group-title"><span class="pill blue">⑦</span> Annual Revenue</div>
        <div class="fields">
          <div class="field-item"><label>💰 Annual revenue (US$)</label><input type="number" name="annual_revenue_amount" placeholder="e.g. 3500000" min="0" step="any" style="text-align:center;font-size:18px;padding:16px;" value="3500000"></div>
        </div>
      </div>
      <div class="form-group">
        <div class="group-title"><span class="pill blue">⑧</span> Cost Ratio</div>
        <div class="fields">
          <div class="field-item"><label>📉 Cost / Revenue ratio (0–1)</label><input type="number" name="cost_ratio" placeholder="e.g. 0.65" min="0" max="1" step="0.01" style="text-align:center;font-size:18px;padding:16px;" value="0.65"></div>
          <div style="font-size:12px;color:var(--mut);text-align:center;margin-top:4px;">0 = all profit · 1 = no profit</div>
        </div>
      </div>
      <div class="form-group">
        <div class="group-title"><span class="pill blue">⑨</span> US Sales Share</div>
        <div class="fields">
          <div class="field-item"><label>🇺🇸 US sales / Total sales (0–1)</label><input type="number" name="us_sales_ratio" placeholder="e.g. 0.70" min="0" max="1" step="0.01" style="text-align:center;font-size:18px;padding:16px;" value="0.70"></div>
          <div style="font-size:12px;color:var(--mut);text-align:center;margin-top:4px;">Share of revenue from US customers</div>
        </div>
      </div>
    </div>
  </div>
  <div style="text-align:center;margin-top:32px">
    <button class="btn" type="submit" style="padding:16px 48px;font-size:18px;">{{ t('form_analyze') }}</button>
  </div>
</form>
"""

LOADING = """
<div class="loading-container">
  <div class="spinner"></div>
  <h2 style="margin-top:28px;color:var(--acc)">{{ t('loading_h2') }}</h2>
  <div class="loading-steps">
    <div class="loading-step">{{ t('loading_s1') }}</div>
    <div class="loading-step">{{ t('loading_s2') }}</div>
    <div class="loading-step">{{ t('loading_s3') }}</div>
    <div class="loading-step">{{ t('loading_s4') }}</div>
  </div>
  <p style="color:var(--mut);margin-top:36px">{{ t('loading_redirect') }}</p>
</div>
<script>
  setTimeout(function() {
    window.location.href = "{{ url_for('results') }}";
  }, 3500);
</script>
"""

DASHBOARD_FULL = """
<h1 style="text-align:center;margin-bottom:8px">{{ t('dash_h1') }}</h1>
<div style="text-align:center;margin-bottom:28px">
  <span class="pill green" style="font-size:14px;padding:6px 18px;">{{ t('dash_complete') }}</span>
  <div style="margin-top:10px;font-size:14px;color:var(--mut)">{{ t('dash_based_on') }} <b style="color:var(--ink)">{{ result.kpi.revenue_display }}</b> · {{ t('dash_est_profit') }} <b style="color:var(--ink)">{{ result.kpi.profit_display }}</b> ({{ t('dash_cost_ratio') }} {{ result.kpi.cost_ratio_display }}) · {{ t('dash_us_share') }} <b style="color:var(--ink)">{{ result.kpi.us_sales_ratio_display }}</b></div>
</div>

<!-- KPI Stat Cards -->
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-bottom:28px">
  <div style="background:#FFFFFF;border:1px solid var(--border);border-radius:16px;padding:22px 20px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:48px;opacity:.06;font-weight:900">◎</div>
    <div style="font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:6px">{{ t('dash_optimal') }}</div>
    <div style="font-size:34px;font-weight:800;color:var(--green)">{{ result.kpi.optimal_rate }}</div>
  </div>
  <div style="background:#FFFFFF;border:1px solid var(--border);border-radius:16px;padding:22px 20px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:48px;opacity:.06;font-weight:900">◉</div>
    <div style="font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:6px">{{ t('dash_recommended') }}</div>
    <div style="font-size:34px;font-weight:800;color:var(--acc)">{{ result.kpi.recommended_rate }}</div>
    <div style="font-size:12px;color:var(--mut);margin-top:4px">Scenario {{ result.recommended }}</div>
  </div>
  <div style="background:#FFFFFF;border:1px solid var(--border);border-radius:16px;padding:22px 20px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:48px;opacity:.06;font-weight:900">$</div>
    <div style="font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:6px">{{ t('dash_savings') }}</div>
    <div style="font-size:34px;font-weight:800;color:var(--green)">{{ result.kpi.potential_savings }}</div>
  </div>
  <div style="background:#FFFFFF;border:1px solid var(--border);border-radius:16px;padding:22px 20px;position:relative;overflow:hidden">
    <div style="position:absolute;top:-10px;right:-6px;font-size:48px;opacity:.06;font-weight:900">!</div>
    <div style="font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;margin-bottom:6px">{{ t('dash_risk_alerts') }}</div>
    <div style="font-size:34px;font-weight:800;color:var(--yellow)">{{ result.kpi.risk_summary }}</div>
  </div>
</div>

<!-- Tabs -->
<div class="tabs">
  <button class="tab-btn active" onclick="switchTab(event, 'tab1')">{{ t('dash_tab1') }}</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab2')">{{ t('dash_tab2') }}</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab3')">{{ t('dash_tab3') }}</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab4')">{{ t('dash_tab4') }}</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab5')">{{ t('dash_tab5') }}</button>
  <button class="tab-btn" onclick="switchTab(event, 'tab6')">{{ t('dash_tab6') }}</button>
</div>

<!-- Tab 1: Scenario Comparison -->
<div id="tab1" class="tab-pane active">
  <div class="grid cols-3">
    {% for code in ['A','B','C'] %}
    {% set s = result.scenarios[code] %}
    {% set n = s.numbers %}
    <div class="card {{ 'rec-card' if code == result.recommended else '' }}" style="position:relative;{% if code == result.recommended %}border:1px solid rgba(15,118,110,.3);background:linear-gradient(160deg,rgba(15,118,110,.03) 0%,#FFFFFF 100%);{% endif %}">
      {% if code == result.recommended %}<div style="position:absolute;top:-12px;right:20px;"><span class="pill green" style="font-size:11px;padding:4px 12px;">RECOMMENDED</span></div>{% endif %}
      <h3 style="display:flex;align-items:center;gap:10px;margin-bottom:16px">
        Scenario {{ code }}
        <span class="pill {{ 'green' if s.risk == 'very low' or s.risk == 'low' else ('red' if s.risk == 'high' else 'yellow') }}">{{ s.risk }} risk</span>
      </h3>
      <div style="display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:16px">
        <div>
          <div style="font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px">Effective Tax Rate</div>
          <div style="font-size:34px;font-weight:800;color:{% if code == result.recommended %}var(--green){% elif s.risk == 'high' %}var(--red){% else %}var(--acc){% endif %}">{{ n.effective_rate }}%</div>
        </div>
        <div style="text-align:right">
          <div style="font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.8px">Est. Tax</div>
          <div style="font-size:22px;font-weight:700;color:var(--ink)">US${{ "{:,.0f}".format(n.total_tax) }}</div>
        </div>
      </div>
      <div style="border-top:1px solid var(--border);padding-top:14px;margin-top:6px">
        <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:8px">
          <span style="color:var(--mut)">🇭🇰 HK {{ s.profit_allocation.HK }}%</span>
          <span style="color:var(--ink);font-weight:600">US${{ "{:,.0f}".format(n.hk_profit) }}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:8px">
          <span style="color:var(--mut)">🇨🇳 CN {{ s.profit_allocation.China }}%</span>
          <span style="color:var(--ink);font-weight:600">US${{ "{:,.0f}".format(n.cn_profit) }}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:10px">
          <span style="color:var(--mut)">🇺🇸 US {{ s.profit_allocation.US }}%</span>
          <span style="color:var(--ink);font-weight:600">US${{ "{:,.0f}".format(n.us_profit) }}</span>
        </div>
        <div class="profit-bar" style="height:12px;border-radius:6px;overflow:hidden;display:flex">
          <span class="profit-fill hk" style="width:{{ s.profit_allocation.HK }}%"></span>
          <span class="profit-fill cn" style="width:{{ s.profit_allocation.China }}%"></span>
          <span class="profit-fill us" style="width:{{ s.profit_allocation.US }}%"></span>
        </div>
      </div>
    </div>
    {% endfor %}
  </div>
</div>

<!-- Tab 2: Tax Breakdown -->
<div id="tab2" class="tab-pane">
  <div class="card">
    <h2>Tax Burden Comparison</h2>
    <div class="bar-chart">
      {% set max_tax = [result.scenarios.A.numbers.total_tax, result.scenarios.B.numbers.total_tax, result.scenarios.C.numbers.total_tax] | max %}
      {% for code in ['A','B','C'] %}
      {% set n = result.scenarios[code].numbers %}
      <div class="bar-col">
        <div class="bar" style="height: {{ (n.total_tax / max_tax * 160) | int }}px; background: {% if code == result.recommended %}var(--green){% elif result.scenarios[code].risk == 'high' %}var(--red){% else %}var(--acc){% endif %};"></div>
        <div class="bar-label">Scenario {{ code }}<br>US${{ "{:,.0f}".format(n.total_tax) }}</div>
      </div>
      {% endfor %}
    </div>
    <p style="margin-top:20px; color:var(--mut);">Scenario {{ result.recommended }} offers the best balance between tax efficiency and risk, with an effective rate of {{ result.scenarios[result.recommended].numbers.effective_rate }}%.</p>
  </div>
  <div class="card">
    <h2>AI Income Sourcing Recommendation</h2>
    <p>Based on your value chain (manufacturing in {{ inputs.manufacturing_location }}, IP in {{ inputs.ip_location }}, invoicing by {{ inputs.invoicing_entity }}), the optimal profit allocation should reflect:</p>
    <ul style="color:var(--ink);padding-left:24px;">
      <li>China manufacturing entity should retain a base profit margin (routine manufacturing return).</li>
      <li>Hong Kong entity, as the IP holder and principal, should earn the residual profit from intangibles.</li>
      <li>US market contribution should be compensated with a limited marketing services fee.</li>
    </ul>
    <p style="margin-top:14px;">This aligns with the recommended Scenario {{ result.recommended }} allocation: HK {{ result.scenarios[result.recommended].profit_allocation.HK }}% / CN {{ result.scenarios[result.recommended].profit_allocation.China }}% / US {{ result.scenarios[result.recommended].profit_allocation.US }}%.</p>
  </div>
</div>

<!-- Tab 3: Risk Analysis -->
<div id="tab3" class="tab-pane">
  <div class="card" style="border:1px solid rgba(15,118,110,.2);background:#FFFFFF;">
    <h2 style="margin-top:0;font-size:22px">Risk Dashboard</h2>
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
    <div class="risk-grid" style="margin-top:20px;">
      <div class="risk-item">
        <div class="risk-label">Scale Risk (Revenue)</div>
        <div class="risk-value" style="color:{% if result.scale_risk == 'high' %}var(--red){% elif result.scale_risk == 'medium' %}var(--yellow){% else %}var(--green){% endif %}">{{ result.scale_risk }}</div>
        <div class="risk-desc">{% if result.scale_risk == 'high' %}Higher scrutiny at this revenue level{% elif result.scale_risk == 'medium' %}Moderate audit exposure{% else %}Below typical audit thresholds{% endif %}</div>
      </div>
      <div class="risk-item">
        <div class="risk-label">Profitability Risk (Cost Ratio)</div>
        <div class="risk-value" style="color:{% if result.profitability_risk == 'high' %}var(--red){% else %}var(--green){% endif %}">{{ result.profitability_risk }}</div>
        <div class="risk-desc">{% if result.profitability_risk == 'high' %}Margin structure increases TP sensitivity{% else %}Moderate margins — manageable TP exposure{% endif %}</div>
      </div>
      <div class="risk-item">
        <div class="risk-label">US Revenue Concentration</div>
        <div class="risk-value" style="color:{% if result.kpi.us_sales_ratio_display|replace('%','')|int > 60 %}var(--red){% elif result.kpi.us_sales_ratio_display|replace('%','')|int > 40 %}var(--yellow){% else %}var(--green){% endif %}">{{ result.kpi.us_sales_ratio_display }}</div>
        <div class="risk-desc">{% if result.kpi.us_sales_ratio_display|replace('%','')|int > 60 %}High US concentration increases enforcement risk{% else %}Diversified revenue base{% endif %}</div>
      </div>
    </div>
  </div>
  <div class="card">
    <h2>Detailed Risk Drivers</h2>
    {% for section in result.advisory_sections if section.title == 'Key Risk Drivers' %}
    <p style="white-space:pre-wrap; font-size:16px;">{{ section.content }}</p>
    {% endfor %}
  </div>
</div>

<!-- Tab 4: Trade-off Analysis -->
<div id="tab4" class="tab-pane">
  <div class="card">
    <h2>Tax Burden vs. Risk Trade‑off</h2>
    <p style="color:var(--mut);margin-bottom:20px;">The chart below illustrates the relative position of each scenario on the tax efficiency‑compliance risk spectrum.</p>
    <div class="tradeoff-2d">
      <div class="axis-y">
        <span>Low Risk</span>
        <span>High Risk</span>
      </div>
      <div class="chart-area">
        <div class="dot" style="left:15%;top:25%;background:var(--green);" title="Scenario A"></div>
        <div class="dot-label" style="left:15%;top:calc(25% + 16px);">Scenario A<br>(Aggressive)</div>
        <div class="dot" style="left:50%;top:50%;background:var(--acc);" title="Scenario B"></div>
        <div class="dot-label" style="left:50%;top:calc(50% + 16px);">Scenario B<br>(Balanced)</div>
        <div class="dot" style="left:85%;top:80%;background:var(--yellow);" title="Scenario C"></div>
        <div class="dot-label" style="left:85%;top:calc(80% + 16px);">Scenario C<br>(Conservative)</div>
      </div>
    </div>
    <div class="axis-x" style="margin-left:50px;">
      <span>Low Tax Burden</span>
      <span>High Tax Burden</span>
    </div>
    {% for section in result.advisory_sections if section.title == 'Tax Burden vs. Risk Trade‑off' %}
    <p style="white-space:pre-wrap;margin-top:28px;font-size:15px;color:var(--mut);">{{ section.content }}</p>
    {% endfor %}
  </div>
</div>

<!-- Tab 5: Insights & Advisory -->
<div id="tab5" class="tab-pane">
  <div class="card">
    <h2>Why Scenario {{ result.recommended }}?</h2>
    {% for section in result.advisory_sections if section.title == 'Recommendation Rationale' %}
    <p style="font-size:17px;line-height:1.7">{{ section.content }}</p>
    {% endfor %}
    <div style="margin-top:28px;background:#FAFAF7;border-radius:14px;padding:24px;">
      <span style="color:var(--acc);font-weight:600;">Key Insight:</span> {{ result.key_insights[0]|safe }}
    </div>
  </div>
  <div class="card">
    <h2>Assumptions & Limitations</h2>
    {% for section in result.advisory_sections if section.title == 'Assumptions & Limitations' %}
    <p style="white-space:pre-wrap;font-size:15px;line-height:1.6;">{{ section.content }}</p>
    {% endfor %}
  </div>
</div>

<!-- Tab 6: Suggestions -->
<div id="tab6" class="tab-pane">
  <div class="card">
    <h2>Actionable Improvements</h2>
    {% for section in result.advisory_sections if section.title == 'Strategic Suggestions' %}
    <p style="white-space:pre-wrap;font-size:16px;line-height:1.7">{{ section.content }}</p>
    {% endfor %}
  </div>
  <div class="card">
    <h2>Scenario Interpretation</h2>
    {% for section in result.advisory_sections if section.title == 'Scenario Interpretation' %}
    <p style="white-space:pre-wrap;font-size:15px;line-height:1.6;">{{ section.content }}</p>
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

# ---------------------------------------------------------------------------
# Flask routes (with authentication)
# ---------------------------------------------------------------------------

def render_page(title: str, body_template: str, **ctx):
    ctx["t"] = t
    ctx["lang"] = get_lang()
    body = render_template_string(body_template, **ctx)
    return render_template_string(LAYOUT, title=title, body=body, t=t, lang=get_lang())


@app.route("/")
def index():
    return render_page("Home", HOME)


@app.route("/about")
def about():
    return render_page("How It Works", HOW_IT_WORKS_WITH_EXAMPLE)


@app.route("/revenue")
def revenue():
    return render_page("Services & Pricing", REVENUE)


@app.route("/about_us")
def about_us():
    return render_page("About Us", ABOUT_US)


@app.route("/example_run")
def example_run():
    """Pre‑fill the analysis with the Shenzhen e-commerce seller example."""
    inputs = {
        "hk_entity": "yes",
        "china_entity": "yes",
        "us_entity": "no",
        "manufacturing_location": "China",
        "ip_location": "HK",
        "invoicing_entity": "HK",
        "sales_market": "US",
        "sales_channel": "Amazon",
        "us_inventory": "no",
        "us_employees": "no",
        "us_customer_ratio": "high",
        "us_state": "none",
        "strategy": "balanced",
        "risk_tolerance": "medium",
        "annual_revenue_amount": 3500000,
        "annual_revenue": "2m_5m",
        "cost_ratio": 0.65,
        "us_sales_ratio": 0.80,
    }
    session["inputs"] = inputs
    return redirect(url_for("results"))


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

    inputs["annual_revenue_amount"] = revenue_value

    # Parse cost_ratio
    cost_ratio_str = request.form.get("cost_ratio", "").strip()
    if cost_ratio_str:
        try:
            cost_ratio_value = float(cost_ratio_str)
            cost_ratio_value = max(0.0, min(1.0, cost_ratio_value))
        except ValueError:
            cost_ratio_value = 0.65
    else:
        cost_ratio_value = 0.65
    inputs["cost_ratio"] = cost_ratio_value

    # Parse us_sales_ratio
    us_sales_ratio_str = request.form.get("us_sales_ratio", "").strip()
    if us_sales_ratio_str:
        try:
            us_sales_ratio_value = float(us_sales_ratio_str)
            us_sales_ratio_value = max(0.0, min(1.0, us_sales_ratio_value))
        except ValueError:
            us_sales_ratio_value = 0.70
    else:
        us_sales_ratio_value = 0.70
    inputs["us_sales_ratio"] = us_sales_ratio_value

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


# ---------------------------------------------------------------------------
# Authentication Routes
# ---------------------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login_page():
    if session.get("logged_in"):
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            return render_page("Sign in", LOGIN_PAGE, error="Username and password are required.")
        if username in users_db and users_db[username] == password:
            session["logged_in"] = True
            session["username"] = username
            # If version already selected, go to index; else go to version selection
            if session.get("selected_version"):
                return redirect(url_for("index"))
            else:
                return redirect(url_for("version_selection"))
        else:
            return render_page("Sign in", LOGIN_PAGE, error="Invalid username or password.")
    return render_page("Sign in", LOGIN_PAGE)


@app.route("/register", methods=["GET", "POST"])
def register_page():
    if session.get("logged_in"):
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not username or not password:
            return render_page("Register", REGISTER_PAGE, error="All fields are required.")
        if password != confirm:
            return render_page("Register", REGISTER_PAGE, error="Passwords do not match.")
        if username in users_db:
            return render_page("Register", REGISTER_PAGE, error="Username already exists.")
        users_db[username] = password
        # Auto login after registration
        session["logged_in"] = True
        session["username"] = username
        return redirect(url_for("version_selection"))
    return render_page("Register", REGISTER_PAGE)


@app.route("/version", methods=["GET"])
def version_selection():
    if not session.get("logged_in"):
        return redirect(url_for("login_page"))
    return render_page("Choose Plan", VERSION_SELECTION)


@app.route("/select_version", methods=["POST"])
def select_version():
    if not session.get("logged_in"):
        return {"error": "Unauthorized"}, 401
    data = request.get_json()
    version = data.get("version")
    if version in ["regular", "pro", "enterprise"]:
        session["selected_version"] = version
        return {"status": "ok"}, 200
    return {"error": "Invalid version"}, 400


@app.route("/logout", methods=["POST"])
def logout():
    session.pop("logged_in", None)
    session.pop("username", None)
    session.pop("selected_version", None)
    return redirect(url_for("index"))


@app.route("/set_lang", methods=["POST"])
def set_lang():
    data = request.get_json()
    lang = data.get("lang", "en")
    if lang in ("en", "zh_cn", "zh_tw"):
        session["lang"] = lang
        return {"status": "ok"}, 200
    return {"error": "Invalid language"}, 400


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