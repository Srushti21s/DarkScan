
/* =====================================
   DARKSCAN - MULTI-PAGE FUNCTIONALITY
===================================== */

const $ = (id) => document.getElementById(id);

const STORAGE_KEY = "darkscan_latest_result";

let currentMode = "url";
let scanning = false;
let reportData = null;
let historyData = [];


/* =====================================
   GENERAL UTILITIES
===================================== */

function setText(id, value) {

    const element = $(id);

    if (element) {
        element.textContent = value ?? "Not available";
    }

}


function setStatus(message, type = "") {

    const status = $("status");

    if (status) {

        status.textContent = message;

        status.className = type
            ? `status-${type}`
            : "";

    }

}


function riskClass(level) {

    const value = String(level || "").toLowerCase();

    if (value === "high") return "risk-high";

    if (value === "medium") return "risk-medium";

    if (value === "low") return "risk-low";

    return "risk-neutral";

}


function formatDate(value) {

    if (!value) return "Not available";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return date.toLocaleString();

}


async function fetchJSON(url, options = {}) {

    const response = await fetch(url, options);

    let data;

    try {

        data = await response.json();

    } catch {

        throw new Error(
            "The server returned an invalid response."
        );

    }

    if (!response.ok) {

        throw new Error(
            data.error || "Request failed."
        );

    }

    return data;

}


/* =====================================
   ANALYZER PAGE
===================================== */

function initializeAnalyzer() {

    const form = $("analysis-form");

    if (!form) return;

    const tabs = document.querySelectorAll(".tab");

    const modes = [
        "url",
        "app",
        "screenshot",
        "html"
    ];


    function selectMode(mode) {

        if (!modes.includes(mode)) {
            mode = "url";
        }

        currentMode = mode;

        tabs.forEach(tab => {

            const active = tab.dataset.mode === mode;

            tab.classList.toggle("active", active);

            tab.setAttribute(
                "aria-pressed",
                String(active)
            );

        });

        modes.forEach(item => {

            const section = $(`${item}-input`);

            if (section) {
                section.hidden = item !== mode;
            }

        });

        setStatus("");

    }


    tabs.forEach(tab => {

        tab.addEventListener("click", () => {

            if (!scanning) {
                selectMode(tab.dataset.mode);
            }

        });

    });


    // Open the mode selected from the homepage.

    const parameters = new URLSearchParams(
        window.location.search
    );

    selectMode(parameters.get("mode") || "url");


    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (scanning) return;

        setStatus("");

        const formData = new FormData();

        formData.append("mode", currentMode);

        formData.append(
            "use_ai",
            String($("use-ai").checked)
        );

        formData.append(
            "save_history",
            String($("save-history").checked)
        );


        // Website and application URL validation.

        if (
            currentMode === "url" ||
            currentMode === "app"
        ) {

            const inputId = currentMode === "url"
                ? "website-url"
                : "app-url";

            const url = $(inputId).value.trim();

            if (!url) {

                setStatus(
                    "Please enter a valid URL.",
                    "error"
                );

                return;

            }

            formData.append("url", url);

        }


        // Screenshot and HTML file validation.

        if (
            currentMode === "screenshot" ||
            currentMode === "html"
        ) {

            const inputId = currentMode === "screenshot"
                ? "screenshot-file"
                : "html-file";

            const file = $(inputId).files[0];

            if (!file) {

                setStatus(
                    "Please select a file.",
                    "error"
                );

                return;

            }

            if (file.size > 10 * 1024 * 1024) {

                setStatus(
                    "Maximum upload size is 10 MB.",
                    "error"
                );

                return;

            }

            formData.append("file", file);

        }


        // Start loading animation.

        scanning = true;

        const button = form.querySelector(
            ".analyze-btn"
        );

        const loadingPanel = $("loading-panel");

        const steps = document.querySelectorAll(
            ".analysis-step"
        );

        button.disabled = true;

        button.textContent = "Analyzing Content...";

        tabs.forEach(tab => {
            tab.disabled = true;
        });

        loadingPanel.hidden = false;

        if (steps.length >= 2) {

            steps[0].classList.remove("active");

            steps[0].classList.add("completed");

            steps[1].classList.add("active");

        }


        const startTime = Date.now();

        setText(
            "elapsed-time",
            "0 seconds elapsed"
        );

        const timer = setInterval(() => {

            const seconds = Math.floor(
                (Date.now() - startTime) / 1000
            );

            setText(
                "elapsed-time",
                `${seconds} seconds elapsed`
            );

        }, 1000);


        try {

            // Submit actual content to Flask.

            const data = await fetchJSON("/analyze", {

                method: "POST",

                body: formData

            });


            // Temporarily store the latest result
            // in the current browser tab.

            try {

                sessionStorage.setItem(
                    STORAGE_KEY,
                    JSON.stringify(data)
                );

            } catch {

                if (data.scan_id) {

                    window.location.href =
                        `/results?id=${data.scan_id}`;

                    return;

                }

                throw new Error(
                    "Analysis completed, but browser " +
                    "storage is unavailable. Enable " +
                    "browser storage or save the next " +
                    "analysis to history."
                );

            }


            // Open the separate Results page.

            window.location.href = "/results";


        } catch (error) {

            setStatus(error.message, "error");


        } finally {

            clearInterval(timer);

            scanning = false;

            button.disabled = false;

            button.textContent = "Analyze Content →";

            loadingPanel.hidden = true;

            tabs.forEach(tab => {
                tab.disabled = false;
            });

            if (steps.length >= 2) {

                steps[0].classList.remove("completed");

                steps[0].classList.add("active");

                steps[1].classList.remove("active");

            }

        }

    });

}


/* =====================================
   RESULTS PAGE
===================================== */

async function initializeResults() {

    if (!$("results")) return;

    const parameters = new URLSearchParams(
        window.location.search
    );

    const scanId = parameters.get("id");

    try {

        let data;


        // Open a previously saved scan.

        if (scanId) {

            if (!/^\d+$/.test(scanId)) {
                throw new Error("Invalid scan ID.");
            }

            const saved = await fetchJSON(
                `/history/${scanId}`
            );

            data = {

                ...saved.results,

                history_status: "Previously saved scan"

            };

        }


        // Open the latest completed analysis.

        else {

            const stored = sessionStorage.getItem(
                STORAGE_KEY
            );

            if (!stored) {

                $("empty-results").hidden = false;

                return;

            }

            data = JSON.parse(stored);

        }


        displayResults(data);


    } catch (error) {

        $("empty-results").hidden = false;

        const message = document.createElement("p");

        message.className = "status-error";

        message.textContent = error.message;

        $("empty-results").appendChild(message);

    }


    $("download-report").addEventListener(
        "click",
        downloadReport
    );

}


/* =====================================
   DISPLAY ANALYSIS RESULTS
===================================== */

function displayResults(data) {

    reportData = data;

    $("empty-results").hidden = true;

    $("results").hidden = false;


    // Scan information.

    setText("scan-title", data.title);

    setText("scan-source", data.source);

    setText(
        "extraction-method",
        data.extraction_method
    );

    setText("scan-coverage", data.coverage);

    setText(
        "characters-scanned",
        data.characters_scanned ?? 0
    );

    setText(
        "elements-scanned",
        data.elements_scanned ?? 0
    );

    setText(
        "scan-time",
        formatDate(data.scan_time)
    );


    // Summary metrics.

    setText("total-patterns", data.total ?? 0);

    setText("high-risk", data.high ?? 0);

    setText("medium-risk", data.medium ?? 0);

    setText("low-risk", data.low ?? 0);


    // Overall risk assessment.

    const score = Math.max(

        0,

        Math.min(
            100,
            Number(data.overall_score) || 0
        )

    );

    setText("risk-score", `${score} / 100`);

    setText("overall-risk", data.overall_risk);

    $("risk-progress").value = score;

    $("overall-risk").className =
        riskClass(data.overall_risk);

    $("risk-score").className =
        `risk-score ${riskClass(data.overall_risk)}`;


    // Detection engine information.

    setText(

        "ml-prediction",

        data.ai_status ||
        data.ml_prediction ||
        "AI status unavailable"

    );

    setText(
        "rule-findings",
        data.rule_findings ?? 0
    );

    setText(
        "ai-findings",
        data.ai_findings ?? 0
    );

    setText(

        "ml-confidence",

        "Model scores are not validated accuracy " +
        "or calibrated probabilities."

    );


    // Extracted content and limitations.

    setText(
        "text-preview",
        data.text_preview || "No preview available."
    );

    setText(
        "scan-limitations",
        data.limitations
    );

    setText(

        "history-status",

        `History status: ${
            data.history_status || "Not saved"
        }`

    );


    displayEvidence(data.results || []);

    displayRiskChart(data.category_scores || {});

}


/* =====================================
   EVIDENCE TABLE
===================================== */

function displayEvidence(findings) {

    const table = $("results-table");

    table.replaceChildren();


    if (!findings.length) {

        const row = document.createElement("tr");

        const cell = document.createElement("td");

        cell.colSpan = 6;

        cell.textContent =
            "No supported dark pattern indicators " +
            "were detected in the scanned content. " +
            "This does not guarantee that the " +
            "interface is free of dark patterns.";

        row.appendChild(cell);

        table.appendChild(row);

        return;

    }


    findings.forEach(item => {

        const row = document.createElement("tr");

        let method = item.source || "Unknown";

        if (item.model_score != null) {

            method +=
                ` | Model score: ${item.model_score}%`;

        }

        const values = [

            item.pattern,

            item.evidence,

            method,

            item.explanation,

            `${item.score ?? 0}/100`,

            item.level

        ];


        values.forEach((value, index) => {

            const cell = document.createElement("td");

            cell.textContent = value ?? "Not available";

            if (index === 5) {

                cell.className = riskClass(item.level);

            }

            row.appendChild(cell);

        });

        table.appendChild(row);

    });

}


/* =====================================
   CATEGORY RISK GRAPH
===================================== */

function displayRiskChart(categoryScores) {

    const chart = $("risk-chart");

    chart.replaceChildren();

    const categories = [

        "Nagging",

        "Obstruction",

        "Sneaking",

        "Interface Interference",

        "Forced Action"

    ];


    categories.forEach(category => {

        const item = categoryScores[category] || {};

        const score = Math.max(

            0,

            Math.min(
                100,
                Number(item.score) || 0
            )

        );

        const row = document.createElement("div");

        row.className = "chart-row";


        const label = document.createElement("div");

        label.className = "chart-label";

        label.textContent = category;


        const track = document.createElement("div");

        track.className = "chart-track";


        const bar = document.createElement("div");

        const level = String(
            item.level || ""
        ).toLowerCase();

        bar.className = "chart-bar";

        if (["high", "medium", "low"].includes(level)) {

            bar.classList.add(level);

        }

        bar.style.width = `${score}%`;

        track.appendChild(bar);


        const value = document.createElement("div");

        value.className = "chart-value";

        value.textContent = `${score}/100`;


        row.append(label, track, value);

        chart.appendChild(row);

    });

}


/* =====================================
   DOWNLOAD CSV REPORT
===================================== */

function csvCell(value) {

    let text = String(value ?? "");


    // Prevent spreadsheet formula execution.

    if (/^[\s]*[=+\-@]/.test(text)) {

        text = "'" + text;

    }

    return `"${text.replace(/"/g, '""')}"`;

}


function downloadReport() {

    if (!reportData) return;

    const data = reportData;

    const rows = [

        ["DarkScan Analysis Report"],

        ["Title", data.title],

        ["Source", data.source],

        ["Scan Date", data.scan_time],

        ["Extraction Method", data.extraction_method],

        ["Coverage", data.coverage],

        ["Characters Scanned", data.characters_scanned],

        ["Interface Elements", data.elements_scanned],

        ["Total Findings", data.total],

        ["Overall Risk Score", data.overall_score],

        ["Overall Risk Level", data.overall_risk],

        ["Rule-Based Findings", data.rule_findings],

        ["AI Findings", data.ai_findings],

        ["AI Status", data.ai_status],

        ["Limitations", data.limitations],

        [],

        [

            "Pattern",

            "Evidence",

            "Detection Method",

            "Explanation",

            "Risk Score",

            "Severity",

            "AI Model Score"

        ]

    ];


    (data.results || []).forEach(item => {

        rows.push([

            item.pattern,

            item.evidence,

            item.source,

            item.explanation,

            item.score,

            item.level,

            item.model_score ?? ""

        ]);

    });


    const csv = rows.map(row =>

        row.map(csvCell).join(",")

    ).join("\r\n");


    const blob = new Blob(

        ["\uFEFF", csv],

        { type: "text/csv;charset=utf-8;" }

    );


    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download =
        `DarkScan_Report_${Date.now()}.csv`;

    document.body.appendChild(link);

    link.click();

    link.remove();

    setTimeout(() => {

        URL.revokeObjectURL(url);

    }, 1000);

}


/* =====================================
   SCAN HISTORY PAGE
===================================== */

function initializeHistory() {

    if (!$("history-table")) return;


    $("refresh-history").addEventListener(
        "click",
        loadHistory
    );

    $("history-search").addEventListener(
        "input",
        displayHistory
    );

    $("history-filter").addEventListener(
        "change",
        displayHistory
    );

    loadHistory();

}


async function loadHistory() {

    const message = $("history-message");

    const button = $("refresh-history");

    button.disabled = true;

    message.textContent = "Loading saved analyses...";

    message.className = "";


    try {

        historyData = await fetchJSON("/history");

        if (!Array.isArray(historyData)) {

            throw new Error(
                "Invalid history response."
            );

        }

        updateHistoryMetrics();

        displayHistory();

        message.textContent = "";


    } catch (error) {

        message.textContent = error.message;

        message.className = "status-error";


    } finally {

        button.disabled = false;

    }

}


/* =====================================
   HISTORY SUMMARY METRICS
===================================== */

function updateHistoryMetrics() {

    setText("history-total", historyData.length);

    const count = level => historyData.filter(item =>

        String(item.risk_level || "").toLowerCase()
            === level

    ).length;

    setText("history-high", count("high"));

    setText("history-medium", count("medium"));

    setText("history-low", count("low"));

}


/* =====================================
   HISTORY SEARCH AND FILTER
===================================== */

function displayHistory() {

    const table = $("history-table");

    const query = $("history-search")
        .value.trim().toLowerCase();

    const filter = $("history-filter").value;

    table.replaceChildren();

    $("empty-history").hidden =
        historyData.length !== 0;


    const filtered = historyData.filter(item => {

        const text = [

            item.source,

            item.title,

            item.scan_type

        ].join(" ").toLowerCase();

        const level = String(
            item.risk_level || ""
        ).toLowerCase();

        const matchesSearch = text.includes(query);

        let matchesFilter = filter === "all";

        if (filter === "none") {

            matchesFilter =
                level === "no indicators detected";

        } else if (filter !== "all") {

            matchesFilter = level === filter;

        }

        return matchesSearch && matchesFilter;

    });


    if (!filtered.length) {

        const row = document.createElement("tr");

        const cell = document.createElement("td");

        cell.colSpan = 7;

        cell.textContent = historyData.length

            ? "No scans match your search or filter."

            : "No saved analyses available.";

        row.appendChild(cell);

        table.appendChild(row);

        return;

    }


    filtered.forEach(item => {

        const row = document.createElement("tr");

        const values = [

            item.source,

            String(item.scan_type || "").toUpperCase(),

            formatDate(item.scan_date),

            item.total_patterns ?? 0,

            `${item.risk_score ?? 0}/100`,

            item.risk_level

        ];


        values.forEach((value, index) => {

            const cell = document.createElement("td");

            cell.textContent = value ?? "Not available";

            if (index === 5) {

                cell.className =
                    riskClass(item.risk_level);

            }

            row.appendChild(cell);

        });


        // View button.

        const actions = document.createElement("td");

        const viewButton = document.createElement("button");

        viewButton.type = "button";

        viewButton.className = "history-btn";

        viewButton.textContent = "View";

        viewButton.addEventListener("click", () => {

            window.location.href =
                `/results?id=${encodeURIComponent(item.id)}`;

        });


        // Delete button.

        const deleteButton = document.createElement("button");

        deleteButton.type = "button";

        deleteButton.className = "delete-btn";

        deleteButton.textContent = "Delete";

        deleteButton.addEventListener("click", () => {

            deleteScan(item.id);

        });


        actions.append(viewButton, deleteButton);

        row.appendChild(actions);

        table.appendChild(row);

    });

}


/* =====================================
   DELETE SAVED ANALYSIS
===================================== */

async function deleteScan(scanId) {

    const confirmed = window.confirm(

        "Delete this saved analysis? " +
        "This cannot be undone."

    );

    if (!confirmed) return;

    try {

        await fetchJSON(

            `/history/${encodeURIComponent(scanId)}`,

            { method: "DELETE" }

        );

        // Remove the temporary copy if it matches.

        try {

            const stored = sessionStorage.getItem(
                STORAGE_KEY
            );

            if (stored) {

                const latest = JSON.parse(stored);

                if (
                    String(latest.scan_id) ===
                    String(scanId)
                ) {

                    sessionStorage.removeItem(
                        STORAGE_KEY
                    );

                }

            }

        } catch {

            // Browser storage may be unavailable.

        }

        await loadHistory();

        $("history-message").textContent =
            "Saved analysis deleted.";

        $("history-message").className =
            "status-success";


    } catch (error) {

        $("history-message").textContent =
            error.message;

        $("history-message").className =
            "status-error";

    }

}


/* =====================================
   INITIALIZE CURRENT PAGE
===================================== */

document.addEventListener("DOMContentLoaded", () => {

    initializeAnalyzer();

    initializeResults();

    initializeHistory();

});
