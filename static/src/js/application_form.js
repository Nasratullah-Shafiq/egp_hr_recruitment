
(function () {
    "use strict";

    let currentStep = 1;
    const totalSteps = 5;

    let applicationForm = null;
    let container = null;

    let isSubmitting = false;
    let isRestoringDraft = false;

    /*
     * Each job application URL has its own draft.
     */
    const DRAFT_KEY =
        "egp_hr_recruitment_draft_v1_" +
        window.location.pathname;

    /* =====================================================
       BASIC HELPERS
    ====================================================== */

    function getElement(id) {
        return document.getElementById(id);
    }

    function getValue(id) {
        const element = getElement(id);
        return element ? element.value.trim() : "";
    }

    function setValue(element, value) {
        if (element) {
            element.value = value || "";
        }
    }

    function dispatchFieldEvents(element) {
        element.dispatchEvent(
            new Event("input", { bubbles: true })
        );

        element.dispatchEvent(
            new Event("change", { bubbles: true })
        );
    }

    /* =====================================================
       PROGRESS BAR
    ====================================================== */

    function updateProgressBar(step) {
        const percentage = Math.round(
            (step / totalSteps) * 100
        );

        const progressBar = getElement("mainProgressBar");
        const percentageText = getElement("progressPercentage");

        if (progressBar) {
            progressBar.style.width = percentage + "%";
        }

        if (percentageText) {
            percentageText.textContent = percentage + "%";
        }
    }

    /* =====================================================
       STEP INDICATORS
    ====================================================== */

    function updateStepsUI(step) {
        document.querySelectorAll(".step-item").forEach(function (item) {
            const itemStep = parseInt(item.dataset.step, 10);
            const circle = item.querySelector(".step-circle");

            item.classList.remove("active", "completed");

            if (itemStep < step) {
                item.classList.add("completed");

                if (circle) {
                    circle.textContent = "✓";
                }
            } else if (itemStep === step) {
                item.classList.add("active");

                if (circle) {
                    circle.textContent = itemStep;
                }
            } else if (circle) {
                circle.textContent = itemStep;
            }
        });
    }

    /* =====================================================
       AUTOMATIC DRAFT STATUS
    ====================================================== */

    function createDraftStatus() {
        if (getElement("msfDraftStatus")) {
            return;
        }

        const progress = document.querySelector(".msf-progress");

        if (!progress) {
            return;
        }

        const status = document.createElement("div");

        status.id = "msfDraftStatus";
        status.className = "msf-draft-status";

        status.innerHTML =
            '<i class="fa fa-cloud"></i>' +
            '<span>Changes are saved automatically.</span>';

        progress.appendChild(status);
    }

    function updateDraftStatus(message, state) {
        const status = getElement("msfDraftStatus");

        if (!status) {
            return;
        }

        status.classList.remove("saving", "error");

        if (state) {
            status.classList.add(state);
        }

        const text = status.querySelector("span");

        if (text) {
            text.textContent = message;
        }
    }

    /* =====================================================
       NAVIGATION
    ====================================================== */

    function showStep(step, saveDraft = true) {
        if (step < 1 || step > totalSteps) {
            return;
        }

        currentStep = step;

        document.querySelectorAll(".msf-step").forEach(function (element) {
            const elementStep = parseInt(element.dataset.step, 10);

            element.classList.toggle(
                "active-step",
                elementStep === currentStep
            );
        });

        const previousButton = getElement("prevBtn");
        const nextButton = getElement("nextBtn");
        const submitButton = getElement("submitBtn");

        if (previousButton) {
            previousButton.style.display =
                currentStep === 1 ? "none" : "inline-block";
        }

        if (nextButton) {
            nextButton.style.display =
                currentStep === totalSteps ? "none" : "inline-block";
        }

        if (submitButton) {
            submitButton.style.display =
                currentStep === totalSteps ? "inline-block" : "none";
        }

        updateProgressBar(currentStep);
        updateStepsUI(currentStep);

        if (saveDraft && !isRestoringDraft) {
            saveDraftData();
        }

        const formContainer = document.querySelector(".msf-container");

        if (formContainer) {
            const top =
                formContainer.getBoundingClientRect().top +
                window.pageYOffset -
                25;

            window.scrollTo({
                top: top,
                behavior: "smooth"
            });
        }
    }

    /* =====================================================
       GLOBAL NAVIGATION FUNCTION
    ====================================================== */

    window.changeStep = function (direction) {
        if (direction > 0) {
            if (!validateStep(currentStep)) {
                return;
            }

            showStep(currentStep + 1);
        } else {
            showStep(currentStep - 1);
        }
    };

    /* =====================================================
       VALIDATION
    ====================================================== */

    function validateStep(step) {
        const stepElement = document.querySelector(
            '.msf-step[data-step="' + step + '"]'
        );

        if (!stepElement) {
            return true;
        }

        const requiredFields = stepElement.querySelectorAll(
            "input[required], select[required], textarea[required]"
        );

        for (const field of requiredFields) {
            if (field.disabled) {
                continue;
            }

            if (!field.checkValidity()) {
                showStep(step, false);

                window.setTimeout(function () {
                    field.focus();
                    field.reportValidity();
                }, 100);

                return false;
            }
        }

        return true;
    }

    function validateAllSteps() {
        for (let step = 1; step <= totalSteps; step++) {
            if (!validateStep(step)) {
                return false;
            }
        }

        return true;
    }

    /* =====================================================
       AGE CALCULATION
    ====================================================== */

    function setupAgeCalculation() {
        const dateInput = getElement("date_of_birth");
        const ageDisplay = getElement("age_display");

        if (!dateInput || !ageDisplay) {
            return;
        }

        function calculateAge() {
            if (!dateInput.value) {
                ageDisplay.value = "";
                return;
            }

            const birthDate = new Date(
                dateInput.value + "T00:00:00"
            );

            const today = new Date();

            if (
                isNaN(birthDate.getTime()) ||
                birthDate > today
            ) {
                ageDisplay.value = "";
                return;
            }

            let age =
                today.getFullYear() -
                birthDate.getFullYear();

            const monthDifference =
                today.getMonth() - birthDate.getMonth();

            if (
                monthDifference < 0 ||
                (
                    monthDifference === 0 &&
                    today.getDate() < birthDate.getDate()
                )
            ) {
                age--;
            }

            ageDisplay.value =
                age >= 0 ? age + " years" : "";
        }

        dateInput.addEventListener("change", calculateAge);
        dateInput.addEventListener("input", calculateAge);

        calculateAge();
    }

    /* =====================================================
       EDUCATION DOCUMENT APPROVAL
    ====================================================== */

    function setupEducationApproval() {
        const approvalCheckbox =
            getElement("is_document_approved");

        const degreeContainer =
            getElement("degree_field_container");

        const degreeSelect =
            getElement("education_degree_id");

        if (
            !approvalCheckbox ||
            !degreeContainer ||
            !degreeSelect
        ) {
            return;
        }

        function updateDegreeVisibility() {
            const approved = approvalCheckbox.checked;

            degreeContainer.style.display =
                approved ? "" : "none";

            degreeSelect.required = approved;

            if (!approved) {
                degreeSelect.value = "";
            }
        }

        approvalCheckbox.addEventListener(
            "change",
            updateDegreeVisibility
        );

        updateDegreeVisibility();
    }

    /* =====================================================
       SKILL BADGES
    ====================================================== */

    function setupSkillBadges() {
        document.querySelectorAll(".computer-skill").forEach(function (input) {
            const badge = input.closest(".skill-badge");

            if (!badge) {
                return;
            }

            function updateBadge() {
                badge.classList.toggle(
                    "selected",
                    input.checked
                );
            }

            input.addEventListener("change", updateBadge);

            updateBadge();
        });
    }

    /* =====================================================
       CUSTOM COMPUTER SKILLS
       Applicants can add their own skills.
       These are saved only on their application.
    ====================================================== */

    function createCustomSkillRow(value = "") {
        const row = document.createElement("div");

        row.className =
            "custom-skill-row d-flex align-items-center gap-2 mb-2";

        const input = document.createElement("input");

        input.type = "text";
        input.name = "custom_computer_skills";
        input.className =
            "form-control custom-computer-skill";

        input.placeholder = "Enter another computer skill";
        input.maxLength = 150;
        input.value = value;

        const removeButton = document.createElement("button");

        removeButton.type = "button";
        removeButton.className =
            "btn btn-outline-danger remove-custom-skill";

        removeButton.title = "Remove skill";

        removeButton.innerHTML =
            '<i class="fa fa-trash"></i>';

        row.appendChild(input);
        row.appendChild(removeButton);

        return row;
    }

    function updateCustomSkillRemoveButtons() {
        const containerElement = getElement(
            "custom_skills_container"
        );

        if (!containerElement) {
            return;
        }

        const rows = containerElement.querySelectorAll(
            ".custom-skill-row"
        );

        rows.forEach(function (row) {
            const button = row.querySelector(
                ".remove-custom-skill"
            );

            if (button) {
                button.style.display =
                    rows.length > 1 ? "inline-block" : "none";
            }
        });
    }

    function setupCustomComputerSkills() {
        const skillsContainer = getElement(
            "custom_skills_container"
        );

        const addButton = getElement(
            "add_custom_skill"
        );

        if (!skillsContainer || !addButton) {
            return;
        }

        // Make sure at least one input row exists.
        if (!skillsContainer.querySelector(".custom-skill-row")) {
            skillsContainer.appendChild(createCustomSkillRow());
        }

        updateCustomSkillRemoveButtons();

        // Add another skill.
        addButton.addEventListener("click", function () {
            const row = createCustomSkillRow();

            skillsContainer.appendChild(row);

            updateCustomSkillRemoveButtons();

            const input = row.querySelector(
                ".custom-computer-skill"
            );

            if (input) {
                input.focus();
            }

            saveDraftData();
        });

        // Remove a skill row.
        skillsContainer.addEventListener("click", function (event) {
            const removeButton = event.target.closest(
                ".remove-custom-skill"
            );

            if (!removeButton) {
                return;
            }

            const row = removeButton.closest(
                ".custom-skill-row"
            );

            if (row) {
                row.remove();
            }

            // Keep at least one empty input available.
            if (!skillsContainer.querySelector(".custom-skill-row")) {
                skillsContainer.appendChild(createCustomSkillRow());
            }

            updateCustomSkillRemoveButtons();

            saveDraftData();
        });

    }

    function getCustomComputerSkills() {
        const skillsContainer = getElement(
            "custom_skills_container"
        );

        if (!skillsContainer) {
            return [];
        }

        const inputs = skillsContainer.querySelectorAll(
            ".custom-computer-skill"
        );

        const skills = [];

        inputs.forEach(function (input) {
            const value = input.value.trim();

            if (value) {
                skills.push(value);
            }
        });

        return skills;
    }

    function restoreCustomComputerSkills(skills) {
        const skillsContainer = getElement(
            "custom_skills_container"
        );

        if (!skillsContainer) {
            return;
        }

        skillsContainer.innerHTML = "";

        const savedSkills = Array.isArray(skills)
            ? skills
            : [];

        if (savedSkills.length) {
            savedSkills.forEach(function (skill) {
                skillsContainer.appendChild(
                    createCustomSkillRow(skill)
                );
            });
        } else {
            skillsContainer.appendChild(
                createCustomSkillRow()
            );
        }

        updateCustomSkillRemoveButtons();
    }

    /* =====================================================
       NAME MERGING
    ====================================================== */

    function getFullApplicantName() {
        const firstName = getValue("partner_name");
        const lastName = getValue("last_name");

        return [firstName, lastName]
            .filter(Boolean)
            .join(" ")
            .trim();
    }

    function updateApplicantName() {
        const hiddenName = getElement("applicant_name_hidden");

        if (hiddenName) {
            hiddenName.value = getFullApplicantName();
        }
    }

    function setupNameMerging() {
        ["partner_name", "last_name"].forEach(function (id) {
            const field = getElement(id);

            if (field) {
                field.addEventListener(
                    "input",
                    updateApplicantName
                );

                field.addEventListener(
                    "change",
                    updateApplicantName
                );
            }
        });

        updateApplicantName();
    }

    /* =====================================================
       AUTOMATIC DRAFT STORAGE
    ====================================================== */

    function getDraftFields() {
        return container.querySelectorAll(
            "input, select, textarea"
        );
    }

    function getDraftFieldKey(field) {
        return field.id || field.name || null;
    }

    function isFieldExcluded(field) {
        const type = (field.type || "").toLowerCase();

        return [
            "file",
            "submit",
            "button",
            "reset",
            "password"
        ].includes(type);
    }

    function collectDraftData() {
        const fields = {};

        getDraftFields().forEach(function (field) {
            if (isFieldExcluded(field)) {
                return;
            }

            // Custom skills are saved separately as an array.
            if (
                field.classList.contains("custom-computer-skill")
            ) {
                return;
            }

            const key = getDraftFieldKey(field);

            if (!key) {
                return;
            }

            if (
                field.type === "checkbox" ||
                field.type === "radio"
            ) {
                fields[key] = {
                    type: field.type,
                    value: field.checked
                };
            } else if (
                field.tagName === "SELECT" &&
                field.multiple
            ) {
                fields[key] = {
                    type: "multiple",
                    value: Array.from(
                        field.selectedOptions
                    ).map(function (option) {
                        return option.value;
                    })
                };
            } else {
                fields[key] = {
                    type: "value",
                    value: field.value
                };
            }
        });

        return {
            version: 1,
            currentStep: currentStep,
            savedAt: new Date().toISOString(),
            fields: fields,
            customComputerSkills: getCustomComputerSkills()
        };
    }

    function saveDraftData() {
        if (
            isRestoringDraft ||
            isSubmitting
        ) {
            return;
        }

        try {
            const draft = collectDraftData();

            sessionStorage.setItem(
                DRAFT_KEY,
                JSON.stringify(draft)
            );

            updateDraftStatus(
                "Your information is saved automatically.",
                ""
            );
        } catch (error) {
            console.error(
                "Could not save application draft:",
                error
            );

            updateDraftStatus(
                "Automatic saving is unavailable in this browser.",
                "error"
            );
        }
    }

    function getSavedDraft() {
        try {
            const saved = sessionStorage.getItem(DRAFT_KEY);

            if (!saved) {
                return null;
            }

            const draft = JSON.parse(saved);

            if (
                !draft ||
                draft.version !== 1 ||
                !draft.fields
            ) {
                return null;
            }

            return draft;
        } catch (error) {
            console.error(
                "Could not read application draft:",
                error
            );

            return null;
        }
    }

    /* =====================================================
       RESTORE SAVED FIELD VALUES
    ====================================================== */

    function restoreDraftFields(draft) {
        if (!draft || !draft.fields) {
            return;
        }

        isRestoringDraft = true;

        getDraftFields().forEach(function (field) {
            if (isFieldExcluded(field)) {
                return;
            }

            if (
                field.classList.contains("custom-computer-skill")
            ) {
                return;
            }

            const key = getDraftFieldKey(field);

            if (!key || !draft.fields[key]) {
                return;
            }

            const saved = draft.fields[key];

            if (
                field.type === "checkbox" ||
                field.type === "radio"
            ) {
                field.checked = Boolean(saved.value);
                return;
            }

            if (
                field.tagName === "SELECT" &&
                field.multiple
            ) {
                const values = saved.value || [];

                Array.from(field.options).forEach(function (option) {
                    option.selected = values.includes(option.value);
                });

                return;
            }

            if (field.tagName === "SELECT") {
                const savedValue = String(saved.value || "");

                if (!savedValue) {
                    field.value = "";
                    return;
                }

                const optionExists = Array.from(
                    field.options
                ).some(function (option) {
                    return option.value === savedValue;
                });

                if (optionExists) {
                    field.value = savedValue;
                }

                return;
            }

            field.value = saved.value || "";
        });

        // Restore applicant-specific computer skills.
        restoreCustomComputerSkills(
            draft.customComputerSkills || []
        );

        getDraftFields().forEach(function (field) {
            if (isFieldExcluded(field)) {
                return;
            }

            if (
                field.tagName === "SELECT" ||
                field.type === "checkbox" ||
                field.type === "radio" ||
                field.type === "date"
            ) {
                dispatchFieldEvents(field);
            }
        });

        updateApplicantName();

        setupSkillBadges();

        isRestoringDraft = false;
    }

    /* =====================================================
       ASYNCHRONOUS SELECT RESTORATION
    ====================================================== */

    function restoreDynamicSelects(draft) {
        if (!draft) {
            return;
        }

        let attempts = 0;
        const maxAttempts = 20;

        function retryRestore() {
            attempts++;

            isRestoringDraft = true;

            let pending = false;

            getDraftFields().forEach(function (field) {
                if (
                    field.tagName !== "SELECT" ||
                    !draft.fields
                ) {
                    return;
                }

                const key = getDraftFieldKey(field);
                const saved = key ? draft.fields[key] : null;

                if (!saved || saved.type !== "value") {
                    return;
                }

                const savedValue = String(saved.value || "");

                if (!savedValue) {
                    return;
                }

                const optionExists = Array.from(
                    field.options
                ).some(function (option) {
                    return option.value === savedValue;
                });

                if (optionExists && field.value !== savedValue) {
                    field.value = savedValue;
                    dispatchFieldEvents(field);
                } else if (!optionExists) {
                    pending = true;
                }
            });

            isRestoringDraft = false;

            if (pending && attempts < maxAttempts) {
                window.setTimeout(retryRestore, 500);
            } else if (!pending) {
                saveDraftData();
            }
        }

        retryRestore();
    }

    /* =====================================================
       RESTORE CURRENT STEP
    ====================================================== */

    function restoreDraft() {
        const draft = getSavedDraft();

        if (!draft) {
            return;
        }

        updateDraftStatus(
            "Restoring your previously saved application...",
            "saving"
        );

        restoreDraftFields(draft);

        const savedStep = parseInt(
            draft.currentStep,
            10
        );

        const validStep =
            savedStep >= 1 && savedStep <= totalSteps
                ? savedStep
                : 1;

        showStep(validStep, false);

        restoreDynamicSelects(draft);

        updateDraftStatus(
            "Your previous application data has been restored.",
            ""
        );
    }

    /* =====================================================
       SAVE WHEN USER ENTERS DATA
    ====================================================== */

    function setupAutomaticSaving() {
        container.addEventListener("input", function (event) {
            if (
                event.target.matches(
                    "input, textarea"
                )
            ) {
                saveDraftData();
            }
        });

        container.addEventListener("change", function (event) {
            if (
                event.target.matches(
                    "input, select, textarea"
                )
            ) {
                saveDraftData();
            }
        });

        window.addEventListener("pagehide", function () {
            if (!isSubmitting) {
                saveDraftData();
            }
        });
    }

    /* =====================================================
       ORIGINAL ODOO FIELD SYNCHRONIZATION
    ====================================================== */

    function setOriginalField(name, value) {
        if (!applicationForm) {
            return;
        }

        const originalRows = applicationForm.querySelector(
            ".s_website_form_rows"
        );

        if (!originalRows) {
            return;
        }

        const originalFields = originalRows.querySelectorAll(
            '[name="' + name + '"]'
        );

        originalFields.forEach(function (field) {
            setValue(field, value);
        });
    }

    function updateOriginalOdooFields() {
        const fullName = getFullApplicantName();

        setOriginalField("partner_name", fullName);

        setOriginalField(
            "partner_phone",
            getValue("partner_phone")
        );

        setOriginalField(
            "partner_email",
            getValue("partner_email")
        );

        const hiddenName = getElement("applicant_name_hidden");

        if (hiddenName) {
            hiddenName.value = fullName;
        }
    }

    /* =====================================================
       COMPUTER SKILL DATA
    ====================================================== */

    function getSelectedSkills() {
        const selectedSkills = [];

        container.querySelectorAll(
            ".computer-skill:checked"
        ).forEach(function (checkbox) {
            const id = parseInt(checkbox.value, 10);

            if (Number.isInteger(id) && id > 0) {
                selectedSkills.push(id);
            }
        });

        return selectedSkills;
    }

    function updateComputerSkillData() {
        if (!applicationForm) {
            return;
        }

        const skills = getSelectedSkills();

        let hiddenField = applicationForm.querySelector(
            'input[type="hidden"][name="computer_skill_ids"]'
        );

        if (!hiddenField) {
            hiddenField = document.createElement("input");

            hiddenField.type = "hidden";
            hiddenField.name = "computer_skill_ids";

            applicationForm.appendChild(hiddenField);
        }

        hiddenField.value = JSON.stringify([
            [6, 0, skills]
        ]);
    }

    /* =====================================================
       LOADING OVERLAY
    ====================================================== */

    function showLoadingOverlay() {
        const overlay = getElement("msf-loading-overlay");

        if (overlay) {
            overlay.classList.add("active");
        }

        const submitButton = getElement("submitBtn");

        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = "Submitting...";
        }

        const previousButton = getElement("prevBtn");
        const nextButton = getElement("nextBtn");

        if (previousButton) {
            previousButton.disabled = true;
        }

        if (nextButton) {
            nextButton.disabled = true;
        }
    }

    /* =====================================================
       FORM SUBMISSION
       Native POST to the custom Odoo controller.
    ====================================================== */

    function setupFormSubmit() {
        applicationForm = container.closest("form");

        if (!applicationForm) {
            console.error(
                "Recruitment application form was not found."
            );

            return;
        }

        applicationForm.method = "POST";
        applicationForm.enctype = "multipart/form-data";
        applicationForm.noValidate = true;

        applicationForm.addEventListener(
            "submit",
            function (event) {
                if (isSubmitting) {
                    event.stopImmediatePropagation();
                    return;
                }

                // Validate every step before submission.
                if (!validateAllSteps()) {
                    event.preventDefault();
                    event.stopImmediatePropagation();
                    return;
                }

                updateOriginalOdooFields();
                updateComputerSkillData();

                /*
                 * Do not allow Odoo's generic website-form
                 * handlers to intercept the custom submission.
                 *
                 * Do not call preventDefault().
                 */
                event.stopImmediatePropagation();

                /*
                 * The hidden field contains the selected skill IDs.
                 * Disable original checkboxes to avoid duplicate
                 * values in the POST request.
                 */
                container.querySelectorAll(
                    ".computer-skill"
                ).forEach(function (checkbox) {
                    checkbox.disabled = true;
                });

                isSubmitting = true;

                showLoadingOverlay();
            },
            true
        );
    }

    /* =====================================================
       STEP TRACKER CLICK
    ====================================================== */

    function setupStepNavigation() {
        document.querySelectorAll(".step-item").forEach(function (item) {
            item.addEventListener("click", function () {
                const targetStep = parseInt(
                    item.dataset.step,
                    10
                );

                if (
                    !targetStep ||
                    targetStep === currentStep
                ) {
                    return;
                }

                if (targetStep < currentStep) {
                    showStep(targetStep);
                    return;
                }

                for (
                    let step = currentStep;
                    step < targetStep;
                    step++
                ) {
                    if (!validateStep(step)) {
                        return;
                    }
                }

                showStep(targetStep);
            });
        });
    }

    /* =====================================================
       INITIALIZATION
    ====================================================== */

    function initializeApplicationForm() {
        container = document.querySelector(".msf-container");

        if (!container) {
            return;
        }

        const previousButton = getElement("prevBtn");
        const nextButton = getElement("nextBtn");

        if (previousButton) {
            previousButton.addEventListener("click", function () {
                window.changeStep(-1);
            });
        }

        if (nextButton) {
            nextButton.addEventListener("click", function () {
                window.changeStep(1);
            });
        }

        createDraftStatus();

        setupAgeCalculation();
        setupEducationApproval();
        setupSkillBadges();
        setupCustomComputerSkills();
        setupNameMerging();

        setupAutomaticSaving();
        setupStepNavigation();
        setupFormSubmit();

        /*
         * Restore saved application after listeners are registered.
         */
        restoreDraft();

        if (!getSavedDraft()) {
            showStep(1, false);
            saveDraftData();
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeApplicationForm
        );
    } else {
        initializeApplicationForm();
    }

})();


//
// (function () {
//     "use strict";
//
//     let currentStep = 1;
//     const totalSteps = 5;
//
//     let applicationForm = null;
//     let container = null;
//
//     let isSubmitting = false;
//     let isRestoringDraft = false;
//
//     /*
//      * Each job application URL has its own draft.
//      */
//     const DRAFT_KEY =
//         "egp_hr_recruitment_draft_v1_" +
//         window.location.pathname;
//
//     /* =====================================================
//        BASIC HELPERS
//     ====================================================== */
//
//     function getElement(id) {
//         return document.getElementById(id);
//     }
//
//     function getValue(id) {
//         const element = getElement(id);
//         return element ? element.value.trim() : "";
//     }
//
//     function setValue(element, value) {
//         if (element) {
//             element.value = value || "";
//         }
//     }
//
//     function dispatchFieldEvents(element) {
//         element.dispatchEvent(
//             new Event("input", { bubbles: true })
//         );
//
//         element.dispatchEvent(
//             new Event("change", { bubbles: true })
//         );
//     }
//
//     /* =====================================================
//        PROGRESS BAR
//     ====================================================== */
//
//     function updateProgressBar(step) {
//         const percentage = Math.round(
//             (step / totalSteps) * 100
//         );
//
//         const progressBar = getElement("mainProgressBar");
//         const percentageText = getElement("progressPercentage");
//
//         if (progressBar) {
//             progressBar.style.width = percentage + "%";
//         }
//
//         if (percentageText) {
//             percentageText.textContent = percentage + "%";
//         }
//     }
//
//     /* =====================================================
//        STEP INDICATORS
//        Completed steps show check marks.
//     ====================================================== */
//
//     function updateStepsUI(step) {
//         document.querySelectorAll(".step-item").forEach(function (item) {
//             const itemStep = parseInt(item.dataset.step, 10);
//             const circle = item.querySelector(".step-circle");
//
//             item.classList.remove("active", "completed");
//
//             if (itemStep < step) {
//                 item.classList.add("completed");
//
//                 if (circle) {
//                     circle.textContent = "✓";
//                 }
//             } else if (itemStep === step) {
//                 item.classList.add("active");
//
//                 if (circle) {
//                     circle.textContent = itemStep;
//                 }
//             } else if (circle) {
//                 circle.textContent = itemStep;
//             }
//         });
//     }
//
//     /* =====================================================
//        AUTOMATIC DRAFT STATUS
//     ====================================================== */
//
//     function createDraftStatus() {
//         if (getElement("msfDraftStatus")) {
//             return;
//         }
//
//         const progress = document.querySelector(".msf-progress");
//
//         if (!progress) {
//             return;
//         }
//
//         const status = document.createElement("div");
//
//         status.id = "msfDraftStatus";
//         status.className = "msf-draft-status";
//
//         status.innerHTML =
//             '<i class="fa fa-cloud"></i>' +
//             '<span>Changes are saved automatically.</span>';
//
//         progress.appendChild(status);
//     }
//
//     function updateDraftStatus(message, state) {
//         const status = getElement("msfDraftStatus");
//
//         if (!status) {
//             return;
//         }
//
//         status.classList.remove("saving", "error");
//
//         if (state) {
//             status.classList.add(state);
//         }
//
//         const text = status.querySelector("span");
//
//         if (text) {
//             text.textContent = message;
//         }
//     }
//
//     /* =====================================================
//        NAVIGATION
//     ====================================================== */
//
//     function showStep(step, saveDraft = true) {
//         if (step < 1 || step > totalSteps) {
//             return;
//         }
//
//         currentStep = step;
//
//         document.querySelectorAll(".msf-step").forEach(function (element) {
//             const elementStep = parseInt(element.dataset.step, 10);
//
//             element.classList.toggle(
//                 "active-step",
//                 elementStep === currentStep
//             );
//         });
//
//         const previousButton = getElement("prevBtn");
//         const nextButton = getElement("nextBtn");
//         const submitButton = getElement("submitBtn");
//
//         if (previousButton) {
//             previousButton.style.display =
//                 currentStep === 1 ? "none" : "inline-block";
//         }
//
//         if (nextButton) {
//             nextButton.style.display =
//                 currentStep === totalSteps ? "none" : "inline-block";
//         }
//
//         if (submitButton) {
//             submitButton.style.display =
//                 currentStep === totalSteps ? "inline-block" : "none";
//         }
//
//         updateProgressBar(currentStep);
//         updateStepsUI(currentStep);
//
//         if (saveDraft && !isRestoringDraft) {
//             saveDraftData();
//         }
//
//         const formContainer = document.querySelector(".msf-container");
//
//         if (formContainer) {
//             const top =
//                 formContainer.getBoundingClientRect().top +
//                 window.pageYOffset -
//                 25;
//
//             window.scrollTo({
//                 top: top,
//                 behavior: "smooth"
//             });
//         }
//     }
//
//     /* =====================================================
//        GLOBAL NAVIGATION FUNCTION
//     ====================================================== */
//
//     window.changeStep = function (direction) {
//         if (direction > 0) {
//             if (!validateStep(currentStep)) {
//                 return;
//             }
//
//             showStep(currentStep + 1);
//         } else {
//             showStep(currentStep - 1);
//         }
//     };
//
//     /* =====================================================
//        VALIDATION
//     ====================================================== */
//
//     function validateStep(step) {
//         const stepElement = document.querySelector(
//             '.msf-step[data-step="' + step + '"]'
//         );
//
//         if (!stepElement) {
//             return true;
//         }
//
//         const requiredFields = stepElement.querySelectorAll(
//             "input[required], select[required], textarea[required]"
//         );
//
//         for (const field of requiredFields) {
//             if (field.disabled) {
//                 continue;
//             }
//
//             if (!field.checkValidity()) {
//                 showStep(step, false);
//
//                 window.setTimeout(function () {
//                     field.focus();
//                     field.reportValidity();
//                 }, 100);
//
//                 return false;
//             }
//         }
//
//         return true;
//     }
//
//     function validateAllSteps() {
//         for (let step = 1; step <= totalSteps; step++) {
//             if (!validateStep(step)) {
//                 return false;
//             }
//         }
//
//         return true;
//     }
//
//     /* =====================================================
//        AGE CALCULATION
//     ====================================================== */
//
//     function setupAgeCalculation() {
//         const dateInput = getElement("date_of_birth");
//         const ageDisplay = getElement("age_display");
//
//         if (!dateInput || !ageDisplay) {
//             return;
//         }
//
//         function calculateAge() {
//             if (!dateInput.value) {
//                 ageDisplay.value = "";
//                 return;
//             }
//
//             const birthDate = new Date(
//                 dateInput.value + "T00:00:00"
//             );
//
//             const today = new Date();
//
//             if (
//                 isNaN(birthDate.getTime()) ||
//                 birthDate > today
//             ) {
//                 ageDisplay.value = "";
//                 return;
//             }
//
//             let age =
//                 today.getFullYear() -
//                 birthDate.getFullYear();
//
//             const monthDifference =
//                 today.getMonth() - birthDate.getMonth();
//
//             if (
//                 monthDifference < 0 ||
//                 (
//                     monthDifference === 0 &&
//                     today.getDate() < birthDate.getDate()
//                 )
//             ) {
//                 age--;
//             }
//
//             ageDisplay.value =
//                 age >= 0 ? age + " years" : "";
//         }
//
//         dateInput.addEventListener("change", calculateAge);
//         dateInput.addEventListener("input", calculateAge);
//
//         calculateAge();
//     }
//
//     /* =====================================================
//        EDUCATION DOCUMENT APPROVAL
//     ====================================================== */
//
//     function setupEducationApproval() {
//         const approvalCheckbox =
//             getElement("is_document_approved");
//
//         const degreeContainer =
//             getElement("degree_field_container");
//
//         const degreeSelect =
//             getElement("education_degree_id");
//
//         if (
//             !approvalCheckbox ||
//             !degreeContainer ||
//             !degreeSelect
//         ) {
//             return;
//         }
//
//         function updateDegreeVisibility() {
//             const approved = approvalCheckbox.checked;
//
//             degreeContainer.style.display =
//                 approved ? "" : "none";
//
//             degreeSelect.required = approved;
//
//             if (!approved) {
//                 degreeSelect.value = "";
//             }
//         }
//
//         approvalCheckbox.addEventListener(
//             "change",
//             updateDegreeVisibility
//         );
//
//         updateDegreeVisibility();
//     }
//
//     /* =====================================================
//        SKILL BADGES
//     ====================================================== */
//
//     function setupSkillBadges() {
//         document.querySelectorAll(".computer-skill").forEach(function (input) {
//             const badge = input.closest(".skill-badge");
//
//             if (!badge) {
//                 return;
//             }
//
//             function updateBadge() {
//                 badge.classList.toggle(
//                     "selected",
//                     input.checked
//                 );
//             }
//
//             input.addEventListener("change", updateBadge);
//
//             updateBadge();
//         });
//     }
//
//     /* =====================================================
//        NAME MERGING
//     ====================================================== */
//
//     function getFullApplicantName() {
//         const firstName = getValue("partner_name");
//         const lastName = getValue("last_name");
//
//         return [firstName, lastName]
//             .filter(Boolean)
//             .join(" ")
//             .trim();
//     }
//
//     function updateApplicantName() {
//         const hiddenName = getElement("applicant_name_hidden");
//
//         if (hiddenName) {
//             hiddenName.value = getFullApplicantName();
//         }
//     }
//
//     function setupNameMerging() {
//         ["partner_name", "last_name"].forEach(function (id) {
//             const field = getElement(id);
//
//             if (field) {
//                 field.addEventListener(
//                     "input",
//                     updateApplicantName
//                 );
//
//                 field.addEventListener(
//                     "change",
//                     updateApplicantName
//                 );
//             }
//         });
//
//         updateApplicantName();
//     }
//
//     /* =====================================================
//        AUTOMATIC DRAFT STORAGE
//     ====================================================== */
//
//     function getDraftFields() {
//         return container.querySelectorAll(
//             "input, select, textarea"
//         );
//     }
//
//     function getDraftFieldKey(field) {
//         return field.id || field.name || null;
//     }
//
//     function isFieldExcluded(field) {
//         const type = (field.type || "").toLowerCase();
//
//         return [
//             "file",
//             "submit",
//             "button",
//             "reset",
//             "password"
//         ].includes(type);
//     }
//
//     function collectDraftData() {
//         const fields = {};
//
//         getDraftFields().forEach(function (field) {
//             if (isFieldExcluded(field)) {
//                 return;
//             }
//
//             const key = getDraftFieldKey(field);
//
//             if (!key) {
//                 return;
//             }
//
//             if (
//                 field.type === "checkbox" ||
//                 field.type === "radio"
//             ) {
//                 fields[key] = {
//                     type: field.type,
//                     value: field.checked
//                 };
//             } else if (
//                 field.tagName === "SELECT" &&
//                 field.multiple
//             ) {
//                 fields[key] = {
//                     type: "multiple",
//                     value: Array.from(
//                         field.selectedOptions
//                     ).map(function (option) {
//                         return option.value;
//                     })
//                 };
//             } else {
//                 fields[key] = {
//                     type: "value",
//                     value: field.value
//                 };
//             }
//         });
//
//         return {
//             version: 1,
//             currentStep: currentStep,
//             savedAt: new Date().toISOString(),
//             fields: fields
//         };
//     }
//
//     function saveDraftData() {
//         if (
//             isRestoringDraft ||
//             isSubmitting
//         ) {
//             return;
//         }
//
//         try {
//             const draft = collectDraftData();
//
//             sessionStorage.setItem(
//                 DRAFT_KEY,
//                 JSON.stringify(draft)
//             );
//
//             updateDraftStatus(
//                 "Your information is saved automatically.",
//                 ""
//             );
//         } catch (error) {
//             console.error(
//                 "Could not save application draft:",
//                 error
//             );
//
//             updateDraftStatus(
//                 "Automatic saving is unavailable in this browser.",
//                 "error"
//             );
//         }
//     }
//
//     function getSavedDraft() {
//         try {
//             const saved = sessionStorage.getItem(DRAFT_KEY);
//
//             if (!saved) {
//                 return null;
//             }
//
//             const draft = JSON.parse(saved);
//
//             if (
//                 !draft ||
//                 draft.version !== 1 ||
//                 !draft.fields
//             ) {
//                 return null;
//             }
//
//             return draft;
//         } catch (error) {
//             console.error(
//                 "Could not read application draft:",
//                 error
//             );
//
//             return null;
//         }
//     }
//
//     /* =====================================================
//        RESTORE SAVED FIELD VALUES
//     ====================================================== */
//
//     function restoreDraftFields(draft) {
//         if (!draft || !draft.fields) {
//             return;
//         }
//
//         isRestoringDraft = true;
//
//         getDraftFields().forEach(function (field) {
//             if (isFieldExcluded(field)) {
//                 return;
//             }
//
//             const key = getDraftFieldKey(field);
//
//             if (!key || !draft.fields[key]) {
//                 return;
//             }
//
//             const saved = draft.fields[key];
//
//             if (
//                 field.type === "checkbox" ||
//                 field.type === "radio"
//             ) {
//                 field.checked = Boolean(saved.value);
//                 return;
//             }
//
//             if (
//                 field.tagName === "SELECT" &&
//                 field.multiple
//             ) {
//                 const values = saved.value || [];
//
//                 Array.from(field.options).forEach(function (option) {
//                     option.selected = values.includes(option.value);
//                 });
//
//                 return;
//             }
//
//             if (field.tagName === "SELECT") {
//                 const savedValue = String(saved.value || "");
//
//                 if (!savedValue) {
//                     field.value = "";
//                     return;
//                 }
//
//                 const optionExists = Array.from(
//                     field.options
//                 ).some(function (option) {
//                     return option.value === savedValue;
//                 });
//
//                 if (optionExists) {
//                     field.value = savedValue;
//                 }
//
//                 return;
//             }
//
//             field.value = saved.value || "";
//         });
//
//         getDraftFields().forEach(function (field) {
//             if (isFieldExcluded(field)) {
//                 return;
//             }
//
//             if (
//                 field.tagName === "SELECT" ||
//                 field.type === "checkbox" ||
//                 field.type === "radio" ||
//                 field.type === "date"
//             ) {
//                 dispatchFieldEvents(field);
//             }
//         });
//
//         updateApplicantName();
//
//         setupSkillBadges();
//
//         isRestoringDraft = false;
//     }
//
//     /* =====================================================
//        ASYNCHRONOUS SELECT RESTORATION
//        Province and district options may load through AJAX.
//     ====================================================== */
//
//     function restoreDynamicSelects(draft) {
//         if (!draft) {
//             return;
//         }
//
//         let attempts = 0;
//         const maxAttempts = 20;
//
//         function retryRestore() {
//             attempts++;
//
//             isRestoringDraft = true;
//
//             let pending = false;
//
//             getDraftFields().forEach(function (field) {
//                 if (
//                     field.tagName !== "SELECT" ||
//                     !draft.fields
//                 ) {
//                     return;
//                 }
//
//                 const key = getDraftFieldKey(field);
//                 const saved = key ? draft.fields[key] : null;
//
//                 if (!saved || saved.type !== "value") {
//                     return;
//                 }
//
//                 const savedValue = String(saved.value || "");
//
//                 if (!savedValue) {
//                     return;
//                 }
//
//                 const optionExists = Array.from(
//                     field.options
//                 ).some(function (option) {
//                     return option.value === savedValue;
//                 });
//
//                 if (optionExists && field.value !== savedValue) {
//                     field.value = savedValue;
//                     dispatchFieldEvents(field);
//                 } else if (!optionExists) {
//                     pending = true;
//                 }
//             });
//
//             isRestoringDraft = false;
//
//             if (pending && attempts < maxAttempts) {
//                 window.setTimeout(retryRestore, 500);
//             } else if (!pending) {
//                 saveDraftData();
//             }
//         }
//
//         retryRestore();
//     }
//
//     /* =====================================================
//        RESTORE CURRENT STEP
//     ====================================================== */
//
//     function restoreDraft() {
//         const draft = getSavedDraft();
//
//         if (!draft) {
//             return;
//         }
//
//         updateDraftStatus(
//             "Restoring your previously saved application...",
//             "saving"
//         );
//
//         restoreDraftFields(draft);
//
//         const savedStep = parseInt(
//             draft.currentStep,
//             10
//         );
//
//         const validStep =
//             savedStep >= 1 && savedStep <= totalSteps
//                 ? savedStep
//                 : 1;
//
//         showStep(validStep, false);
//
//         restoreDynamicSelects(draft);
//
//         updateDraftStatus(
//             "Your previous application data has been restored.",
//             ""
//         );
//     }
//
//     /* =====================================================
//        SAVE WHEN USER ENTERS DATA
//     ====================================================== */
//
//     function setupAutomaticSaving() {
//         container.addEventListener("input", function (event) {
//             if (
//                 event.target.matches(
//                     "input, textarea"
//                 )
//             ) {
//                 saveDraftData();
//             }
//         });
//
//         container.addEventListener("change", function (event) {
//             if (
//                 event.target.matches(
//                     "input, select, textarea"
//                 )
//             ) {
//                 saveDraftData();
//             }
//         });
//
//         window.addEventListener("pagehide", function () {
//             if (!isSubmitting) {
//                 saveDraftData();
//             }
//         });
//     }
//
//     /* =====================================================
//        ORIGINAL ODOO FIELD SYNCHRONIZATION
//     ====================================================== */
//
//     function setOriginalField(name, value) {
//         if (!applicationForm) {
//             return;
//         }
//
//         const originalRows = applicationForm.querySelector(
//             ".s_website_form_rows"
//         );
//
//         if (!originalRows) {
//             return;
//         }
//
//         const originalFields = originalRows.querySelectorAll(
//             '[name="' + name + '"]'
//         );
//
//         originalFields.forEach(function (field) {
//             setValue(field, value);
//         });
//     }
//
//     function updateOriginalOdooFields() {
//         const fullName = getFullApplicantName();
//
//         setOriginalField("partner_name", fullName);
//
//         setOriginalField(
//             "partner_phone",
//             getValue("partner_phone")
//         );
//
//         setOriginalField(
//             "partner_email",
//             getValue("partner_email")
//         );
//
//         const hiddenName = getElement("applicant_name_hidden");
//
//         if (hiddenName) {
//             hiddenName.value = fullName;
//         }
//     }
//
//     /* =====================================================
//        COMPUTER SKILL DATA
//     ====================================================== */
//
//     function getSelectedSkills() {
//         const selectedSkills = [];
//
//         container.querySelectorAll(
//             ".computer-skill:checked"
//         ).forEach(function (checkbox) {
//             const id = parseInt(checkbox.value, 10);
//
//             if (Number.isInteger(id) && id > 0) {
//                 selectedSkills.push(id);
//             }
//         });
//
//         return selectedSkills;
//     }
//
//     function updateComputerSkillData() {
//         if (!applicationForm) {
//             return;
//         }
//
//         const skills = getSelectedSkills();
//
//         let hiddenField = applicationForm.querySelector(
//             'input[type="hidden"][name="computer_skill_ids"]'
//         );
//
//         if (!hiddenField) {
//             hiddenField = document.createElement("input");
//
//             hiddenField.type = "hidden";
//             hiddenField.name = "computer_skill_ids";
//
//             applicationForm.appendChild(hiddenField);
//         }
//
//         hiddenField.value = JSON.stringify([
//             [6, 0, skills]
//         ]);
//     }
//
//     /* =====================================================
//        LOADING OVERLAY
//     ====================================================== */
//
//     function showLoadingOverlay() {
//         const overlay = getElement("msf-loading-overlay");
//
//         if (overlay) {
//             overlay.classList.add("active");
//         }
//
//         const submitButton = getElement("submitBtn");
//
//         if (submitButton) {
//             submitButton.disabled = true;
//             submitButton.textContent = "Submitting...";
//         }
//
//         const previousButton = getElement("prevBtn");
//         const nextButton = getElement("nextBtn");
//
//         if (previousButton) {
//             previousButton.disabled = true;
//         }
//
//         if (nextButton) {
//             nextButton.disabled = true;
//         }
//     }
//
//     /* =====================================================
//        FORM SUBMISSION
//        Native POST to the custom Odoo controller.
//     ====================================================== */
//
//     function setupFormSubmit() {
//         applicationForm = container.closest("form");
//
//         if (!applicationForm) {
//             console.error(
//                 "Recruitment application form was not found."
//             );
//
//             return;
//         }
//
//         applicationForm.method = "POST";
//         applicationForm.enctype = "multipart/form-data";
//         applicationForm.noValidate = true;
//
//         applicationForm.addEventListener(
//             "submit",
//             function (event) {
//                 if (isSubmitting) {
//                     event.stopImmediatePropagation();
//                     return;
//                 }
//
//                 // Validate every step before submission.
//                 if (!validateAllSteps()) {
//                     event.preventDefault();
//                     event.stopImmediatePropagation();
//                     return;
//                 }
//
//                 updateOriginalOdooFields();
//                 updateComputerSkillData();
//
//                 /*
//                  * Prevent Odoo's generic website-form handlers
//                  * from intercepting the custom submission.
//                  *
//                  * Do not call preventDefault().
//                  * The browser must perform the normal POST.
//                  */
//                 event.stopImmediatePropagation();
//
//                 /*
//                  * The hidden field contains the selected skill IDs.
//                  * Disable the original checkboxes to avoid duplicate
//                  * values in the POST request.
//                  */
//                 container.querySelectorAll(
//                     ".computer-skill"
//                 ).forEach(function (checkbox) {
//                     checkbox.disabled = true;
//                 });
//
//                 /*
//                  * Keep the saved draft until the server successfully
//                  * processes the application.
//                  */
//                 isSubmitting = true;
//
//                 showLoadingOverlay();
//             },
//             true
//         );
//     }
//
//     /* =====================================================
//        STEP TRACKER CLICK
//     ====================================================== */
//
//     function setupStepNavigation() {
//         document.querySelectorAll(".step-item").forEach(function (item) {
//             item.addEventListener("click", function () {
//                 const targetStep = parseInt(
//                     item.dataset.step,
//                     10
//                 );
//
//                 if (
//                     !targetStep ||
//                     targetStep === currentStep
//                 ) {
//                     return;
//                 }
//
//                 if (targetStep < currentStep) {
//                     showStep(targetStep);
//                     return;
//                 }
//
//                 for (
//                     let step = currentStep;
//                     step < targetStep;
//                     step++
//                 ) {
//                     if (!validateStep(step)) {
//                         return;
//                     }
//                 }
//
//                 showStep(targetStep);
//             });
//         });
//     }
//
//     /* =====================================================
//        INITIALIZATION
//     ====================================================== */
//
//     function initializeApplicationForm() {
//         container = document.querySelector(".msf-container");
//
//         if (!container) {
//             return;
//         }
//
//         const previousButton = getElement("prevBtn");
//         const nextButton = getElement("nextBtn");
//
//         if (previousButton) {
//             previousButton.addEventListener("click", function () {
//                 window.changeStep(-1);
//             });
//         }
//
//         if (nextButton) {
//             nextButton.addEventListener("click", function () {
//                 window.changeStep(1);
//             });
//         }
//
//         createDraftStatus();
//
//         setupAgeCalculation();
//         setupEducationApproval();
//         setupSkillBadges();
//         setupNameMerging();
//
//         setupAutomaticSaving();
//         setupStepNavigation();
//         setupFormSubmit();
//
//         /*
//          * Restore saved application after listeners are registered.
//          */
//         restoreDraft();
//
//         if (!getSavedDraft()) {
//             showStep(1, false);
//             saveDraftData();
//         }
//     }
//
//     if (document.readyState === "loading") {
//         document.addEventListener(
//             "DOMContentLoaded",
//             initializeApplicationForm
//         );
//     } else {
//         initializeApplicationForm();
//     }
//
// })();
