// International tuition comparison.
// Tuition, scholarship and deposit calculations come from the API.

let allResults = [];
let allResultsUnfiltered = [];

let exchangeRates = { GBP: 1 };
let currencySymbols = { GBP: "£" };
let userCurrency = "GBP";

let debounceTimer;
let subjectRequestNumber = 0;
let comparisonRequestNumber = 0;
let browseAllUKMode = false;
let browseAllUKPage = 1;
let browseAllUKTotalPages = 1;
let browseAllUKUniversityId = "";


function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}


function hasAmount(value) {
    return (
        value !== null
        && value !== undefined
        && String(value).trim() !== ""
        && Number.isFinite(Number(value))
    );
}


async function loadExchangeRates() {
    try {
        const response = await fetch("/api/exchange-rates/");

        if (!response.ok) {
            throw new Error("Exchange-rate request failed.");
        }

        const data = await response.json();

        // This endpoint's rates are expected to use GBP as their base.
        const base = String(
            data.base || data.base_code || "GBP"
        ).toUpperCase();

        if (base !== "GBP") {
            throw new Error("The exchange-rate base is not GBP.");
        }

        if (
            data.rates
            && typeof data.rates === "object"
            && !Array.isArray(data.rates)
        ) {
            exchangeRates = { ...data.rates, GBP: 1 };
        }

        if (
            data.symbols
            && typeof data.symbols === "object"
            && !Array.isArray(data.symbols)
        ) {
            currencySymbols = { ...data.symbols, GBP: "£" };
        }
    } catch (error) {
        console.warn("Currency conversion unavailable:", error);
    }
}


function updateUserCurrency(countryCode) {
    const currencies = {
        NG: "NGN",
        GH: "GHS",
        KE: "KES",
        ZA: "ZAR",
        US: "USD",
        IN: "INR",
        CN: "CNY",
        PK: "PKR",
        BD: "BDT",
        AF: "AFN",
        IR: "IRR",
        IE: "EUR",
        DE: "EUR",
        FR: "EUR",
        ES: "EUR",
        OTHER: "USD"
    };

    const country = String(countryCode || "").toUpperCase();
    userCurrency = currencies[country] || "GBP";
}


function convertCurrency(amount, fromCurrency, toCurrency) {
    if (!hasAmount(amount)) {
        return null;
    }

    const value = Number(amount);

    if (fromCurrency === toCurrency) {
        return value;
    }

    const from = Number(exchangeRates[fromCurrency]);
    const to = Number(exchangeRates[toCurrency]);

    if (
        !Number.isFinite(from)
        || !Number.isFinite(to)
        || from <= 0
        || to <= 0
    ) {
        return null;
    }

    return value / from * to;
}


function formatCurrency(amount, currency) {
    if (!hasAmount(amount)) {
        return "Unavailable";
    }

    const symbol = escapeHtml(
        currencySymbols[currency] || `${currency} `
    );

    const formatted = Number(amount).toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });

    return `${symbol}${formatted}`;
}


function convertedAmountHtml(amount, currency) {
    if (currency === userCurrency) {
        return "";
    }

    const converted = convertCurrency(
        amount,
        currency,
        userCurrency
    );

    if (converted === null) {
        return "";
    }

    return `
        <p class="tuition-card-note">
            ≈ ${formatCurrency(converted, userCurrency)}
        </p>
    `;
}


function feeIsAvailable(result) {
    return (
        result.fee_available !== false
        && hasAmount(result.tuition_fee)
        && hasAmount(result.net_tuition)
        && Number(result.tuition_fee) >= 0
        && Number(result.net_tuition) >= 0
    );
}


function compareFees(a, b, descending = false) {
    const aAvailable = feeIsAvailable(a);
    const bAvailable = feeIsAvailable(b);

    if (aAvailable !== bAvailable) {
        return aAvailable ? -1 : 1;
    }

    if (!aAvailable) {
        return 0;
    }

    // Different currencies remain grouped rather than directly compared.
    const currencyOrder = String(a.currency || "").localeCompare(
        String(b.currency || "")
    );

    if (currencyOrder !== 0) {
        return currencyOrder;
    }

    return descending
        ? Number(b.net_tuition) - Number(a.net_tuition)
        : Number(a.net_tuition) - Number(b.net_tuition);
}


function showResultsSection() {
    document.getElementById("comparison-results")
        ?.classList.remove("hidden");
}


function setResultCount(message) {
    const count = document.getElementById("comparison-count");

    if (count) {
        count.textContent = message;
    }
}


function setVerificationNote(message = "") {
    const note = document.getElementById("comparison-verification-note");

    if (!note) return;

    note.textContent = message;
    note.hidden = !message;
}


function showLoading() {
    showResultsSection();
    setResultCount("Loading courses…");
    setVerificationNote();

    const grid = document.getElementById("comparison-grid");

    if (grid) {
        grid.setAttribute("aria-busy", "true");
        grid.innerHTML = `
            <div class="tuition-result-message" role="status">
                Loading tuition comparison…
            </div>
        `;
    }
}


function showNoResults() {
    showResultsSection();
    setResultCount("0 course options found");

    const grid = document.getElementById("comparison-grid");

    if (grid) {
        grid.setAttribute("aria-busy", "false");
        grid.innerHTML = `
            <div class="tuition-result-message">
                <h3>No Results Found</h3>
                <p>No courses match these filters.</p>
            </div>
        `;
    }
}


function showError(message) {
    showResultsSection();
    setResultCount("Unable to load results");

    const grid = document.getElementById("comparison-grid");

    if (grid) {
        grid.setAttribute("aria-busy", "false");
        grid.innerHTML = `
            <div
                class="tuition-result-message tuition-error"
                role="alert"
            >
                ${escapeHtml(message)}
            </div>
        `;
    }
}


function invalidateComparison() {
    // Any pending response from the old answers must be ignored.
    comparisonRequestNumber += 1;

    allResults = [];
    allResultsUnfiltered = [];
    browseAllUKMode = false;
    setBrowseControls(false);

    document.getElementById("comparison-results")
        ?.classList.add("hidden");

    const grid = document.getElementById("comparison-grid");

    if (grid) {
        grid.replaceChildren();
        grid.setAttribute("aria-busy", "false");
    }

    setResultCount("Answers changed. Select Compare Fees.");
    setVerificationNote();
}


// Cardiff Met offer-letter deposit notice v1
function cardiffMetDepositNoticeHtml(result, currency = null) {
    if (result.university_id !== "UK018") {
        return "";
    }

    const deposit = result.deposit_calculation || {};
    const available = (
        currency !== null
        && deposit.available === true
        && hasAmount(deposit.amount)
        && Number(deposit.amount) >= 0
    );
    const amountHtml = available
        ? `<p class="tuition-card-amount">${formatCurrency(
            deposit.amount, String(deposit.currency || currency)
        )}</p>`
        : "";

    const extraNote = available && deposit.note
        ? `<p class="tuition-card-note">${escapeHtml(deposit.note)}</p>`
        : "";

    return `
        <p class="tuition-card-label">${escapeHtml(
            available ? deposit.label || "Deposit" : "Deposit"
        )}</p>
        ${amountHtml}
        <p class="tuition-card-note" data-cardiff-met-deposit-notice="offer-letter">
            Check your Cardiff Met offer letter for the deposit amount and payment deadline.
        </p>
        ${extraNote}
    `;
}


function createDepositHtml(result, currency) {
    if (result.university_id === "UK018") {
        return cardiffMetDepositNoticeHtml(result, currency);
    }

    if (result.university_id === "IRL001") {
        const policyUrl = String(result.deposit_policy_url || "");
        const policyLink = /^https:\/\/www\.tcd\.ie\//i.test(policyUrl)
            ? `<a class="tuition-card-link" href="${escapeHtml(policyUrl)}" target="_blank" rel="noopener noreferrer">TCD deposit guidance</a>`
            : "";
        return `
            <p class="tuition-card-label">Deposit amount is offer-specific</p>
            <p class="tuition-card-note">
                ${escapeHtml(
                    result.deposit_calculation?.note
                    || "Check the TCD offer portal for the course-specific deposit amount."
                )}
            </p>
            ${policyLink}
        `;
    }

    const deposit = result.deposit_calculation || {};
    const depositCurrency = String(deposit.currency || currency);

    const available = (
        deposit.available === true
        && hasAmount(deposit.amount)
        && Number(deposit.amount) >= 0
    );

    if (!available) {
        return `
            <p class="tuition-card-label">
                ${escapeHtml(
                    deposit.label || "Deposit assessment required"
                )}
            </p>

            <p class="tuition-card-note">
                ${escapeHtml(
                    deposit.note
                    || "Confirm deposit requirements with the university."
                )}
            </p>
        `;
    }

    return `
        <p class="tuition-card-label">
            ${escapeHtml(
                deposit.label || "Estimated deposit before CAS"
            )}
        </p>

        <p class="tuition-card-amount">
            ${formatCurrency(deposit.amount, depositCurrency)}
        </p>

        <p class="tuition-card-note">
            ${escapeHtml(deposit.note || "")}
        </p>
    `;
}


function createComparisonCard(result) {
    const university = escapeHtml(result.university_name);
    const title = escapeHtml(result.course_title);

    const courseId = encodeURIComponent(result.course_id || "");
    const slug = encodeURIComponent(result.university_slug || "");

    const detailsUrl = `/courses/${courseId}/`;
    const universityUrl = `/universities/${slug}/`;

    if (!feeIsAvailable(result)) {
        return `
            <article class="tuition-card">
                <div class="tuition-card-header">
                    <h3>${university}</h3>
                    <p class="tuition-card-note">
                        ${escapeHtml(result.location || "")}
                    </p>
                </div>

                <div class="tuition-card-section">
                    <p class="tuition-card-title">${title}</p>

                    <p class="tuition-card-label">
                        ${escapeHtml(
                            result.fee_label
                            || "Fee verification required"
                        )}
                    </p>

                    <p class="tuition-card-note">
                        ${escapeHtml(
                            result.fee_note
                            || "The published fee needs confirmation."
                        )}
                    </p>

                    <p class="tuition-card-note">
                        No scholarship or deposit amount calculated
                        without an available fee.
                    </p>
                </div>

                ${result.university_id === "UK018" ? `
                    <div class="tuition-card-section">
                        ${cardiffMetDepositNoticeHtml(result)}
                    </div>
                ` : ""}

                <a class="tuition-card-link" href="${detailsUrl}">
                    View Course Details
                </a>
            </article>
        `;
    }

    const currency = String(result.currency || "GBP");
    const calculation = result.scholarship_calculation || {};
    const maximum = calculation.maximum_award_estimate === true;

    const scholarship = hasAmount(result.scholarship)
        ? Number(result.scholarship)
        : 0;
    const tcdScholarshipTermsLabel = result.course_level === "UG"
        ? "TCD undergraduate scholarship terms"
        : "TCD postgraduate scholarship terms";

    const year = /^\d{4}\/\d{2}$/.test(
        String(result.academic_year || "")
    )
        ? String(result.academic_year)
        : "";

    const reviews = Array.isArray(calculation.review)
        ? calculation.review
        : [];

    const notes = Array.isArray(calculation.notes)
        ? calculation.notes
        : [];
    const potentialAward = calculation.potential_award_projection;
    const displayNotes = notes.filter(note => {
        const text = typeof note === "string"
            ? note
            : note?.reason || "";
        return !text.includes(
            "An unverified stored discount was excluded; only verified award rules were evaluated."
        );
    });

    const verificationText = result.fee_verified === true
        ? "Published fee verified"
        : "Stored fee — source verification pending";

    const scholarshipHtml = scholarship > 0
        ? `
            <div class="tuition-card-section">
                <p class="tuition-card-label tuition-card-discount">
                    ${maximum
                        ? "Maximum potential scholarship"
                        : "Tuition reduction"}
                </p>

                <p>
                    ${maximum ? "Up to " : ""}
                    ${formatCurrency(scholarship, currency)}
                </p>

                <p class="tuition-card-note">
                    ${escapeHtml(result.scholarship_info || "")}
                </p>
                ${result.university_id === "IRL001" && /^https:\/\/www\.tcd\.ie\//i.test(String(result.scholarship_policy_url || "")) ? `
                    <a class="tuition-card-link" href="${escapeHtml(result.scholarship_policy_url)}" target="_blank" rel="noopener noreferrer">
                        ${escapeHtml(tcdScholarshipTermsLabel)}
                    </a>
                ` : ""}
            </div>
        `
        : `
            <div class="tuition-card-section">
                <p class="tuition-card-note">
                    ${escapeHtml(
                        result.scholarship_info
                        || "No verified award applied"
                    )}
                </p>
                ${result.scholarship_confirmation_required === true ? `
                    <a class="tuition-card-link" href="/scholarships/">
                        View scholarship details and confirmation steps
                    </a>
                ` : ""}
                ${result.university_id === "IRL001" && /^https:\/\/www\.tcd\.ie\//i.test(String(result.scholarship_policy_url || "")) ? `
                    <a class="tuition-card-link" href="${escapeHtml(result.scholarship_policy_url)}" target="_blank" rel="noopener noreferrer">
                        ${escapeHtml(tcdScholarshipTermsLabel)}
                    </a>
                ` : ""}
            </div>
        `;

    const notesHtml = displayNotes.map(note => {
        const text = typeof note === "string"
            ? note
            : note?.reason || "";

        return text
            ? `<p class="tuition-card-note">${escapeHtml(text)}</p>`
            : "";
    }).join("");

    return `
        <article class="tuition-card">
            <div class="tuition-card-header">
                <h3>
                    <a href="${universityUrl}">${university}</a>
                </h3>

                <p class="tuition-card-note">
                    ${escapeHtml(result.location || "")}
                </p>
            </div>

            <div class="tuition-card-section">
                <p class="tuition-card-title">${title}</p>

                <p class="tuition-card-note">
                    ${escapeHtml(result.duration || "")}
                    • Starts ${escapeHtml(result.start_date || "")}
                </p>
            </div>

            <div class="tuition-card-section">
                <p class="tuition-card-label">
                    ${escapeHtml(result.fee_label || "Tuition fee")}
                    ${year ? `(${escapeHtml(year)})` : ""}
                </p>

                <p class="tuition-card-amount">
                    ${formatCurrency(result.tuition_fee, currency)}
                </p>

                ${convertedAmountHtml(result.tuition_fee, currency)}

                <p class="tuition-card-note">
                    ${verificationText}
                </p>

                <p class="tuition-card-note">
                    ${escapeHtml(result.fee_note || "")}
                </p>
            </div>

            ${scholarshipHtml}

            <div class="tuition-card-section">
                <p class="tuition-card-label">
                    ${escapeHtml(
                        calculation.label || "Net tuition fee"
                    )}
                </p>

                <p class="tuition-card-amount">
                    ${formatCurrency(result.net_tuition, currency)}
                </p>

                ${convertedAmountHtml(result.net_tuition, currency)}
            </div>

            ${potentialAward && hasAmount(potentialAward.maximum_discount)
                && hasAmount(potentialAward.potential_net) ? `
                <div class="tuition-card-section tuition-card-potential-award">
                    <p class="tuition-card-label">Potential scholarship if eligible</p>
                    <p class="tuition-card-amount">
                        Up to ${formatCurrency(potentialAward.maximum_discount, currency)}
                    </p>
                    <p class="tuition-card-label">Potential net tuition</p>
                    <p class="tuition-card-amount">
                        ${formatCurrency(potentialAward.potential_net, currency)}
                    </p>
                    <p class="tuition-card-note">
                        ${escapeHtml(potentialAward.name)}. This is a conditional estimate, not an awarded discount; the confirmed net above is unchanged. Check the scholarship page for eligibility and award confirmation.
                    </p>
                    <a class="tuition-card-link" href="/scholarships/">
                        Review scholarship eligibility
                    </a>
                </div>
            ` : ""}

            <div class="tuition-card-section">
                ${createDepositHtml(result, currency)}
            </div>

            ${reviews.length > 0 ? `
                <p class="tuition-card-note">
                    ${reviews.length} award(s) were not deducted;
                    eligibility or rules require confirmation.
                </p>
            ` : ""}

            ${notesHtml}

            <a class="tuition-card-link" href="${detailsUrl}">
                View Course Details
            </a>
        </article>
    `;
}


function displayResults(results) {
    if (!Array.isArray(results) || results.length === 0) {
        showNoResults();
        return;
    }

    showResultsSection();

    setResultCount(
        `${results.length} course ${
            results.length === 1 ? "option" : "options"
        } found`
    );

    const grid = document.getElementById("comparison-grid");

    if (!grid) {
        console.error("Missing element: #comparison-grid");
        return;
    }

    grid.setAttribute("aria-busy", "false");
    grid.innerHTML = results.map(createComparisonCard).join("");
}


function filterResultsByLevel(level) {
    const selected = String(level || "").trim().toUpperCase();

    const groups = {
        UG: ["UG", "TOPUP"],
        UNDERGRADUATE: ["UG", "TOPUP"],
        PG: ["PG", "PGT", "MRES"],
        POSTGRADUATE: ["PG", "PGT", "MRES"],
        PGT: ["PG", "PGT"],
        TOPUP: ["TOPUP"],
        "TOP-UP": ["TOPUP"],
        MRES: ["MRES"]
    };

    if (["", "ALL", "ALL LEVELS"].includes(selected)) {
        allResults = [...allResultsUnfiltered];
    } else {
        const allowed = groups[selected] || [selected];

        allResults = allResultsUnfiltered.filter(result =>
            allowed.includes(
                String(result.course_level || "").toUpperCase()
            )
        );
    }

    const sortBy = document.getElementById("sort-filter")
        ?.value || "lowest";

    sortResults(sortBy);
}


function sortResults(sortBy) {
    allResults.sort(
        (a, b) => compareFees(a, b, sortBy === "highest")
    );

    displayResults(allResults);
}


async function handleFormSubmit(event) {
    event.preventDefault();
    await loadComparison(false);
}


function setBrowseControls(active, data = {}) {
    const universityFilter = document.getElementById(
        "verified-uk-university-filter"
    );
    const universitySelect = document.getElementById(
        "verified-uk-university"
    );
    const pagination = document.getElementById(
        "verified-uk-catalog-pagination"
    );
    const levelFilter = document.getElementById("level-filter");
    const applyLevelFilter = document.getElementById("level-search-btn");

    if (universityFilter) universityFilter.hidden = !active;
    if (pagination) pagination.hidden = !active;
    if (levelFilter) levelFilter.closest("div").hidden = active;
    if (applyLevelFilter) applyLevelFilter.hidden = active;

    if (!active || !universitySelect) return;

    const options = Array.isArray(data.university_options)
        ? data.university_options
        : [];
    const currentValue = String(data.filters?.university_id || "");
    universitySelect.innerHTML = [
        '<option value="">All UK universities</option>',
        ...options.map(university =>
            `<option value="${escapeHtml(university.university_id)}">${escapeHtml(university.name)}</option>`
        )
    ].join("");
    universitySelect.value = currentValue;

    const page = Number(data.page || 1);
    const totalPages = Number(data.total_pages || 1);
    const pageStatus = document.getElementById("verified-uk-page-status");
    const previous = document.getElementById("verified-uk-previous");
    const next = document.getElementById("verified-uk-next");

    if (pageStatus) pageStatus.textContent = `Page ${page} of ${totalPages}`;
    if (previous) previous.disabled = page <= 1;
    if (next) next.disabled = page >= totalPages;
}


async function loadComparison(browseAllUK = false, page = 1, universityId = "") {
    const form = document.getElementById("tuition-compare-form");
    if (!form) return;

    if (!browseAllUK && !form.reportValidity()) return;
    const requestNumber = ++comparisonRequestNumber;
    const formData = new FormData(form);

    const residence = String(
        formData.get("residence") || ""
    ).trim().toUpperCase();

    const destination = browseAllUK
        ? "UK"
        : String(formData.get("destination") || "").trim().toUpperCase();

    const programme = String(
        formData.get("programme") || ""
    ).trim().toUpperCase();

    const subject = String(
        formData.get("subject") || ""
    ).trim();

    if (!destination || (!browseAllUK && (!programme || !subject))) {
        showError(
            "Select a destination, programme and subject."
        );
        return;
    }

    allResults = [];
    allResultsUnfiltered = [];
    browseAllUKMode = browseAllUK;
    browseAllUKPage = page;
    browseAllUKUniversityId = universityId;
    if (!browseAllUK) setBrowseControls(false);

    updateUserCurrency(residence);
    showLoading();

    const params = new URLSearchParams({
        residence,
        destination,
        programme: browseAllUK ? "" : programme,
        subject: browseAllUK ? "" : subject,
        fee_status: "international"
    });

    if (browseAllUK) {
        params.set("browse_all_uk", "1");
        params.set("page", String(page));
        params.set(
            "sort",
            document.getElementById("sort-filter")?.value || "lowest"
        );
        if (universityId) params.set("university_id", universityId);
    }

    for (const key of [
        "requires_student_visa",
        "self_funded"
    ]) {
        const answer = String(formData.get(key) || "").trim();

        // Missing answers remain unknown.
        if (answer === "yes" || answer === "no") {
            params.set(key, answer);
        }
    }

    const residenceRegion = String(
        formData.get("residence_region") || ""
    ).trim();

    if (residence === "IN" && residenceRegion) {
        params.set("residence_region", residenceRegion);
    }

    try {
        const response = await fetch(
            `/api/compare-tuition/?${params.toString()}`
        );

        const data = await response.json();

        if (requestNumber !== comparisonRequestNumber) {
            return;
        }

        if (!response.ok) {
            throw new Error(
                data.error || `Request failed (${response.status}).`
            );
        }

        if (!Array.isArray(data.results)) {
            throw new Error("The API returned an unexpected response.");
        }

        if (data.filters?.country === "UK") {
            const excluded = Number(data.pending_excluded_count || 0);
            setVerificationNote(browseAllUK
                ? `${data.count} verified courses across ${data.verified_university_count} UK universities are available. ${excluded} unverified ${excluded === 1 ? "route remains" : "routes remain"} outside the catalogue for review.`
                : excluded > 0
                    ? `${excluded} matching UK ${excluded === 1 ? "route was" : "routes were"} omitted because tuition evidence is not verified. Pending cases remain in the refresh review logs.`
                    : "Only UK routes with verified tuition evidence are shown."
            );
        } else {
            setVerificationNote();
        }

        if (browseAllUK) {
            setBrowseControls(true, data);
            browseAllUKPage = Number(data.page || page);
            browseAllUKTotalPages = Number(data.total_pages || 1);
            allResultsUnfiltered = [...data.results];
            allResults = [...data.results];
            displayResults(allResults);
            setResultCount(
                `Showing ${allResults.length} of ${data.count} verified courses`
            );
            return;
        }

        setBrowseControls(false);

        allResultsUnfiltered = [...data.results];
        allResults = [...data.results];

        const levelFilter = document.getElementById("level-filter");

        if (levelFilter) {
            levelFilter.value = "";
        }

        const sortBy = document.getElementById("sort-filter")
            ?.value || "lowest";

        sortResults(sortBy);

    } catch (error) {
        if (requestNumber !== comparisonRequestNumber) {
            return;
        }

        console.error("Tuition comparison failed:", error);

        showError(
            error.message || "Unable to load tuition comparison."
        );
    }
}


function selectSubject(code, name) {
    const input = document.getElementById("subject");

    if (input) {
        input.value = String(name || "");
        input.dataset.subjectCode = String(code || "");
    }

    document.getElementById("subject-suggestions")
        ?.classList.add("hidden");

    invalidateComparison();
}


function displaySubjectSuggestions(subjects) {
    const container = document.getElementById("subject-suggestions");

    if (!container) {
        return;
    }

    container.replaceChildren();
    container.classList.remove("hidden");

    if (!Array.isArray(subjects) || subjects.length === 0) {
        const message = document.createElement("p");
        message.className = "tuition-suggestion-message";
        message.textContent = "No subjects found";
        container.appendChild(message);
        return;
    }

    for (const subject of subjects) {
        const button = document.createElement("button");

        button.type = "button";
        button.className = "tuition-suggestion";
        button.textContent = String(subject.name || "");

        button.addEventListener("click", () => {
            subjectRequestNumber += 1;
            clearTimeout(debounceTimer);

            selectSubject(subject.subject_code, subject.name);
        });

        container.appendChild(button);
    }
}


async function fetchSubjects(query, requestNumber) {
    try {
        const response = await fetch(
            `/api/subjects/?q=${encodeURIComponent(query)}`
        );

        if (!response.ok) {
            throw new Error("Subject search failed.");
        }

        const data = await response.json();

        if (requestNumber !== subjectRequestNumber) {
            return;
        }

        displaySubjectSuggestions(data.subjects);

    } catch (error) {
        if (requestNumber === subjectRequestNumber) {
            document.getElementById("subject-suggestions")
                ?.classList.add("hidden");
        }

        console.warn("Subject search unavailable:", error);
    }
}


function setupSubjectAutocomplete() {
    const input = document.getElementById("subject");
    const suggestions = document.getElementById("subject-suggestions");

    if (!input || !suggestions) {
        return;
    }

    input.addEventListener("input", () => {
        clearTimeout(debounceTimer);

        const requestNumber = ++subjectRequestNumber;
        const query = input.value.trim();

        delete input.dataset.subjectCode;

        if (query.length < 2) {
            suggestions.classList.add("hidden");
            return;
        }

        debounceTimer = setTimeout(
            () => fetchSubjects(query, requestNumber),
            300
        );
    });

    input.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            subjectRequestNumber += 1;
            clearTimeout(debounceTimer);
            suggestions.classList.add("hidden");
        }
    });

    document.addEventListener("click", event => {
        if (
            !input.contains(event.target)
            && !suggestions.contains(event.target)
        ) {
            subjectRequestNumber += 1;
            clearTimeout(debounceTimer);
            suggestions.classList.add("hidden");
        }
    });
}


function setupDepositInputs() {
    const residence = document.getElementById("residence-country");
    const regionField = document.getElementById(
        "residence-region-field"
    );
    const regionInput = document.getElementById("residence-region");

    function updateRegionVisibility() {
        const isIndia = (
            String(residence?.value || "").toUpperCase() === "IN"
        );

        if (regionField) {
            regionField.hidden = !isIndia;
        }

        if (regionInput) {
            regionInput.disabled = !isIndia;

            if (!isIndia) {
                regionInput.value = "";
            }
        }
    }

    updateRegionVisibility();

    residence?.addEventListener("change", () => {
        updateRegionVisibility();
        updateUserCurrency(residence.value);
    });
}


function initializeTuitionComparison() {
    const form = document.getElementById("tuition-compare-form");

    if (!form) {
        return;
    }

    form.addEventListener("submit", handleFormSubmit);

    document.getElementById("browse-all-verified-uk")
        ?.addEventListener("click", () => loadComparison(true, 1, ""));

    document.getElementById("verified-uk-university")
        ?.addEventListener("change", event => {
            loadComparison(true, 1, event.currentTarget.value);
        });

    document.getElementById("verified-uk-previous")
        ?.addEventListener("click", () => {
            if (browseAllUKPage > 1) {
                loadComparison(
                    true,
                    browseAllUKPage - 1,
                    browseAllUKUniversityId
                );
            }
        });

    document.getElementById("verified-uk-next")
        ?.addEventListener("click", () => {
            if (browseAllUKPage < browseAllUKTotalPages) {
                loadComparison(
                    true,
                    browseAllUKPage + 1,
                    browseAllUKUniversityId
                );
            }
        });

    // Old results must not remain visible after answers change.
    form.addEventListener("input", invalidateComparison);
    form.addEventListener("change", invalidateComparison);

    const levelFilter = document.getElementById("level-filter");

    levelFilter?.addEventListener("change", () => {
        filterResultsByLevel(levelFilter.value);
    });

    document.getElementById("level-search-btn")
        ?.addEventListener("click", () => {
            filterResultsByLevel(levelFilter?.value || "");
        });

    document.getElementById("sort-filter")
        ?.addEventListener("change", event => {
            if (browseAllUKMode) {
                loadComparison(
                    true,
                    1,
                    browseAllUKUniversityId
                );
            } else {
                sortResults(event.target.value);
            }
        });

    updateUserCurrency(
        document.getElementById("residence-country")?.value
    );

    setupDepositInputs();
    setupSubjectAutocomplete();

    // Comparing fees does not wait for currency conversion.
    loadExchangeRates().then(() => {
        if (allResults.length > 0) {
            displayResults(allResults);
        }
    });
}


if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        initializeTuitionComparison
    );
} else {
    initializeTuitionComparison();
}
