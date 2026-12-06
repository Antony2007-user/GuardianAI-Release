
"use strict";

/* GuardianAI - Video Protection Frontend */

(() => {

    const API = "/api/video";

    function element(tag, text = "", className = "") {

        const node = document.createElement(tag);

        node.textContent = String(text);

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

                    : "Video request failed."

            );
        }

        return data;
    }

    function addFields(container, fields) {

        const grid = element(
            "div", "", "result-grid"
        );

        for (const [label, value] of fields) {

            const item = element(
                "div", "", "result-item"
            );

            item.append(

                element("small", label),

                element(
                    "strong",
                    value ?? "Not available"
                )

            );

            grid.appendChild(item);
        }

        container.appendChild(grid);
    }

    function validateVideo(file) {

        if (!file || !file.size) {

            throw new Error(
                "Select a valid video."
            );
        }

        if (file.size > 50 * 1024 * 1024) {

            throw new Error(
                "Video exceeds 50 MiB."
            );
        }

        const extension = file.name

            .split(".")

            .pop()

            .toLowerCase();

        if (![

            "mp4", "avi", "mov", "mkv", "webm"

        ].includes(extension)) {

            throw new Error(
                "Unsupported video format."
            );
        }
    }

    async function loadVideos(container) {

        container.textContent =
            "Loading video fingerprints...";

        try {

            const data = await request(`${API}/`);

            container.replaceChildren();

            if (!data.videos.length) {

                container.appendChild(

                    element(
                        "p",
                        "No registered videos."
                    )

                );

                return;
            }

            for (const video of data.videos) {

                const card = element(
                    "article", "", "asset-card"
                );

                card.appendChild(

                    element(
                        "h3",
                        `#${video.id} - ${video.original_filename}`
                    )

                );

                addFields(card, [

                    ["SHA-256", video.sha256],

                    [
                        "Resolution",
                        `${video.width} x ${video.height}`
                    ],

                    [
                        "Duration",
                        `${video.duration_seconds} s`
                    ],

                    [
                        "Sampled Frames",
                        video.sampled_frame_count
                    ],

                    [
                        "Registered At",
                        video.created_at
                    ]

                ]);

                container.appendChild(card);
            }

        } catch (error) {

            container.textContent = error.message;
        }
    }

    function createVideoForm(mode, onComplete) {

        const registering = mode === "register";

        const panel = element(
            "article", "", "panel"
        );

        panel.style.marginBottom = "20px";

        panel.append(

            element(

                "h2",

                registering

                    ? "Register Original Video"

                    : "Detect Potential Video Copy"

            ),

            element(

                "p",

                "MP4, AVI, MOV, MKV or WEBM. Maximum 50 MiB and five minutes. Codec support may vary."

            )

        );

        const input = document.createElement("input");

        input.type = "file";

        input.accept = ".mp4,.avi,.mov,.mkv,.webm";

        const upload = element(
            "div", "", "upload-zone"
        );

        upload.appendChild(input);

        const consent = document.createElement("input");

        consent.type = "checkbox";

        const consentLabel = element(
            "label", "", "consent"
        );

        consentLabel.append(

            consent,

            document.createTextNode(
                "I have permission to process this video."
            )

        );

        const button = element(

            "button",

            registering

                ? "Register Video Fingerprint"

                : "Analyze Video",

            "primary-button"

        );

        button.type = "button";

        const result = element(
            "div", "", "result-panel"
        );

        result.hidden = true;

        button.addEventListener(
            "click",
            async () => {

                result.hidden = false;

                result.replaceChildren();

                try {

                    validateVideo(input.files[0]);

                    if (!consent.checked) {

                        throw new Error(
                            "Video processing consent is required."
                        );
                    }

                    button.disabled = true;

                    button.textContent =
                        "Processing Video...";

                    result.textContent =
                        "Generating video fingerprints...";

                    const body = new FormData();

                    body.append(
                        "file",
                        input.files[0]
                    );

                    body.append(
                        "consent",
                        "true"
                    );

                    const data = await request(

                        `${API}/${mode}`,

                        {
                            method: "POST",
                            body
                        }

                    );

                    result.replaceChildren();

                    if (registering) {

                        result.appendChild(

                            element(
                                "h3",
                                data.message
                            )

                        );

                        const dna = data.digital_dna;

                        if (dna) {

                            addFields(result, [

                                ["Video ID", data.video_id],

                                ["SHA-256", dna.sha256],

                                [
                                    "Duration",
                                    `${dna.duration_seconds} s`
                                ],

                                [
                                    "Sampled Frames",
                                    dna.sampled_frame_count
                                ],

                                [
                                    "Original Video Retained",
                                    "No"
                                ]

                            ]);
                        }

                        consent.checked = false;

                        input.value = "";

                        onComplete();

                    } else {

                        addFields(result, [

                            [
                                "Registered Videos",
                                data.total_registered_videos
                            ],

                            [
                                "Compared Videos",
                                data.total_compared
                            ],

                            [
                                "Skipped Videos",
                                data.skipped_videos
                            ],

                            [
                                "Potential Matches",
                                data.potential_matches
                            ]

                        ]);

                        if (!data.best_match) {

                            result.appendChild(

                                element(
                                    "p",
                                    "No comparable registered videos."
                                )

                            );
                        }

                        for (const match of data.results || []) {

                            const card = element(
                                "article",
                                "",
                                "asset-card"
                            );

                            card.appendChild(

                                element(
                                    "h3",
                                    match.original_filename
                                )

                            );

                            addFields(card, [

                                [
                                    "Classification",
                                    match.classification
                                ],

                                [
                                    "Similarity Score",
                                    `${match.similarity_score}%`
                                ],

                                [
                                    "Matching Frame Coverage",
                                    `${match.frame_coverage}%`
                                ],

                                [
                                    "Exact Match",
                                    match.exact_match ? "Yes" : "No"
                                ],

                                [
                                    "Detection Method",
                                    match.detection_method
                                ],

                                [
                                    "Human Review",
                                    match.review_required ? "Required" : "Not flagged"
                                ]

                            ]);

                            result.appendChild(card);
                        }

                        result.appendChild(

                            element(
                                "p",
                                data.disclaimer
                            )

                        );
                    }

                } catch (error) {

                    result.textContent = error.message;

                } finally {

                    button.disabled = false;

                    button.textContent = registering

                        ? "Register Video Fingerprint"

                        : "Analyze Video";
                }
            }
        );

        panel.append(
            upload,
            consentLabel,
            button,
            result
        );

        return panel;
    }

    function initializeVideoPage() {

        const navigation = document.querySelector(
            ".navigation"
        );

        const main = document.querySelector(
            ".main-content"
        );

        if (!navigation || !main) {

            return;
        }

        // Extend existing frontend navigation.

        PAGE_TITLES.video = "Video Protection";

        const navButton = element(
            "button",
            "Video Protection",
            "nav-item"
        );

        navButton.type = "button";

        navButton.dataset.page = "video";

        navigation.appendChild(navButton);

        const section = element(
            "section", "", "page"
        );

        section.id = "video";

        section.hidden = true;

        const vault = element(
            "article", "", "panel"
        );

        const refresh = element(
            "button",
            "Refresh Video Vault",
            "secondary-button"
        );

        refresh.type = "button";

        const records = element("div");

        const refreshVideos = () => loadVideos(records);

        refresh.addEventListener(
            "click",
            refreshVideos
        );

        vault.append(

            element(
                "h2",
                "Registered Video Fingerprints"
            ),

            refresh,

            records

        );

        section.append(

            createVideoForm(
                "register",
                refreshVideos
            ),

            createVideoForm(
                "compare",
                refreshVideos
            ),

            vault,

            element(

                "p",

                "Experimental video detection. Frame similarity does not prove ownership or unauthorized use."

            )

        );

        const footer = main.querySelector(
            ".main-footer"
        );

        main.insertBefore(section, footer);

        navButton.addEventListener(
            "click",
            () => {

                showPage("video");

                refreshVideos();
            }
        );
    }

    document.addEventListener(

        "DOMContentLoaded",

        initializeVideoPage

    );

})();
