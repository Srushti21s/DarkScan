
from flask import Flask, render_template, request, jsonify
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path

from website_collector import collect_website
from screenshot_analyzer import analyze_screenshot
from pattern_detector import detect_patterns
from risk_analyzer import analyze_risk

from database import (
    initialize_database,
    save_scan,
    get_scan_history,
    get_scan,
    delete_scan
)


# =====================================
# APPLICATION CONFIGURATION
# =====================================

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

initialize_database()


# =====================================
# WEBSITE PAGE ROUTES
# =====================================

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


# =====================================
# HTML FILE ANALYSIS
# =====================================

def analyze_html(file):

    content = file.read().decode(
        "utf-8",
        errors="replace"
    )

    soup = BeautifulSoup(
        content,
        "html.parser"
    )

    title = (
        soup.title.get_text(strip=True)
        if soup.title
        else "HTML Analysis"
    )

    for tag in soup([
        "script",
        "style",
        "noscript"
    ]):
        tag.decompose()

    text = soup.get_text(
        separator="\n",
        strip=True
    )

    elements = []

    for element in soup.select(
        "button, a, input, select, "
        "[role='dialog'], [role='checkbox']"
    )[:1500]:

        elements.append({

            "tag": element.name,

            "text": (
                element.get_text(strip=True)
                or element.get("aria-label")
                or element.get("value")
                or ""
            ),

            "type": element.get("type"),

            "checked": (
                element.has_attr("checked")
                or element.get("aria-checked") == "true"
            ),

            "disabled": (
                element.has_attr("disabled")
                or element.get("aria-disabled") == "true"
            )

        })

    return {

        "title": title,

        "text": text,

        "elements": elements,

        "method": "BeautifulSoup HTML Parser",

        "coverage": "Static uploaded HTML"

    }


# =====================================
# COMBINE RULE AND AI FINDINGS
# =====================================

def combine_results(rule_results, ai_results):

    combined = []

    seen = set()

    for item in rule_results + ai_results:

        key = (

            item["pattern"],

            " ".join(
                item["evidence"].lower().split()
            )

        )

        if key not in seen:

            seen.add(key)

            combined.append(item)

    return combined


# =====================================
# MAIN ANALYSIS API
# =====================================

@app.route("/analyze", methods=["POST"])
def analyze():

    try:

        mode = request.form.get("mode", "")

        source = ""

        use_ai = request.form.get(
            "use_ai",
            "true"
        ).lower() == "true"

        save_history = request.form.get(
            "save_history",
            "false"
        ).lower() == "true"


        # -----------------------------
        # WEBSITE AND APP URL ANALYSIS
        # -----------------------------

        if mode in ["url", "app"]:

            url = request.form.get(
                "url",
                ""
            ).strip()

            if not url:

                return jsonify({

                    "error": "Please enter a valid URL."

                }), 400

            extracted = collect_website(url)

            source = extracted["url"]


        # -----------------------------
        # SCREENSHOT ANALYSIS
        # -----------------------------

        elif mode == "screenshot":

            file = request.files.get("file")

            if not file or not file.filename:

                return jsonify({

                    "error": "Please upload a screenshot."

                }), 400

            extension = Path(
                file.filename
            ).suffix.lower()

            allowed_extensions = [

                ".png",

                ".jpg",

                ".jpeg",

                ".webp",

                ".bmp"

            ]

            if extension not in allowed_extensions:

                return jsonify({

                    "error": "Unsupported image format."

                }), 400

            extracted = analyze_screenshot(file)

            source = "Uploaded screenshot"


        # -----------------------------
        # HTML ANALYSIS
        # -----------------------------

        elif mode == "html":

            file = request.files.get("file")

            if not file or not file.filename:

                return jsonify({

                    "error": "Please upload an HTML file."

                }), 400

            if not file.filename.lower().endswith(
                (".html", ".htm")
            ):

                return jsonify({

                    "error": "Only HTML files are supported."

                }), 400

            extracted = analyze_html(file)

            source = "Uploaded HTML"


        # -----------------------------
        # MANUAL TEXT API SUPPORT
        # -----------------------------

        elif mode == "text":

            extracted = {

                "title": "Text Analysis",

                "text": request.form.get(
                    "text",
                    ""
                ).strip(),

                "elements": [],

                "method": "Manual Text Input",

                "coverage": "Submitted text only"

            }

            source = "Manual text input"


        else:

            return jsonify({

                "error": "Invalid analysis mode."

            }), 400


        # -----------------------------
        # EXTRACTED CONTENT VALIDATION
        # -----------------------------

        text = extracted.get("text", "")

        elements = extracted.get("elements", [])

        if not text.strip():

            return jsonify({

                "error": "No readable content was extracted."

            }), 422


        # -----------------------------
        # RULE-BASED DETECTION
        # -----------------------------

        print("Running rule-based detection...")

        rule_results = detect_patterns(
            text,
            elements
        )


        # -----------------------------
        # CONTEXTUAL AI DETECTION
        # -----------------------------

        ai_results = []

        ai_status = "AI analysis disabled"

        if use_ai:

            try:

                print("Running contextual AI analysis...")

                from ai_detector import detect_ai_patterns

                ai_results = detect_ai_patterns(text)

                ai_status = (
                    "AI analysis completed "
                    "on selected text segments"
                )

            except Exception:

                app.logger.exception(
                    "AI analysis failed"
                )

                ai_status = (
                    "AI unavailable. "
                    "Rule-based analysis only."
                )


        # -----------------------------
        # COMBINE DETECTION RESULTS
        # -----------------------------

        detected_patterns = combine_results(

            rule_results,

            ai_results

        )


        # -----------------------------
        # RISK ASSESSMENT
        # -----------------------------

        print("Calculating risk scores...")

        results = analyze_risk(
            detected_patterns
        )


        # -----------------------------
        # BUILD COMPLETE REPORT
        # -----------------------------

        results.update({

            "source": source,

            "title": extracted.get(
                "title",
                "Analysis"
            ),

            "scan_type": mode,

            "scan_time": datetime.now()
                .astimezone()
                .isoformat(timespec="seconds"),

            "scan_status": "Content analyzed",

            "extraction_method": extracted.get(
                "method",
                "Unknown"
            ),

            "coverage": extracted.get(
                "coverage",
                "Unknown"
            ),

            "duration": extracted.get("duration"),

            "characters_scanned": len(text),

            "elements_scanned": len(elements),

            "rule_findings": len(rule_results),

            "ai_findings": len(ai_results),

            "ai_status": ai_status,

            "ml_prediction": ai_status,

            "ml_confidence": None,

            "analysis_method": (

                "Rule-based and contextual AI analysis"

                if ai_status.startswith(
                    "AI analysis completed"
                )

                else "Rule-based analysis"

            ),

            "text_preview": text[:3000],

            "limitations": (

                "Findings are potential dark pattern "
                "indicators and require contextual "
                "verification. Risk scores are "
                "heuristic estimates. Zero findings "
                "do not prove that a website is safe."

            )

        })


        # -----------------------------
        # OPTIONAL DATABASE STORAGE
        # -----------------------------

        results["scan_id"] = None

        results["history_status"] = "Not saved"

        if save_history:

            try:

                results["history_status"] = "Saved"

                results["scan_id"] = save_scan(

                    source,

                    results["title"],

                    mode,

                    results

                )

            except Exception:

                app.logger.exception(
                    "History save failed"
                )

                results["history_status"] = (

                    "Analysis completed but "
                    "history was not saved"

                )


        print("Analysis completed successfully.")

        return jsonify(results)


    except Exception as error:

        from werkzeug.exceptions import RequestEntityTooLarge

        if isinstance(error, RequestEntityTooLarge):

            return jsonify({

                "error": "Maximum request size is 10 MB."

            }), 413

        app.logger.exception(
            "Analysis failed"
        )

        return jsonify({

            "error": str(error),

            "scan_status": "Failed"

        }), 422


# =====================================
# HISTORY API
# =====================================

@app.route("/history", methods=["GET"])
def history():

    return jsonify(
        get_scan_history()
    )


# =====================================
# VIEW SAVED ANALYSIS
# =====================================

@app.route("/history/<int:scan_id>", methods=["GET"])
def view_scan(scan_id):

    result = get_scan(scan_id)

    if result is None:

        return jsonify({

            "error": "Scan not found."

        }), 404

    return jsonify(result)


# =====================================
# DELETE SAVED ANALYSIS
# =====================================

@app.route("/history/<int:scan_id>", methods=["DELETE"])
def remove_scan(scan_id):

    if delete_scan(scan_id):

        return jsonify({

            "message": "Scan deleted."

        })

    return jsonify({

        "error": "Scan not found."

    }), 404


# =====================================
# ERROR HANDLING
# =====================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({

        "error": "Maximum request size is 10 MB."

    }), 413


# =====================================
# START APPLICATION
# =====================================

if __name__ == "__main__":

    print("\n===================================")

    print("DarkScan - Dark Pattern Recognition")

    print("Multi-Page Web Application")

    print("Server: http://127.0.0.1:5000")

    print("===================================\n")

    app.run(

        host="127.0.0.1",

        port=5000,

        debug=False

    )
