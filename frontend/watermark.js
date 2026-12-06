
"use strict";

/* GuardianAI - Digital Watermarking Frontend */

(() => {

    function element(tag, text = "", className = "") {
        const node = document.createElement(tag);
        node.textContent = String(text);

        if (className) {
            node.className = className;
        }

        return node;
    }

    async function loadAssets(select, status) {

        select.replaceChildren();
        select.disabled = true;

        status.textContent = "Loading registered assets...";

        try {

            const response = await fetch("/api/assets/", {
                cache: "no-store"
            });

            if (!response.ok) {
                throw new Error("Unable to load assets.");
            }

            const data = await response.json();

            const assets = Array.isArray(data.assets)
                ? data.assets
                : [];

            if (!assets.length) {

                select.appendChild(
                    element("option", "No registered assets")
                );

                status.textContent =
                    "Register an original image first.";

                return;
            }

            for (const asset of assets) {

                const option = element(
                    "option",
                    `#${asset.id} - ${asset.original_filename}`
                );

                option.value = String(asset.id);

                select.appendChild(option);
            }

            select.disabled = false;

            status.textContent =
                `${assets.length} registered assets available.`;

        } catch (error) {

            status.textContent = error.message;
        }
    }

    async function downloadWatermark(
        select, consent, button, result
    ) {

        result.replaceChildren();

        if (select.disabled) {

            result.textContent =
                "Register an asset before watermarking.";

            return;
        }

        if (!consent.checked) {

            result.textContent =
                "Please confirm watermarking permission.";

            return;
        }

        const assetID = Number(select.value);

        if (!Number.isSafeInteger(assetID) || assetID < 1) {

            result.textContent = "Invalid asset ID.";

            return;
        }

        button.disabled = true;
        button.textContent = "Generating Watermark...";

        try {

            const response = await fetch(
                `/api/watermark/generate/${assetID}`,
                {
                    method: "POST",
                    cache: "no-store"
                }
            );

            if (!response.ok) {

                const data = await response.json();

                throw new Error(
                    typeof data.detail === "string"
                        ? data.detail
                        : "Watermark generation failed."
                );
            }

            const blob = await response.blob();

            if (blob.type !== "image/png") {

                throw new Error(
                    "Unexpected image format."
                );
            }

            const watermarkID =
                response.headers.get(
                    "X-GuardianAI-Watermark-ID"
                ) || "protected";

            const safeID = watermarkID
                .replace(/[^a-zA-Z0-9]/g, "")
                .slice(0, 12);

            const url = URL.createObjectURL(blob);

            const link = document.createElement("a");

            link.href = url;

            link.download =
                `GuardianAI_${assetID}_${safeID}.png`;

            document.body.appendChild(link);

            link.click();
            link.remove();

            setTimeout(
                () => URL.revokeObjectURL(url),
                30000
            );

            result.append(

                element(
                    "p",
                    "Protected image generated successfully."
                ),

                element(
                    "p",
                    `Watermark ID: ${watermarkID}`
                ),

                element(
                    "p",
                    "The original image remains unchanged."
                )
            );

            consent.checked = false;

        } catch (error) {

            result.textContent =
                `Watermark failed: ${error.message}`;

        } finally {

            button.disabled = false;

            button.textContent =
                "Download Protected Image";
        }
    }

    function initializeWatermarking() {

        const section = document.getElementById("assets");

        if (!section) {
            return;
        }

        const panel = element("article", "", "panel");

        panel.style.marginTop = "20px";

        panel.append(

            element("h2", "Digital Watermarking"),

            element(
                "p",
                "Generate a protected copy of a registered image."
            )
        );

        const label = element(
            "label",
            "Select Registered Asset"
        );

        label.htmlFor = "watermark-asset";

        const select = document.createElement("select");

        select.id = "watermark-asset";
        select.disabled = true;

        Object.assign(select.style, {

            width: "100%",
            padding: "12px",
            margin: "12px 0",
            background: "#18263a",
            color: "#f1f5f9",
            border: "1px solid #475569",
            borderRadius: "8px"

        });

        const status = element(
            "p",
            "Select an asset to begin."
        );

        status.setAttribute("role", "status");

        const refresh = element(
            "button",
            "Refresh Assets",
            "secondary-button"
        );

        refresh.type = "button";

        refresh.style.marginBottom = "18px";

        const consent = document.createElement("input");

        consent.type = "checkbox";

        const consentLabel = element(
            "label", "", "consent"
        );

        consentLabel.append(

            consent,

            document.createTextNode(
                "I own this image or have permission to watermark it."
            )

        );

        const generate = element(

            "button",

            "Download Protected Image",

            "primary-button"

        );

        generate.type = "button";

        const result = element("div");

        result.setAttribute("role", "status");

        result.style.marginTop = "15px";

        refresh.addEventListener(
            "click",
            () => loadAssets(select, status)
        );

        generate.addEventListener(
            "click",
            () => downloadWatermark(
                select,
                consent,
                generate,
                result
            )
        );

        document.querySelectorAll(
            '[data-page="assets"]'
        ).forEach(button => {

            button.addEventListener(
                "click",
                () => loadAssets(select, status)
            );

        });

        panel.append(

            label,
            select,
            status,
            refresh,
            consentLabel,
            generate,
            result,

            element(
                "p",
                "Watermarks and metadata may be removed or modified. This feature does not track downloaders or prove ownership."
            )

        );

        section.appendChild(panel);
    }

    document.addEventListener(
        "DOMContentLoaded",
        initializeWatermarking
    );

})();
