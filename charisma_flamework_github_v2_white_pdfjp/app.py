from flask import Flask, render_template, request, send_file
from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

from data.content import QUESTIONS, TYPE_RULES, TYPE_COPY, ROADMAP

app = Flask(__name__)

AXES = ["A", "B", "C", "D"]
\1
# --- PDF font (Japanese, stable on Linux/Render) ---
pdfmetrics.registerFont(UnicodeCIDFont('HeiseiKakuGo-W5'))
PDF_FONT = 'HeiseiKakuGo-W5'

def compute_scores(form):
    scores = {a: 0 for a in AXES}
    for qid, axis, _, reverse in QUESTIONS:
        raw = int(form.get(qid, 0))
        val = 4 - raw if reverse else raw
        scores[axis] += val
    return scores

def pick_type(scores):
    for name, cond in TYPE_RULES:
        if cond(scores):
            return name
    return "バランス型"

def normalize(scores):
    return {k: round(v / MAX_PER_AXIS * 100) for k, v in scores.items()}

def build_pdf_bytes(ctype, scores, comment, roadmap):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    # Header
    c.setFont(PDF_FONT, 16)
    c.drawString(20*mm, h - 20*mm, "Charisma FlameWork Report")
    c.setFont(PDF_FONT, 11)
    c.drawString(20*mm, h - 28*mm, f"Type: {ctype}")
    c.drawString(20*mm, h - 34*mm, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    # Scores
    y = h - 48*mm
    c.setFont(PDF_FONT, 12)
    c.drawString(20*mm, y, "Scores")
    y -= 8*mm
    c.setFont(PDF_FONT, 11)
    c.drawString(20*mm, y, f"A (Presence): {scores['A']} / {MAX_PER_AXIS}")
    y -= 6*mm
    c.drawString(20*mm, y, f"B (Projection Space): {scores['B']} / {MAX_PER_AXIS}")
    y -= 6*mm
    c.drawString(20*mm, y, f"C (Embodiment): {scores['C']} / {MAX_PER_AXIS}")
    y -= 6*mm
    c.drawString(20*mm, y, f"D (Cognition/Influence): {scores['D']} / {MAX_PER_AXIS}")

    # Comment
    y -= 12*mm
    c.setFont(PDF_FONT, 12)
    c.drawString(20*mm, y, "Comment")
    y -= 8*mm
    c.setFont(PDF_FONT, 11)
    # simple wrapping
    max_chars = 55
    for line in [comment[i:i+max_chars] for i in range(0, len(comment), max_chars)]:
        c.drawString(20*mm, y, line)
        y -= 6*mm
        if y < 25*mm:
            c.showPage()
            y = h - 20*mm
            c.setFont(PDF_FONT, 11)

    # Roadmap
    y -= 6*mm
    c.setFont(PDF_FONT, 12)
    c.drawString(20*mm, y, "Recommended Roadmap (summary)")
    y -= 8*mm
    c.setFont(PDF_FONT, 11)
    if roadmap:
        for week, title, actions in roadmap:
            c.setFont(PDF_FONT, 11)
            c.drawString(20*mm, y, f"{week} - {title}")
            y -= 6*mm
            c.setFont(PDF_FONT, 10)
            for a, t, p in actions:
                c.drawString(24*mm, y, f"• {a} ({t})")
                y -= 5*mm
                if y < 25*mm:
                    c.showPage()
                    y = h - 20*mm
                    c.setFont(PDF_FONT, 10)
            y -= 2*mm
    else:
        c.drawString(20*mm, y, "No roadmap defined for this type yet.")

    c.showPage()
    c.save()
    buf.seek(0)
    return buf

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", questions=QUESTIONS)

@app.route("/result", methods=["POST"])
def result():
    scores = compute_scores(request.form)
    ctype = pick_type(scores)
    radar = normalize(scores)

    comment = TYPE_COPY.get(ctype, TYPE_COPY["バランス型"])
    roadmap = ROADMAP.get(ctype, [])

    # store minimal result in hidden fields for PDF download (stateless prototype)
    return render_template(
        "result.html",
        ctype=ctype,
        scores=scores,
        radar=radar,
        comment=comment,
        roadmap=roadmap,
    )

@app.route("/pdf", methods=["POST"])
def pdf():
    # Receive posted hidden values from result page (prototype approach)
    ctype = request.form.get("ctype", "バランス型")
    comment = request.form.get("comment", "")
    scores = {
        "A": int(request.form.get("A", 0)),
        "B": int(request.form.get("B", 0)),
        "C": int(request.form.get("C", 0)),
        "D": int(request.form.get("D", 0)),
    }
    roadmap = ROADMAP.get(ctype, [])
    buf = build_pdf_bytes(ctype, scores, comment, roadmap)
    filename = "flamework_report.pdf"
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=filename)

# ローカル実行用（本番はgunicorn推奨）
if __name__ == "__main__":
    app.run(debug=True)
