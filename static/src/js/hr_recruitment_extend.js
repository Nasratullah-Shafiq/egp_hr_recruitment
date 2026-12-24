// /** @odoo-module **/
//
// import publicWidget from "@web/legacy/js/public/public_widget";
// import { _t } from "@web/core/l10n/translation";
//
// // Extend the existing hrRecruitment widget
// publicWidget.registry.hrRecruitment = publicWidget.Widget.extend({
//     // Keep the original selector
//     selector: '#hr_recruitment_form',
//
//     // Extend events (not override)
//     events: function() {
//         return _.extend({}, this._super(), {
//             'focusout #identification_no': '_onFocusOutTazkira',
//         });
//     },
//
//     init: function() {
//         this._super.apply(this, arguments);
//         this.rpc = this.bindService("rpc");
//         this._isTazkiraValid = true;
//     },
//
//     // Add new method for Tazkira validation
//     async _onFocusOutTazkira(ev) {
//         const tazkira = $(ev.currentTarget).val();
//         const $tazkiraInput = $(ev.currentTarget);
//         let $tazkiraMessage = $('#tazkira-message');
//
//         // Create message container if it doesn't exist
//         if (!$tazkiraMessage.length) {
//             $tazkiraInput.after('<div id="tazkira-message" class="alert alert-warning mt-2" style="display: none;"></div>');
//             $tazkiraMessage = $('#tazkira-message');
//         }
//
//         if (!tazkira) {
//             $tazkiraInput.removeClass('border-warning');
//             $tazkiraMessage.hide();
//             this._isTazkiraValid = true;
//             return;
//         }
//
//         // Validate Tazkira format (adjust regex as per your requirement)
//         // Example: Alphanumeric, 5-20 characters
//         const tazkira_regex = /^[A-Za-z0-9]{5,20}$/;
//         if (!tazkira_regex.test(tazkira)) {
//             $tazkiraInput.addClass('border-warning');
//             $tazkiraMessage.text(_t("Please enter a valid Tazkira Number (5-20 alphanumeric characters)")).show();
//             this._isTazkiraValid = false;
//             return;
//         }
//
//         // Check for duplicates via RPC
//         try {
//             const data = await this.rpc('/egp_hr_recruitment/check_tazkira', {
//                 identification_no: tazkira,
//             });
//
//             if (data.exists) {
//                 $tazkiraInput.addClass('border-warning');
//                 $tazkiraMessage.text(_t(data.message)).show();
//                 this._isTazkiraValid = false;
//             } else {
//                 $tazkiraInput.removeClass('border-warning');
//                 $tazkiraMessage.hide();
//                 this._isTazkiraValid = true;
//             }
//         } catch (error) {
//             console.error("Error checking Tazkira:", error);
//             this._isTazkiraValid = true;
//         }
//     },
//
//     // Override the apply button click to include Tazkira validation
//     _onClickApplyButton: function(ev) {
//         // Call original validation if exists
//         if (this._super) {
//             this._super(ev);
//         }
//
//         // Add Tazkira validation
//         const id_card = $('#identification_no');
//         const tazkira = $tazkira.val();
//
//         if (tazkira && !this._isTazkiraValid) {
//             ev.preventDefault();
//             ev.stopPropagation();
//             $('#tazkira-message').show();
//             return false;
//         }
//
//         // Original LinkedIn and Resume validation
//         const $linkedin_profile = $('#recruitment4');
//         const $resume = $('#recruitment6');
//
//         const is_linkedin_empty = !$linkedin_profile.length || $linkedin_profile.val().trim() === '';
//         const is_resume_empty = !$resume.length || !$resume[0].files.length;
//
//         if (is_linkedin_empty && is_resume_empty) {
//             $linkedin_profile.attr('required', true);
//             $resume.attr('required', true);
//         } else {
//             $linkedin_profile.attr('required', false);
//             $resume.attr('required', false);
//         }
//     },
// });

/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { _t } from "@web/core/l10n/translation";

// Extend the existing HR Recruitment widget
publicWidget.registry.hrRecruitment = publicWidget.Widget.extend({

    // Keep the original selector
    selector: '#hr_recruitment_form',

    // Extend existing events
    events: function () {
        return _.extend({}, this._super.apply(this, arguments), {
            'focusout #identification_no': '_onFocusOutIdCard',
        });
    },

    init: function () {
        this._super.apply(this, arguments);
        this.rpc = this.bindService("rpc");
        this._isIdCardValid = true;
    },

    // =========================================================
    // ID CARD VALIDATION
    // =========================================================
    async _onFocusOutIdCard(ev) {

        const idCard = $(ev.currentTarget).val().trim();
        const $idCardInput = $(ev.currentTarget);

        let $idCardMessage = $('#id-card-message');

        // Create message container if it does not exist
        if (!$idCardMessage.length) {
            $idCardInput.after(
                '<div id="id-card-message" class="alert alert-warning mt-2" style="display:none;"></div>'
            );

            $idCardMessage = $('#id-card-message');
        }

        // Empty ID Card
        if (!idCard) {
            $idCardInput.removeClass('border-warning');
            $idCardMessage.hide();
            this._isIdCardValid = true;
            return;
        }

        // Validate ID Card format (5-20 alphanumeric characters)
        const idCardRegex = /^[A-Za-z0-9]{5,20}$/;

        if (!idCardRegex.test(idCard)) {
            $idCardInput.addClass('border-warning');

            $idCardMessage
                .text(_t("Please enter a valid ID Card Number (5-20 alphanumeric characters)."))
                .show();

            this._isIdCardValid = false;
            return;
        }

        // Check duplicate ID Card numbers through RPC
        try {
            const data = await this.rpc(
                '/egp_hr_recruitment/check_tazkira',
                {
                    identification_no: idCard,
                }
            );

            if (data.exists) {
                $idCardInput.addClass('border-warning');

                $idCardMessage
                    .text(_t(data.message))
                    .show();

                this._isIdCardValid = false;

            } else {
                $idCardInput.removeClass('border-warning');
                $idCardMessage.hide();

                this._isIdCardValid = true;
            }

        } catch (error) {
            console.error("Error checking ID Card:", error);

            // Do not block application if server validation fails
            this._isIdCardValid = true;
        }
    },

    // =========================================================
    // APPLICATION BUTTON VALIDATION
    // =========================================================
    _onClickApplyButton: function (ev) {

        // Call original Odoo validation
        if (this._super) {
            this._super.apply(this, arguments);
        }

        // ID Card validation
        const $idCardInput = $('#identification_no');
        const idCard = $idCardInput.val().trim();

        if (idCard && !this._isIdCardValid) {
            ev.preventDefault();
            ev.stopPropagation();

            $('#id-card-message').show();
            $idCardInput.focus();

            return false;
        }

        // Original LinkedIn and Resume validation
        const $linkedinProfile = $('#recruitment4');
        const $resume = $('#recruitment6');

        const isLinkedinEmpty =
            !$linkedinProfile.length ||
            $linkedinProfile.val().trim() === '';

        const isResumeEmpty =
            !$resume.length ||
            !$resume[0].files.length;

        if (isLinkedinEmpty && isResumeEmpty) {
            $linkedinProfile.prop('required', true);
            $resume.prop('required', true);
        } else {
            $linkedinProfile.prop('required', false);
            $resume.prop('required', false);
        }
    },
});
