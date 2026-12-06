
"use strict";

/* GuardianAI - Hybrid AI Frontend */

const API = {
    health: "/health",
    assets: "/api/assets/",
    register: "/api/assets/register",
    detect: "/api/detection/compare",
    aiHealth: "/api/ai/health",
    aiStatistics: "/api/ai/statistics",
    indexingStatus: "/api/assets/indexing-status",
    unindexed: "/api/ai/unindexed"
};

const MAX_FILE_SIZE = 15 * 1024 * 1024;

const ALLOWED_EXTENSIONS = [
    "jpg", "jpeg", "png", "webp", "bmp", "tiff", "tif"
];

const PAGE_TITLES = {
    overview: "Overview",
    register: "Register Asset",
    detect: "Detect Image",
    assets: "Asset Vault",
    reports: "Evidence & Reports"
};

const $ = id => document.getElementById(id);

let aiConfiguration = null;
let aiStatistics = null;
let aiRefreshSequence = 0;


/* =========================================
   SAFE DOM UTILITIES
   ========================================= */

function createElement(tag, text = "", className = "") {
    const element = document.createElement(tag);

    element.textContent = String(text);

    if (className) {
        element.className = className;
    }

    return element;
}

function formatValue(value) {
    if (value === null || value === undefined) {
        return "Not available";
    }

    if (typeof value === "boolean") {
        return value ? "Yes" : "No";
    }

    return String(value);
}

function formatPercentage(value) {
    return Number.isFinite(value)
        ? `${value.toFixed(2)}%`
        : "Not available";
}

function formatFileSize(bytes) {
    if (!Number.isFinite(bytes)) {
        return "Unknown";
    }

    if (bytes < 1024) {
        return `${bytes} B`;
    }

    if (bytes < 1024 * 1024) {
        return `${(bytes / 1024).toFixed(2)} KiB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

function createResultItem(label, value) {
    const item = createElement("div", "", "result-item");

    item.append(
        createElement("small", label),
        createElement("strong", formatValue(value))
    );

    return item;
}

function showResult(container, type, title, message) {
    container.replaceChildren();
    container.hidden = false;
    container.className = `result-panel ${type}`;

    container.appendChild(
        createElement("h3", title)
    );

    if (message) {
        container.appendChild(
            createElement("p", message)
        );
    }
}

function addResultGrid(container, fields) {
    const grid = createElement("div", "", "result-grid");

    for (const [label, value] of fields) {
        grid.appendChild(createResultItem(label, value));
    }

    container.appendChild(grid);
}

function addHeading(container, text) {
    const heading = createElement("h3", text);

    heading.style.marginTop = "22px";

    container.appendChild(heading);
}

function setButtonLoading(button, loading, label) {
    button.disabled = loading;
    button.textContent = label;
}


/* =========================================
   API COMMUNICATION
   ========================================= */

async function requestJSON(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        cache: "no-store"
    });

    let data;

    try {
        data = await response.json();
    } catch {
        throw new Error(
            `Invalid server response (${response.status})`
        );
    }

    if (!response.ok) {
        const message =
            data.detail ||
            data.message ||
            `Request failed (${response.status})`;

        throw new Error(
            typeof message === "string"
                ? message
                : JSON.stringify(message)
        );
    }

    return data;
}

function readAPI(url) {
    return requestJSON(url, {
        signal: AbortSignal.timeout(8000)
    });
}


/* =========================================
   PAGE NAVIGATION
   ========================================= */

function showPage(pageName) {
    if (!Object.hasOwn(PAGE_TITLES, pageName)) {
        return;
    }

    document.querySelectorAll(".page").forEach(page => {
        const active = page.id === pageName;

        page.classList.toggle("active", active);
        page.hidden = !active;
    });

    document.querySelectorAll(".nav-item").forEach(button => {
        const active = button.dataset.page === pageName;

        button.classList.toggle("active", active);

        if (active) {
            button.setAttribute("aria-current", "page");
        } else {
            button.removeAttribute("aria-current");
        }
    });

    $("page-title").textContent = PAGE_TITLES[pageName];

    if (pageName === "assets") {
        loadAssets();
    }

    if (
        pageName === "overview" ||
        pageName === "register" ||
        pageName === "detect"
    ) {
        refreshAIStatus();
    }

    window.scrollTo({ top: 0, behavior: "auto" });
}

function initializeNavigation() {
    document.querySelectorAll("[data-page]").forEach(button => {
        button.addEventListener("click", () => {
            showPage(button.dataset.page);
        });
    });
}


/* =========================================
   BACKEND HEALTH
   ========================================= */

async function checkBackendHealth() {
    const status = $("system-status");

    try {
        const data = await readAPI(API.health);

        if (data.status !== "healthy") {
            throw new Error("Backend not healthy");
        }

        status.textContent = "Backend Online";
        status.className = "system-status online";

    } catch {
        status.textContent = "Backend Unavailable";
        status.className = "system-status offline";
    }
}


/* =========================================
   NEURAL DASHBOARD
   ========================================= */

async function refreshAIStatus() {

    const sequence = ++aiRefreshSequence;

    const [configResult, statsResult] =
        await Promise.allSettled([
            readAPI(API.indexingStatus),
            readAPI(API.aiStatistics)
        ]);

    if (sequence !== aiRefreshSequence) {
        return;
    }

    aiConfiguration =
        configResult.status === "fulfilled"
            ? configResult.value
            : null;

    aiStatistics =
        statsResult.status === "fulfilled"
            ? statsResult.value
            : null;

    renderAIDashboard();
}

function renderAIDashboard() {

    const config = aiConfiguration;
    const stats = aiStatistics;

    const enabled =
        config?.neural_execution_enabled === true;

    const autoEnabled =
        config?.auto_indexing_enabled === true;

    const consentAvailable = enabled && autoEnabled;

    $("asset-count").textContent =
        stats?.total_registered_assets ?? "--";

    $("indexed-count").textContent =
        stats?.indexed_assets ?? "--";

    $("coverage-count").textContent =
        stats
            ? formatPercentage(stats.index_coverage_percent)
            : "--";

    $("neural-status").textContent =
        !config ? "Unavailable"
            : enabled ? "Enabled"
                : "Disabled";

    $("neural-status-detail").textContent =
        !config
            ? "Unable to retrieve AI configuration"
            : enabled
                ? "Execution permitted; inference not confirmed"
                : "Neural execution safety gate is off";

    $("neural-engine-label").textContent =
        !config
            ? "SSCD Neural Engine - Unavailable"
            : enabled
                ? "SSCD Neural Engine - Execution enabled"
                : "SSCD Neural Engine - Disabled";

    const coverage = Math.max(
        0,
        Math.min(100, Number(stats?.index_coverage_percent) || 0)
    );

    $("neural-progress").style.width = `${coverage}%`;

    $("coverage-description").textContent =
        stats
            ? `${stats.indexed_assets} of ${stats.total_registered_assets} assets indexed`
            : "Neural statistics unavailable";

    const details = $("ai-details");
    details.replaceChildren();

    const fields = [
        ["Model", config?.model_name || stats?.model_name],
        ["Neural Execution", config?.neural_execution_enabled],
        ["Automatic Indexing", config?.auto_indexing_enabled],
        ["User Consent Required", config?.consent_required],
        ["Embedding Dimensions", config?.embedding_dimensions],
        ["Bytes per Embedding", config?.embedding_storage_bytes],
        ["Unindexed Assets", stats?.unindexed_assets],
        [
            "Raw Embedding Storage",
            formatFileSize(stats?.embedding_storage_bytes)
        ]
    ];

    for (const [label, value] of fields) {
        details.appendChild(createResultItem(label, value));
    }

    const consent = $("neural-consent");

    consent.disabled = !consentAvailable;

    if (!consentAvailable) {
        consent.checked = false;
    }

    $("neural-consent-message").textContent =
        !config
            ? "Neural configuration unavailable. Traditional registration remains available."
            : !enabled
                ? "Neural execution is disabled. Traditional registration remains available."
                : !autoEnabled
                    ? "Automatic neural indexing is disabled."
                    : "Optional: allow local neural fingerprint generation.";

    $("detect-ai-message").textContent =
        !config
            ? "Neural status unavailable. Traditional detection remains available."
            : enabled
                ? "Neural comparison may run for indexed assets. Scores are supplementary evidence."
                : "Traditional detection is active. Neural execution is disabled.";
}


/* =========================================
   GPU AND WORKER HEALTH
   ========================================= */

async function checkGPU() {

    const button = $("check-gpu");
    const container = $("gpu-result");

    setButtonLoading(button, true, "Checking...");

    container.replaceChildren();

    try {
        const data = await requestJSON(API.aiHealth, {
            signal: AbortSignal.timeout(30000)
        });

        const model = data.model_info || {};

        addResultGrid(container, [
            ["Worker Status", data.worker_status],
            ["CUDA Available", model.cuda_available],
            ["Device", model.device],
            ["Model Loaded", model.model_loaded],
            ["Embedding Dimensions", model.embedding_dimensions]
        ]);

        container.appendChild(createElement(
            "p",
            "Worker health does not establish model inference accuracy."
        ));

    } catch (error) {
        container.textContent =
            `AI worker unavailable: ${error.message}`;

    } finally {
        setButtonLoading(button, false, "Check GPU");
    }
}


/* =========================================
   FILE VALIDATION AND PREVIEW
   ========================================= */

function validateFile(file) {
    if (!file) {
        throw new Error("Please select an image.");
    }

    if (!file.size) {
        throw new Error("The selected file is empty.");
    }

    if (file.size > MAX_FILE_SIZE) {
        throw new Error("File exceeds 15 MiB.");
    }

    const extension =
        file.name.split(".").pop().toLowerCase();

    if (!ALLOWED_EXTENSIONS.includes(extension)) {
        throw new Error("Unsupported image format.");
    }
}

function initializeImagePreview(inputId, previewId) {

    const input = $(inputId);
    const preview = $(previewId);

    let currentURL = null;

    function clearPreview() {
        if (currentURL) {
            URL.revokeObjectURL(currentURL);
            currentURL = null;
        }

        preview.removeAttribute("src");
        preview.hidden = true;
    }

    input.addEventListener("change", () => {
        clearPreview();

        try {
            const file = input.files[0];
            validateFile(file);

            currentURL = URL.createObjectURL(file);

            preview.src = currentURL;
            preview.hidden = false;

        } catch {
            // Validation is also performed during submission.
        }
    });

    preview.addEventListener("error", clearPreview);
    input.form.addEventListener("reset", clearPreview);
    window.addEventListener("pagehide", clearPreview);
}


/* =========================================
   ASSET REGISTRATION
   ========================================= */

async function registerAsset(event) {

    event.preventDefault();

    const result = $("register-result");
    const button = $("register-button");
    const file = $("register-file").files[0];

    try {
        validateFile(file);

        if (!$("ownership-consent").checked) {
            throw new Error(
                "Confirm that you have permission to register this image."
            );
        }

        const consent =
            !$("neural-consent").disabled &&
            $("neural-consent").checked;

        setButtonLoading(
            button,
            true,
            "Generating Digital DNA..."
        );

        showResult(
            result,
            "",
            "Registering Asset",
            "Generating digital fingerprints..."
        );

        const formData = new FormData();

        formData.append("file", file);
        formData.append("neural_consent", String(consent));

        const data = await requestJSON(API.register, {
            method: "POST",
            body: formData
        });

        if (data.status === "duplicate") {

            const asset = data.asset || {};

            showResult(
                result,
                "warning",
                "Asset Already Registered",
                data.message
            );

            addResultGrid(result, [
                ["Asset ID", asset.id],
                ["Original Filename", asset.original_filename],
                ["SHA-256", asset.sha256],
                ["Registered At", asset.created_at]
            ]);

            renderIndexingResult(result, data.neural_indexing);

            await refreshAIStatus();

            return;
        }

        if (data.status !== "success") {
            throw new Error(
                data.message || "Registration failed."
            );
        }

        const dna = data.digital_dna || {};

        showResult(
            result,
            "success",
            "Asset Registered Successfully",
            data.message
        );

        addResultGrid(result, [
            ["Asset ID", data.asset_id],
            ["Original Filename", data.original_filename],
            ["SHA-256", dna.sha256],
            ["Perceptual Hash", dna.phash],
            ["Difference Hash", dna.dhash],
            ["Image Width", dna.width],
            ["Image Height", dna.height],
            ["File Size", formatFileSize(dna.file_size)]
        ]);

        renderIndexingResult(result, data.neural_indexing);

        $("register-form").reset();

        await refreshAIStatus();

    } catch (error) {

        showResult(
            result,
            "error",
            "Registration Failed",
            error.message
        );

    } finally {

        setButtonLoading(
            button,
            false,
            "Generate Digital DNA"
        );
    }
}

function renderIndexingResult(container, indexing) {

    addHeading(container, "Neural Fingerprint");

    if (!indexing) {
        container.appendChild(createElement(
            "p",
            "No neural indexing information returned."
        ));

        return;
    }

    addResultGrid(container, [
        ["Indexing Status", indexing.status],
        ["Indexed", indexing.indexed],
        ["Model", indexing.model_name],
        ["Dimensions", indexing.embedding_dimensions],
        [
            "Raw Embedding Storage",
            formatFileSize(indexing.embedding_storage_bytes)
        ],
        ["Device", indexing.device],
        [
            "Processing Time",
            `${indexing.processing_time_seconds ?? 0} s`
        ]
    ]);

    if (indexing.message) {
        container.appendChild(
            createElement("p", indexing.message)
        );
    }
}


/* =========================================
   IMAGE DETECTION
   ========================================= */

async function detectImage(event) {

    event.preventDefault();

    const result = $("detect-result");
    const button = $("detect-button");
    const file = $("detect-file").files[0];

    try {
        validateFile(file);

        setButtonLoading(button, true, "Analyzing Image...");

        showResult(
            result,
            "",
            "Detection in Progress",
            "Comparing against registered assets."
        );

        const formData = new FormData();

        formData.append("file", file);

        const startTime = performance.now();

        const data = await requestJSON(API.detect, {
            method: "POST",
            body: formData
        });

        const elapsed =
            (performance.now() - startTime) / 1000;

        renderDetectionResult(result, data, elapsed);

    } catch (error) {

        showResult(
            result,
            "error",
            "Detection Failed",
            error.message
        );

    } finally {

        setButtonLoading(button, false, "Analyze Image");
    }
}


/* =========================================
   DETECTION RESULTS
   ========================================= */

function renderDetectionResult(container, data, elapsed) {

    const best = data.best_match;
    const skipped = data.skipped_assets ?? 0;
    const results = Array.isArray(data.results)
        ? data.results
        : [];

    const neuralAvailable = results.some(
        item => item.neural_analysis?.status === "AVAILABLE"
    );

    if (data.total_registered_assets === 0) {

        showResult(
            container,
            "warning",
            "No Registered Assets",
            "Register an original image before scanning."
        );

    } else if (best?.detected) {

        showResult(
            container,
            "warning",
            "Potential Image Copy Detected",
            "Review the matching evidence and verify its source."
        );

    } else if (skipped > 0) {

        showResult(
            container,
            "warning",
            "Detection Incomplete",
            "Some registered assets could not be compared."
        );

    } else if (neuralAvailable) {

        showResult(
            container,
            "warning",
            "Traditional Match Not Detected",
            "Supplementary neural evidence is available for manual review."
        );

    } else {

        showResult(
            container,
            "success",
            "No Traditional Match Detected",
            "No match was identified among the compared assets."
        );
    }

    addResultGrid(container, [
        ["Candidate", data.candidate_filename],
        ["Registered Assets", data.total_registered_assets],
        ["Assets Compared", data.total_compared],
        ["Skipped Assets", skipped],
        ["Potential Matches", data.potential_matches],
        ["Request Duration", `${elapsed.toFixed(3)} s`]
    ]);

    renderNeuralSummary(container, data.neural_summary);

    if (best) {
        addHeading(container, "Best Traditional Comparison");
        renderComparison(container, best);
    }

    const others = results.filter(item =>
        item.asset_id !== best?.asset_id &&
        (
            item.detected ||
            item.neural_analysis?.status === "AVAILABLE"
        )
    );

    if (others.length > 0) {

        addHeading(
            container,
            "Additional Matching and Neural Evidence"
        );

        for (const item of others) {

            const card = createElement(
                "article", "", "asset-card"
            );

            renderComparison(card, item);

            container.appendChild(card);
        }
    }

    container.appendChild(createElement(
        "p",
        data.disclaimer ||
        "Similarity does not establish ownership or unauthorized use."
    ));
}

function renderComparison(container, match) {

    addResultGrid(container, [
        ["Asset ID", match.asset_id],
        ["Original Filename", match.original_filename],
        ["Classification", match.classification],
        ["Detection Method", match.detection_method],
        ["Traditional Match Detected", match.detected],
        ["Exact SHA-256 Match", match.exact_match],
        ["pHash Similarity", formatPercentage(match.phash_similarity)],
        ["dHash Similarity", formatPercentage(match.dhash_similarity)],
        [
            "Combined Hash Similarity",
            formatPercentage(match.combined_similarity)
        ]
    ]);

    const features = match.feature_analysis;

    if (features) {

        addHeading(container, "Geometric Verification");

        addResultGrid(container, [
            ["Original Keypoints", features.original_keypoints],
            ["Candidate Keypoints", features.candidate_keypoints],
            ["Good Matches", features.good_matches],
            ["Verified Matches", features.verified_matches],
            ["RANSAC Inlier Ratio", formatPercentage(features.inlier_ratio)],
            ["Orientation", features.orientation],
            ["Feature Match", features.feature_match]
        ]);
    }

    renderNeuralEvidence(container, match.neural_analysis);

    if (match.risk_assessment) {
        renderRiskAssessment(
            container,
            match.risk_assessment
        );
    }
}


/* =========================================
   NEURAL EVIDENCE
   ========================================= */

function renderNeuralSummary(container, neural) {

    addHeading(container, "Neural AI Summary");

    if (!neural) {
        container.appendChild(createElement(
            "p", "Neural summary unavailable."
        ));
        return;
    }

    addResultGrid(container, [
        ["Neural Status", neural.status],
        ["Model", neural.model_name],
        ["Indexed Assets", neural.indexed_assets],
        ["Neural Comparisons", neural.compared_assets],
        ["Device", neural.device],
        [
            "Neural Processing Time",
            `${neural.processing_time_seconds ?? 0} s`
        ],
        ["Decision Override", neural.decision_override]
    ]);

    if (neural.message) {
        container.appendChild(
            createElement("p", neural.message)
        );
    }
}

function renderNeuralEvidence(container, neural) {

    addHeading(container, "SSCD Neural Evidence");

    if (!neural) {
        container.appendChild(
            createElement("p", "No neural evidence returned.")
        );

        return;
    }

    const available = neural.status === "AVAILABLE";

    const fields = [
        ["Status", neural.status],
        ["Model", neural.model_name],
        ["Decision Override", neural.decision_override]
    ];

    if (available) {

        fields.push(
            [
                "Cosine Similarity",
                Number.isFinite(neural.cosine_similarity)
                    ? neural.cosine_similarity.toFixed(6)
                    : "Not available"
            ],
            [
                "Neural Similarity Score",
                formatPercentage(neural.similarity_score)
            ],
            ["Embedding Dimensions", neural.embedding_dimensions],
            ["Device", neural.device]
        );
    }

    addResultGrid(container, fields);

    if (neural.message) {
        container.appendChild(
            createElement("p", neural.message)
        );
    }

    if (available) {
        container.appendChild(createElement(
            "p",
            "Supplementary evidence only. Neural decision thresholds are not validated. The score is not a probability of copying or misuse."
        ));
    }
}


/* =========================================
   RISK ASSESSMENT
   ========================================= */

function renderRiskAssessment(container, risk) {

    addHeading(container, "Matching Risk Assessment");

    addResultGrid(container, [
        ["Assessment Version", risk.assessment_version],
        ["Match Strength", risk.match_strength],
        ["Potential Copy", risk.potential_copy_detected],
        ["Misuse Status", risk.misuse_status],
        ["Human Review Required", risk.human_review_required],
        ["Automatic Complaint Allowed", risk.automatic_complaint_allowed],
        ["Decision Source", risk.decision_source],
        ["Neural Decision Override", risk.neural_decision_override]
    ]);

    if (risk.explanation) {
        container.appendChild(
            createElement("p", risk.explanation)
        );
    }

    if (Array.isArray(risk.evidence) && risk.evidence.length) {

        addHeading(container, "Supporting Evidence");

        const list = createElement("ul");

        for (const evidence of risk.evidence) {
            list.appendChild(
                createElement("li", evidence)
            );
        }

        container.appendChild(list);
    }

    if (risk.recommended_action) {

        addHeading(container, "Recommended Action");

        container.appendChild(
            createElement("p", risk.recommended_action)
        );
    }
}


/* =========================================
   ASSET VAULT
   ========================================= */

async function loadAssets() {

    const container = $("assets-container");
    const button = $("refresh-assets");

    button.disabled = true;

    container.textContent = "Loading registered assets...";

    try {

        const [data, indexData] = await Promise.all([
            readAPI(API.assets),
            readAPI(API.unindexed).catch(() => null)
        ]);

        container.replaceChildren();

        $("asset-count").textContent =
            data.total_assets ?? "--";

        const assets = Array.isArray(data.assets)
            ? data.assets
            : [];

        const unindexedIDs = new Set(
            (indexData?.assets || []).map(
                asset => asset.asset_id
            )
        );

        if (!assets.length) {

            const empty = createElement(
                "div", "", "empty-state"
            );

            empty.append(
                createElement("h3", "No Registered Assets"),
                createElement(
                    "p",
                    "Register an authorized original image to generate Digital DNA."
                )
            );

            container.appendChild(empty);

            return;
        }

        for (const asset of assets) {

            const card = createElement(
                "article", "", "asset-card"
            );

            card.appendChild(createElement(
                "h3",
                `#${asset.id} - ${asset.original_filename}`
            ));

            const indexStatus =
                !indexData
                    ? "Unknown"
                    : unindexedIDs.has(asset.id)
                        ? "Not indexed"
                        : "Indexed";

            const fields = [
                ["Registered At", asset.created_at],
                [
                    "Dimensions",
                    `${asset.width ?? "?"} x ${asset.height ?? "?"}`
                ],
                ["File Size", formatFileSize(asset.file_size)],
                ["SHA-256", asset.sha256],
                ["pHash", asset.phash],
                ["dHash", asset.dhash],
                ["Neural Index", indexStatus]
            ];

            for (const [label, value] of fields) {

                const paragraph = createElement("p");

                paragraph.append(
                    createElement("strong", `${label}: `),
                    createElement("code", formatValue(value))
                );

                card.appendChild(paragraph);
            }

            container.appendChild(card);
        }

    } catch (error) {

        container.textContent =
            `Unable to load assets: ${error.message}`;

    } finally {

        button.disabled = false;
    }
}


/* =========================================
   APPLICATION INITIALIZATION
   ========================================= */

function initializeApplication() {

    initializeNavigation();

    initializeImagePreview(
        "register-file", "register-preview"
    );

    initializeImagePreview(
        "detect-file", "detect-preview"
    );

    $("register-form").addEventListener(
        "submit", registerAsset
    );

    $("detect-form").addEventListener(
        "submit", detectImage
    );

    $("refresh-assets").addEventListener(
        "click", loadAssets
    );

    $("refresh-ai").addEventListener(
        "click", refreshAIStatus
    );

    $("check-gpu").addEventListener(
        "click", checkGPU
    );

    checkBackendHealth();
    refreshAIStatus();

    setInterval(checkBackendHealth, 30000);

    console.info("GuardianAI hybrid frontend initialized.");
}

document.addEventListener(
    "DOMContentLoaded",
    initializeApplication
);
