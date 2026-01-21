//const baseURL = "http://localhost:5000";
const baseURL = "http://127.0.0.1:5000";

// TOKEN HELPERS (Unified)
function getToken() {
    return localStorage.getItem("jwt_token");
}

function setToken(token) {
    localStorage.setItem("jwt_token", token);
}

function logout() {
    localStorage.removeItem("jwt_token");
    localStorage.removeItem("user_role");
    localStorage.removeItem("user_id");
    window.location.href = "../login/login.html";
}

// GLOBAL FORM HANDLER (Login + Register)
document.addEventListener("submit", async function (e) {
    e.preventDefault();

    const form = e.target;
    const data = Object.fromEntries(new FormData(form).entries());

    // LOGIN 
    if (form.id === "loginForm") {
        const res = await fetch(`${baseURL}/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });

        const result = await res.json();

        if (!res.ok) return alert(result.error);

        setToken(result.token);
        localStorage.setItem("user_id", result.id);
        localStorage.setItem("user_role", data.role);

        // redirect based on role
        if (data.role === "startup") {
            window.location.href = "../startup/dashboard.html";
        } else {
            window.location.href = "../investor/dashboard.html";
        }
        return;
    }

    // REGISTRATION 
    let url = "";
    if (form.id === "startupForm") {
        url = `${baseURL}/startup/register`;
    } else if (form.id === "investorForm") {
        url = `${baseURL}/investor/register`;
    } else {
        return; // Ignore other forms
    }

    const res = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });

    const result = await res.json();
    if (!res.ok) return alert(result.error || "Registration failed.");

    // save token and redirect
    setToken(result.token);
    localStorage.setItem("user_id", result.id);
    localStorage.setItem("user_role", form.id === "startupForm" ? "startup" : "investor");

    if (form.id === "startupForm") {
        window.location.href = "dashboard.html";
    } else {
        window.location.href = "dashboard.html";
    }
});


// AUTH FETCH WRAPPER
async function authFetch(url, options = {}) {
    options.headers = options.headers || {};
    const token = getToken();
    if (token) {
        options.headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(url, options);

    if (res.status === 401) {
        logout();
        alert("Session expired. Please log in again.");
        throw new Error("Unauthorized");
    }

    return res;
}

// STARTUP RECOMMENDATIONS
async function getStartupRecommendations() {
    try {
        const res = await authFetch(`${baseURL}/recommend/startup`);
        const list = await res.json();
        displayRecommendations(list);
    } catch (e) {
        console.error(e);
    }
}

//INVESTOR RECOMMENDATIONS
async function getInvestorRecommendations() {
    try {
        const res = await authFetch(`${baseURL}/recommend/investor`);
        const list = await res.json();
        displayInvestorRecommendations(list);
    } catch (e) {
        console.error(e);
    }
}
// DISPLAY CARDS

// Pretty displayRecommendations
function escapeHtml(str) {
    if (!str) return "";
    return str
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
}

function formatExplanation(raw) {
    // If empty, return a small message
    if (!raw) return "<div class='rec-note'>No explanation provided.</div>";

    // Normalize line endings
    const txt = raw.replace(/\r\n/g, "\n");

    // Break into lines and find major sections by the separators used in your output
    const parts = txt.split(/-{3,}|={3,}/g).map(p => p.trim()).filter(Boolean);

    // parts often include:
    // 1) header block (MATCH ANALYSIS REPORT)
    // 2) key match reasons (contains "KEY MATCH REASONS")
    // 3) detailed analysis (contains "DETAILED ANALYSIS")
    // 4) summary (contains "Summary")
    // Heuristically parse these.
    let html = "";

    parts.forEach(block => {
        if (/KEY MATCH REASONS/i.test(block)) {
            // Extract the lines after this heading as bullet points
            const lines = block.split(/\n/).map(s => s.trim()).filter(Boolean);
            // remove the heading text itself
            const items = lines.filter(l => !/KEY MATCH REASONS/i.test(l));
            // items may be like "**Sector Match**" or plain text
            html += `<div class="rec-section"><h4>Key Match Reasons</h4><ul class="rec-list">`;
            
            items.forEach(it => {
                const cleaned = (it || "").trim();
                // lines with a check mark: show as badges
                if (/✔/.test(cleaned) || /check/i.test(cleaned)) {
                    const badgeText = escapeHtml(cleaned.replace(/✔\s*/g, ""));
                    html += `<div class="key-reasons"><span class="reason-badge"><span class="check">✔</span>${badgeText}</span></div>`;
                } else {
                    html += `<li>${escapeHtml(cleaned)}</li>`;
                }
            });

            html += `</ul></div>`;
        } else if (/DETAILED ANALYSIS/i.test(block)) {
            // Capture the following lines as bullet details
            const lines = block.split(/\n/).map(s => s.trim()).filter(Boolean);
            const items = lines.filter(l => !/DETAILED ANALYSIS/i.test(l));
            html += `<div class="rec-section"><h4>Detailed Analysis</h4><ul class="rec-list">`;
            items.forEach(it => {
                // if lines begin with "- " keep them neat
                let clean = escapeHtml(it.replace(/^-+\s*/, ""));
                // bold the first phrase before a colon or first ' - ' or sentence break
                clean = clean.replace(/^([^:.–——]+[:\s-])/, m => `<strong>${m.trim()}</strong> `);
                html += `<li>${clean}</li>`;

            });
            html += `</ul></div>`;
        } else if (/Summary/i.test(block)) {
            const idx = block.indexOf("Summary");
            let summaryText = block;
            if (idx >= 0) {
                summaryText = block.slice(idx + "Summary".length).trim();
            }
            html += `<div class="rec-section"><h4>Summary</h4><p>${escapeHtml(summaryText).replace(/\n+/g, "<br>")}</p></div>`;
        } else if (/MATCH ANALYSIS REPORT/i.test(block) || /Overall Compatibility Score/i.test(block)) {
            // Header chunk — extract startup/investor/score lines
            const lines = block.split(/\n/).map(s => s.trim()).filter(Boolean);
            // Find lines containing Startup, Investor, Score
            let startupLine = lines.find(l => /Startup:/i.test(l)) || "";
            let investorLine = lines.find(l => /Investor:/i.test(l)) || "";
            let scoreLine = lines.find(l => /Overall Compatibility Score/i.test(l)) || lines.find(l => /Score:/i.test(l)) || "";
            html += `<div class="rec-header-block">`;
            if (startupLine) html += `<div class="rec-meta"><strong>${escapeHtml(startupLine)}</strong></div>`;
            if (investorLine) html += `<div class="rec-meta">${escapeHtml(investorLine)}</div>`;
            if (scoreLine) html += `<div class="rec-score-block">${escapeHtml(scoreLine)}</div>`;
            html += `</div>`;
        } else {
            // fallback: show as paragraph
            html += `<div class="rec-section"><p>${escapeHtml(block).replace(/\n+/g, "<br>")}</p></div>`;
        }
    });

    return html;
}

function displayRecommendations(recommendations) {
    const container = document.getElementById("recommendationBox");
    if (!container) {
        console.error("No recommendationBox element in HTML");
        return;
    }
    container.innerHTML = ""; // Clear old

    recommendations.forEach((rec, idx) => {
        const canvasId = `radar_${idx}`;
        const barsId = `bars_${idx}`;
        const explHtml = formatExplanation(rec.explanation || "");

        const card = document.createElement("div");
        card.className = "recommend-card";

        card.innerHTML = `
            <div class="rec-header">
                <div style="display:flex;gap:12px;align-items:center">
                    <h3 class="rec-title">${escapeHtml(rec.name || "Unknown")}</h3>
                    <div class="rec-score">Score: <strong>${(rec.score ?? 0).toFixed(2)}</strong></div>
                </div>
                <div class="rec-actions">
                    <button class="small-btn copy-btn" data-idx="${idx}">Copy Report</button>
                    <button class="small-btn toggle-btn" data-idx="${idx}">Show more</button>
                </div>
            </div>

            <div class="rec-body">
                <div class="rec-expl" id="expl_${idx}">
                    ${explHtml}
                </div>

                <div class="rec-visuals">
                    <div class="radar-wrap" style="width:320px; height:260px;">
                        <canvas id="${canvasId}" width="300" height="260"></canvas>
                    </div>
                    <div id="${barsId}" class="bars-wrap"></div>
                </div>
            </div>
        `;

        container.appendChild(card);

        // render visuals
        const breakdown = rec.breakdown || {
            sector_fit: 0, funding_fit: 0, stage_fit: 0,
            business_model_fit: 0, thesis_alignment: 0,
            risk_alignment: 0, semantic_similarity: 0
        };

        setTimeout(() => {
            renderRadar(canvasId, breakdown);
            const barsContainer = document.getElementById(barsId);
            displayBars(barsContainer, breakdown);
        }, 50);

        // wire up toggle & copy
        const toggle = card.querySelector(".toggle-btn");
        const explDiv = document.getElementById(`expl_${idx}`);
        // start collapsed if long
        if (explDiv && explDiv.innerText.length > 400) {
            explDiv.classList.add("collapsed");
            toggle.textContent = "Show more";
        } else {
            toggle.style.display = "none";
        }
        toggle.addEventListener("click", function() {
            if (!explDiv) return;
            explDiv.classList.toggle("collapsed");
            this.textContent = explDiv.classList.contains("collapsed") ? "Show more" : "Show less";
        });

        const copyBtn = card.querySelector(".copy-btn");
        copyBtn.addEventListener("click", function() {
            const text = rec.explanation || "";
            navigator.clipboard.writeText(text).then(() => {
                alert("Report copied to clipboard");
            }).catch(() => alert("Copy failed"));
        });
    });
}



function displayInvestorRecommendations(recs) {
    const container = document.getElementById("investorRecommendationBox");
    if (!container) {
        console.error("No investorRecommendationBox element in HTML");
        return;
    }
    container.innerHTML = "";

    recs.forEach((rec, idx) => {
        const canvasId = `inv_radar_${idx}`;
        const barsId = `inv_bars_${idx}`;
        const explHtml = formatExplanation(rec.explanation || "");

        const card = document.createElement("div");
        card.className = "recommend-card";

        card.innerHTML = `
            <div class="rec-header">
                <div style="display:flex;gap:12px;align-items:center">
                    <h3 class="rec-title">${escapeHtml(rec.name || "Unknown")}</h3>
                    <div class="rec-score">Score: <strong>${(rec.score ?? 0).toFixed(2)}</strong></div>
                </div>
                <div class="rec-actions">
                    <button class="small-btn copy-btn" data-idx="${idx}">Copy Report</button>
                    <button class="small-btn toggle-btn" data-idx="${idx}">Show more</button>
                </div>
            </div>

            <div class="rec-body">
                <div class="rec-expl" id="inv_expl_${idx}">
                    ${explHtml}
                </div>

                <div class="rec-visuals">
                    <div class="radar-wrap" style="width:320px; height:260px;">
                        <canvas id="${canvasId}" width="300" height="260"></canvas>
                    </div>
                    <div id="${barsId}" class="bars-wrap"></div>
                </div>
            </div>
        `;
        container.appendChild(card);

        const breakdown = rec.breakdown || {
            sector_fit: 0, funding_fit: 0, stage_fit: 0,
            business_model_fit: 0, thesis_alignment: 0,
            risk_alignment: 0, semantic_similarity: 0
        };

        setTimeout(() => {
            renderRadar(canvasId, breakdown);
            const barsContainer = document.getElementById(barsId);
            displayBars(barsContainer, breakdown);
        }, 50);

        // toggle & copy wiring
        const toggle = card.querySelector(".toggle-btn");
        const explDiv = document.getElementById(`inv_expl_${idx}`);
        if (explDiv && explDiv.innerText.length > 400) {
            explDiv.classList.add("collapsed");
            toggle.textContent = "Show more";
        } else {
            toggle.style.display = "none";
        }
        toggle.addEventListener("click", function() {
            if (!explDiv) return;
            explDiv.classList.toggle("collapsed");
            this.textContent = explDiv.classList.contains("collapsed") ? "Show more" : "Show less";
        });

        const copyBtn = card.querySelector(".copy-btn");
        copyBtn.addEventListener("click", function() {
            const text = rec.explanation || "";
            navigator.clipboard.writeText(text).then(() => {
                alert("Report copied to clipboard");
            }).catch(() => alert("Copy failed"));
        });
    });
}


// AUTO LOAD DASHBOARD
document.addEventListener("DOMContentLoaded", function () {
    const p = window.location.pathname;
    if (p.includes("startup/dashboard.html")) {
        getStartupRecommendations();
    } else if (p.includes("investor/dashboard.html")) {
        getInvestorRecommendations();
    }
});


// Wrapper to allow inline calls like onclick="getRecommendations()" 
window.getRecommendations = function () {
    const role = localStorage.getItem("user_role");

    if (role === "startup" && typeof getStartupRecommendations === "function") {
        return getStartupRecommendations();
    } 
    else if (role === "investor" && typeof getInvestorRecommendations === "function") {
        return getInvestorRecommendations();
    }

    console.error("No appropriate recommendation function found.");
};



// Render a radar chart into a given canvas id 
function renderRadar(canvasId, breakdown) {
    if (!document.getElementById(canvasId)) return;

    // Chart.js expects labels & data in arrays
    const labels = [
        "Sector Fit", "Funding Fit", "Stage Fit",
        "Business Model", "Thesis Align", "Risk Align", "Semantic"
    ];

    // Ensure numeric 0..100 values exist for each key; fallback to 0
    const data = [
        breakdown.sector_fit ?? 0,
        breakdown.funding_fit ?? 0,
        breakdown.stage_fit ?? 0,
        breakdown.business_model_fit ?? 0,
        breakdown.thesis_alignment ?? 0,
        breakdown.risk_alignment ?? 0,
        breakdown.semantic_similarity ?? 0
    ];

    const ctx = document.getElementById(canvasId).getContext('2d');

    // destroy previous chart instance if exists to avoid duplicates
    if (ctx._chartInstance) {
        ctx._chartInstance.destroy();
    }

    ctx._chartInstance = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Compatibility Breakdown',
                data: data,
                fill: true,
                backgroundColor: 'rgba(59,130,246,0.15)', // semi-transparent
                borderColor: 'rgba(59,130,246,1)',
                pointBackgroundColor: 'rgba(59,130,246,1)'
            }]
        },
        options: {
            scales: {
                r: {
                    suggestedMin: 0,
                    suggestedMax: 100
                }
            },
            plugins: {
                legend: { display: false }
            },
            maintainAspectRatio: false
        }
    });
}

// Display factor bars into a container element
function displayBars(containerElement, breakdown) {
    if (!containerElement) return;
    containerElement.innerHTML = ""; // clear previous

    const order = [
        ["sector_fit", "Sector Fit"],
        ["funding_fit", "Funding Fit"],
        ["stage_fit", "Stage Fit"],
        ["business_model_fit", "Business Model"],
        ["thesis_alignment", "Thesis Alignment"],
        ["risk_alignment", "Risk Alignment"],
        ["semantic_similarity", "Semantic Similarity"]
    ];

    order.forEach(([key, label]) => {
        const val = Math.round((breakdown && breakdown[key]) ?? 0);

        const row = document.createElement("div");
        row.className = "factor-row";
        row.innerHTML = `
            <div class="factor-label">${label}</div>
            <div class="factor-bar">
                <div class="factor-fill" style="width:${val}%;"></div>
            </div>
            <div class="factor-value">${val}%</div>
        `;
        containerElement.appendChild(row);
    });
}
