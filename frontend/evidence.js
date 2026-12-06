
"use strict";

/* GuardianAI - Evidence and PDF Reports */

(() => {

    const evidenceAPI = "/api/evidence";

    function element(tag, text = "", className = "") {

        const node = document.createElement(tag);

        node.textContent = text;

        if (className) {
            node.className = className;
        }

        return node;
    }

    async function request(url, options = {}) {

        const response = await fetch(url, {
            ...options,
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Evidence request failed."
            );
        }

        return data;
    }

    function reportLink(record) {

        const link = element(
            "a",
            "Download PDF Report",
            "primary-button"
        );

        const id = record.evidence_id;

        if (!/^[a-f0-9]{32}$/.test(id)) {
            return element("p", "Invalid evidence ID.");
        }

        link.href = `${evidenceAPI}/${id}/report`;

        link.style.textDecoration = "none";

        return link;
    }

    async function loadEvidence() {

        const container = document.getElementById(
            "evidence-records"
        );

        container.textContent =
            "Loading preserved evidence...";

        try {

            const data = await request(
                `${evidenceAPI}/`
            );

            container.replaceChildren();

            const records = Array.isArray(data.records)
                ? data.records
                : [];

            if (!records.length) {

                const empty = element(
                    "div", "", "empty-state"
                );

                empty.append(
                    element("h3", "No Preserved Evidence"),
                    element(
                        "p",
                        "Preserve an image comparison from the Detect Image page."
                    )
                );

                container.appendChild(empty);
                return;
            }

            for (const record of records) {

                const card = element(
                    "article", "", "asset-card"
                );

                card.append(
                    element(
                        "h3",
                        record.candidate_filename ||
                        "Preserved candidate"
                    ),
                    element(
                        "p",
                        `Evidence ID: ${record.evidence_id}`
                    ),
                    element(
                        "p",
                        `Captured: ${record.captured_at_utc}`
                    ),
                    element(
                        "p",
                        `Potential matches: ${record.potential_matches}`
                    ),
                    element(
                        "p",
                        `SHA-256: ${record.candidate_sha256}`
                    ),
                    element(
                        "p",
                        `User-reported source: ${record.source_url || "Not provided"}`
                    ),
                    reportLink(record)
                );

                container.appendChild(card);
            }

        } catch (error) {

            container.textContent =
                `Unable to load evidence: ${error.message}`;
        }
    }

    function initializeReportsPage() {

        const section = document.getElementById("reports");

        if (!section) {
            return;
        }

        const panel = element(
            "article", "", "panel"
        );

        const header = element(
            "div", "", "panel-header"
        );

        const title = element(
            "div"
        );

        title.append(
            element("h2", "Evidence and Reports"),
            element(
                "p",
                "Locally preserved image comparison records."
            )
        );

        const refresh = element(
            "button", "Refresh", "secondary-button"
        );

        refresh.type = "button";

        refresh.addEventListener(
            "click",
            loadEvidence
        );

        header.append(title, refresh);

        const records = element("div");

        records.id = "evidence-records";

        records.setAttribute("role", "status");

        panel.append(header, records);

        section.replaceChildren(panel);

        document.querySelectorAll(
            '[data-page="reports"]'
        ).forEach(button => {

            button.addEventListener(
                "click",
                loadEvidence
            );
        });
    }

    function initializePreservationControls() {

        const form = document.getElementById(
            "detect-form"
        );

        if (!form) {
            return;
        }

        const panel = element(
            "div", "", "result-panel"
        );

        panel.append(
            element("h3", "Preserve Matching Evidence"),
            element(
                "p",
                "Create a fresh server-side comparison and preserve the candidate locally."
            )
        );

        const sourceLabel = element(
            "label",
            "Source URL (optional)"
        );

        sourceLabel.htmlFor = "evidence-source";

        const source = document.createElement("input");

        source.id = "evidence-source";
        source.type = "url";
        source.maxLength = 2048;
        source.placeholder = "https://example.com/image";

        Object.assign(source.style, {
            width: "100%",
            margin: "10px 0 20px",
            padding: "12px",
            background: "#18263a",
            color: "#f1f5f9",
            border: "1px solid #475569",
            borderRadius: "8px"
        });

        const consentLabel = element(
            "label", "", "consent"
        );

        const consent = document.createElement("input");

        consent.type = "checkbox";
        consent.id = "evidence-consent";

        consentLabel.append(
            consent,
            document.createTextNode(
                "I have permission to preserve this image and its comparison evidence."
            )
        );

        const preserve = element(
            "button",
            "Preserve Evidence",
            "secondary-button"
        );

        preserve.type = "button";

        const result = element("div");

        result.setAttribute("role", "status");

        preserve.addEventListener(
            "click",
            async () => {

                result.replaceChildren();

                const file = document.getElementById(
                    "detect-file"
                ).files[0];

                if (!file) {

                    result.textContent =
                        "Select a candidate image first.";

                    return;
                }

                if (
                    file.size === 0 ||
                    file.size > 15 * 1024 * 1024
                ) {

                    result.textContent =
                        "Select a valid image up to 15 MiB.";

                    return;
                }

                if (!consent.checked) {

                    result.textContent =
                        "Explicit preservation consent is required.";

                    return;
                }

                if (!source.checkValidity()) {

                    result.textContent =
                        "Enter a valid source URL.";

                    return;
                }

                preserve.disabled = true;
                preserve.textContent = "Preserving...";

                try {

                    const body = new FormData();

                    body.append("file", file);
                    body.append("consent", "true");

                    body.append(
                        "source_url",
                        source.value.trim()
                    );

                    const data = await request(
                        `${evidenceAPI}/preserve`,
                        {
                            method: "POST",
                            body
                        }
                    );

                    result.append(
                        element(
                            "p",
                            "Evidence preserved successfully."
                        ),
                        element(
                            "p",
                            `Evidence ID: ${data.evidence_id}`
                        ),
                        reportLink(data)
                    );

                    consent.checked = false;
                    source.value = "";

                } catch (error) {

                    result.textContent =
                        `Preservation failed: ${error.message}`;

                } finally {

                    preserve.disabled = false;

                    preserve.textContent =
                        "Preserve Evidence";
                }
            }
        );

        panel.append(
            sourceLabel,
            source,
            consentLabel,
            preserve,
            result
        );

        form.appendChild(panel);
    }

    document.addEventListener(
        "DOMContentLoaded",
        () => {
            initializeReportsPage();
            initializePreservationControls();
        }
    );

})();
