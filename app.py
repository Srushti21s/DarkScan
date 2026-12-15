from flask import Flask, render_template, request, jsonify
from bs4 import BeautifulSoup
from datetime import datetime
from pattern_detector import detect_patterns
from risk_analyzer import analyze_risk

app = Flask(
    __name__,
    template_folder=".",
    static_folder=".",
    static_url_path="/static"
)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analyzer")
def analyzer_page():
    return render_template("analyzer.html")


@app.route("/results")
def results_page():
    return render_template("results.html")


@app.route("/scan-history")
def history_page():
    return render_template("history.html")


@app.route("/learn")
def learn_page():
    return render_template("learn.html")


@app.route("/about")
def about_page():
    return render_template("about.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        mode = request.form.get("mode", "")
        elements = []

        if mode == "html":
            file = request.files.get("file")

            if not file or not file.filename:
                return jsonify({"error": "Upload an HTML file."}), 400

            if not file.filename.lower().endswith((".html", ".htm")):
                return jsonify({"error": "Only HTML files are supported."}), 400

            soup = BeautifulSoup(file.read(), "html.parser")

            title = soup.title.get_text(strip=True) if soup.title else "HTML Analysis"

            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()

            text = soup.get_text(separator="\n", strip=True)
            source = "Uploaded HTML"

            for el in soup.select("button, a, input, select")[:1500]:
                elements.append({
                    "tag": el.name,
                    "text": el.get_text(strip=True) or el.get("aria-label") or el.get("value") or "",
                    "type": el.get("type"),
                    "checked": el.has_attr("checked"),
                    "disabled": el.has_attr("disabled")
                })

        elif mode == "text":
            text = request.form.get("text", "").strip()
            title = "Text Analysis"
            source = "Manual Text"

        else:
            return jsonify({
                "error": "This lightweight online version supports HTML uploads. Website URL, app URL and screenshot analysis are available in the original local version."
            }), 400

        if not text.strip():
            return jsonify({"error": "No readable content found."}), 400

        findings = detect_patterns(text, elements)
        results = analyze_risk(findings)

        results.update({
            "source": source,
            "title": title,
            "scan_type": mode,
            "scan_time": datetime.now().isoformat(),
            "scan_status": "Content analyzed",
            "extraction_method": "BeautifulSoup" if mode == "html" else "Text Input",
            "coverage": "Submitted content only",
            "characters_scanned": len(text),
            "elements_scanned": len(elements),
            "rule_findings": len(findings),
            "ai_findings": 0,
            "ai_status": "AI disabled in online version",
            "ml_prediction": "Rule-based analysis",
            "ml_confidence": None,
            "analysis_method": "Rule-based detection",
            "text_preview": text[:3000],
            "limitations": "Lightweight online demo. Risk scores are heuristic estimates, not confirmed violations.",
            "scan_id": None,
            "history_status": "Not saved"
        })

        return jsonify(results)

    except Exception:
        return jsonify({"error": "Unable to analyze the submitted content."}), 422


@app.route("/history", methods=["GET"])
def history():
    return jsonify([])


@app.route("/history/<int:scan_id>", methods=["GET", "DELETE"])
def manage_history(scan_id):
    return jsonify({"error": "Persistent history is disabled in the online version."}), 404


if __name__ == "__main__":
    app.run(debug=False)
