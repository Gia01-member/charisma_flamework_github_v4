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
MAX_PER_AXIS = 16

# Japanese Mincho style for PDF
pdfmetrics.registerFont(UnicodeCIDFont("HeiseiMin-W3"))
PDF_FONT = "HeiseiMin-W3"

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

def build_pdf_bytes(ctype, scores, comment):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFont(PDF_FONT, 14)
    c.drawString(20*mm, h - 20*mm, "Charisma FlameWork Report")
    c.setFont(PDF_FONT, 11)
    c.drawString(20*mm, h - 30*mm, f"Type: {ctype}")
    c.drawString(20*mm, h - 40*mm, f"A: {scores['A']}  B: {scores['B']}  C: {scores['C']}  D: {scores['D']}")
    c.drawString(20*mm, h - 55*mm, comment[:60])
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
    return render_template("result.html", ctype=ctype, scores=scores, radar=radar, comment=comment)

@app.route("/pdf", methods=["POST"])
def pdf():
    ctype = request.form.get("ctype")
    comment = request.form.get("comment")
    scores = {
        "A": int(request.form.get("A")),
        "B": int(request.form.get("B")),
        "C": int(request.form.get("C")),
        "D": int(request.form.get("D")),
    }
    buf = build_pdf_bytes(ctype, scores, comment)
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name="flamework_report.pdf")

if __name__ == "__main__":
    app.run(debug=True)
