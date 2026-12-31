# ===== Heart Disease Risk Web App =====
!pip install -q gradio
import joblib, gradio as gr

# 1. Save all four models + their tuned thresholds (or load them if the session was reset)
BUNDLE = f'{OUT}/all_models.pkl'
try:
    bundle = {'models': best_models, 'thresholds': thresholds, 'features': list(X.columns)}
    joblib.dump(bundle, BUNDLE)
except NameError:
    bundle = joblib.load(BUNDLE)
MODELS, THR, FEATURES = bundle['models'], bundle['thresholds'], bundle['features']
FINAL = 'Gradient Boosting'
ORDER = [FINAL] + [m for m in MODELS if m != FINAL]
LEVEL = {'Normal': 1, 'Above normal': 2, 'Well above normal': 3}

# Prediction history: kept in a CSV on your Drive so it survives restarts
import os, datetime, zoneinfo
HIST_FILE = f'{OUT}/prediction_history.csv'
HIST_COLS = ['Time', 'Age', 'Gender', 'BP', 'BMI', 'Cholesterol', 'Glucose',
             'Smoker', 'Alcohol', 'Active', 'Risk %', 'Result']
history = pd.read_csv(HIST_FILE) if os.path.exists(HIST_FILE) else pd.DataFrame(columns=HIST_COLS)

# 2. Advice based on the patient's inputs (general guidance, not medical advice)
def advice(p, thr, ap_hi, ap_lo, bmi, chol, gluc, smoke, alco, active):
    tips = []
    if p >= 0.6:
        tips.append("<b>See a doctor soon</b> for a full heart check-up (ECG, blood tests).")
    elif p >= thr:
        tips.append("<b>Book a check-up</b>: your profile shows early warning signs worth confirming.")
    else:
        tips.append("<b>Keep it up</b>: maintain your habits and have a routine check-up yearly.")
    if ap_hi >= 140 or ap_lo >= 90:
        tips.append("Your blood pressure is <b>high</b> (≥140/90). Cut salt, limit processed food, and ask a doctor about treatment.")
    elif ap_hi >= 130 or ap_lo >= 80:
        tips.append("Your blood pressure is <b>elevated</b>. Less salt, regular exercise and monitoring at home help.")
    if bmi >= 30:
        tips.append(f"BMI {bmi:.1f} is in the <b>obese</b> range. Gradual weight loss (5–10%) noticeably lowers heart risk.")
    elif bmi >= 25:
        tips.append(f"BMI {bmi:.1f} is <b>overweight</b>. Aim for a balanced diet and more daily movement.")
    if chol > 1:
        tips.append("Cholesterol is above normal. Eat more vegetables, whole grains and fish; less fried and fatty food.")
    if gluc > 1:
        tips.append("Glucose is above normal. Reduce sugar and refined carbs, and get tested for diabetes.")
    if smoke:
        tips.append("<b>Quitting smoking</b> is one of the biggest single improvements for heart health.")
    if alco:
        tips.append("Limit alcohol; heavy drinking raises blood pressure.")
    if not active:
        tips.append("Aim for <b>150 minutes of moderate activity per week</b> (e.g. brisk walking 30 min, 5 days).")
    return tips

# 3. Prediction + result page
def predict(age, gender, height, weight, ap_hi, ap_lo, cholesterol, gluc, smoke, alco, active):
    global history
    if None in (age, height, weight, ap_hi, ap_lo):
        return "<div class='card warn'>Please fill in every field.</div>", history
    if ap_lo >= ap_hi:
        return "<div class='card warn'>Diastolic pressure must be lower than systolic pressure.</div>", history
    bmi = weight / (height / 100) ** 2
    row = pd.DataFrame([{
        'age': age, 'gender': 1 if gender == 'Male' else 0,
        'ap_hi': ap_hi, 'ap_lo': ap_lo,
        'cholesterol': LEVEL[cholesterol], 'gluc': LEVEL[gluc],
        'smoke': int(smoke), 'alco': int(alco), 'active': int(active),
        'bmi': round(bmi, 1)}])[FEATURES]

    probs = {m: float(MODELS[m].predict_proba(row)[0, 1]) for m in ORDER}
    p, thr = probs[FINAL], THR[FINAL]
    if p >= 0.6:   level, cls = "High risk", "high"
    elif p >= thr: level, cls = "Early warning", "mid"
    else:          level, cls = "Low risk", "low"

    rows = ""
    for m in ORDER:
        flag = probs[m] >= THR[m]
        rows += f"""<tr><td>{m}{' <span class="tag">final</span>' if m == FINAL else ''}</td>
            <td class="barcell"><div class="bar"><div style="width:{probs[m]*100:.0f}%"></div></div></td>
            <td class="num">{probs[m]:.0%}</td>
            <td class="{'yes' if flag else 'no'}">{'At risk' if flag else 'Not at risk'}</td></tr>"""

    # save this prediction to the history table + CSV
    now = datetime.datetime.now(zoneinfo.ZoneInfo('Africa/Addis_Ababa')).strftime('%Y-%m-%d %H:%M')
    yn = lambda v: 'Yes' if v else 'No'
    new = pd.DataFrame([[now, int(age), gender, f"{int(ap_hi)}/{int(ap_lo)}", round(bmi, 1),
                         cholesterol, gluc, yn(smoke), yn(alco), yn(active), round(p * 100, 1), level]],
                       columns=HIST_COLS)
    history = pd.concat([new, history], ignore_index=True)   # newest first
    history.to_csv(HIST_FILE, index=False)

    tips = "".join(f"<li>{t}</li>" for t in advice(p, thr, ap_hi, ap_lo, bmi,
                                                   LEVEL[cholesterol], LEVEL[gluc], smoke, alco, active))
    html = f"""
    <div class="card verdict {cls}">
      <div class="label">Prediction · {FINAL}</div>
      <div class="big">{level}</div>
      <div class="sub">Estimated probability of heart disease: <b>{p:.0%}</b>
        &nbsp;·&nbsp; flagged at ≥ {thr:.0%} &nbsp;·&nbsp; BMI {bmi:.1f}</div>
    </div>
    <div class="card"><div class="label">All four models</div>
      <table>{rows}</table></div>
    <div class="card"><div class="label">Suggestions</div><ul>{tips}</ul></div>
    <div class="note">This tool is a student machine-learning project, not a medical diagnosis.
      Please consult a healthcare professional about your health.</div>"""
    return html, history

def clear_history():
    global history
    history = pd.DataFrame(columns=HIST_COLS)
    if os.path.exists(HIST_FILE):
        os.remove(HIST_FILE)
    return history

# 4. Look and feel: one consistent dark design (forced, so it never mixes light and dark)
CSS = """
body, .gradio-container {background:#0b1120 !important; font-family:Inter, system-ui, sans-serif !important}
.gradio-container {max-width:1150px !important; margin:auto !important}
#title h1 {color:#f1f5f9 !important; font-weight:700; margin-bottom:0}
#title p {color:#94a3b8 !important}
.section {color:#94a3b8 !important; font-size:12px; letter-spacing:.08em; text-transform:uppercase; margin:6px 0 -4px}
.card {background:#111827 !important; border:1px solid #1f2937; border-radius:12px; padding:16px 18px; margin-bottom:12px}
.card, .card * {color:#e5e7eb !important}
.card .label {color:#94a3b8 !important; font-size:12px; letter-spacing:.08em; text-transform:uppercase; margin-bottom:8px}
.card .big {font-size:28px; font-weight:700; color:#f8fafc !important}
.card .sub {color:#cbd5e1 !important; margin-top:4px}
.verdict {border-left:6px solid #64748b}
.verdict.low {border-left-color:#5b8a6b} .verdict.mid {border-left-color:#c49a45} .verdict.high {border-left-color:#c0645b}
.card table {width:100% !important; border-collapse:collapse !important; border:none !important; background:transparent !important}
.card tr, .card td {border:none !important; background:transparent !important}
.card td {padding:9px 6px !important; border-bottom:1px solid #1f2937 !important}
.card td.barcell {width:38%}
.bar {background:#1f2937; border-radius:6px; height:8px; width:100%}
.bar div {background:#94a3b8; height:8px; border-radius:6px}
.num {text-align:right; width:52px; font-variant-numeric:tabular-nums}
.card .yes {color:#e08b82 !important; font-weight:600; white-space:nowrap}
.card .no {color:#8fbf9f !important; white-space:nowrap}
.card .tag {font-size:11px; background:#1f2937; color:#cbd5e1 !important; padding:2px 7px; border-radius:6px; margin-left:4px}
.card ul {margin:0; padding-left:18px} .card li {margin:7px 0; line-height:1.45}
.card b {color:#f8fafc !important}
.note {font-size:12px; color:#64748b !important; margin-top:2px}
.card.warn, .card.warn * {color:#e08b82 !important}
"""
FORCE_DARK = "() => { document.body.classList.add('dark'); }"

# Gradio 6 takes theme/css/js in launch(); Gradio 5 takes them in Blocks(). This works on both.
STYLE = dict(theme=gr.themes.Base(primary_hue="slate", neutral_hue="slate"),
             css=CSS, js=FORCE_DARK)
GR6 = int(gr.__version__.split('.')[0]) >= 6

with gr.Blocks(title="Heart Disease Risk", **({} if GR6 else STYLE)) as app:
    gr.Markdown("# Heart Disease Risk Predictor\n"
                "Enter the patient's details and press **Predict**. Four models trained on "
                "68,541 patient records estimate the risk.", elem_id="title")
    with gr.Row(equal_height=False):
        with gr.Column(scale=5):
            gr.HTML("<div class='section'>Personal</div>")
            with gr.Row():
                age = gr.Number(value=50, minimum=30, maximum=65, precision=0,
                                label="Age (years)", info="30 to 65")
                gender = gr.Dropdown(["Female", "Male"], value="Female", label="Gender")
            gr.HTML("<div class='section'>Body measurements</div>")
            with gr.Row():
                height = gr.Number(value=165, minimum=120, maximum=220, precision=0, label="Height (cm)")
                weight = gr.Number(value=70, minimum=30, maximum=200, label="Weight (kg)")
            with gr.Row():
                ap_hi = gr.Number(value=120, minimum=80, maximum=240, precision=0,
                                  label="Systolic BP", info="Upper number, mmHg")
                ap_lo = gr.Number(value=80, minimum=40, maximum=160, precision=0,
                                  label="Diastolic BP", info="Lower number, mmHg")
            gr.HTML("<div class='section'>Lab results</div>")
            with gr.Row():
                cholesterol = gr.Dropdown(list(LEVEL), value="Normal", label="Cholesterol")
                gluc = gr.Dropdown(list(LEVEL), value="Normal", label="Glucose")
            gr.HTML("<div class='section'>Lifestyle</div>")
            with gr.Row():
                smoke = gr.Checkbox(label="Smoker")
                alco = gr.Checkbox(label="Drinks alcohol")
                active = gr.Checkbox(value=True, label="Physically active")
            btn = gr.Button("Predict", variant="primary", size="lg")
        with gr.Column(scale=6):
            out = gr.HTML("<div class='card'><div class='label'>Result</div>"
                          "Fill in the details and press <b>Predict</b>.</div>")
    inputs = [age, gender, height, weight, ap_hi, ap_lo, cholesterol, gluc, smoke, alco, active]
    gr.HTML("<div class='section' style='margin-top:18px'>Prediction history (saved to Drive)</div>")
    hist_table = gr.Dataframe(value=history, interactive=False, wrap=True)
    clear_btn = gr.Button("Clear history", size="sm", variant="secondary")
    btn.click(predict, inputs, [out, hist_table])
    clear_btn.click(clear_history, None, hist_table)

app.launch(share=True, **(STYLE if GR6 else {}))
