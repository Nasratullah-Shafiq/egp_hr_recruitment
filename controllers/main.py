# from odoo import http
# from odoo.http import request
# from odoo.addons.website_hr_recruitment.controllers.main import WebsiteHrRecruitment
# from odoo.addons.auth_signup.controllers.main import AuthSignupHome
#
#
# class AuthSignupHomeInherit(AuthSignupHome):
#
#     def get_auth_signup_qcontext(self):
#         qcontext = super().get_auth_signup_qcontext()
#
#         # Add phone from the HTTP request
#         qcontext['phone'] = request.params.get('phone')
#
#         return qcontext
#
#     def do_signup(self, qcontext):
#
#         values = {
#             'login': qcontext.get('login'),
#             'name': qcontext.get('name'),
#             'phone': qcontext.get('phone'),
#             'password': qcontext.get('password'),
#         }
#
#         if values.get('password') != qcontext.get('confirm_password'):
#             raise ValueError(
#                 "Passwords do not match; please retype them."
#             )
#
#         self._signup_with_values(
#             qcontext.get('token'),
#             values
#         )
#
#
# class CustomHrRecruitment(WebsiteHrRecruitment):
#
#     @http.route(['/jobs/apply/<model("hr.job"):job>'], type='http', auth="public", website=True)
#     def jobs_apply(self, job, **kwargs):
#         # 1. Execute Odoo's original controller logic first
#         response = super(CustomHrRecruitment, self).jobs_apply(job, **kwargs)
#
#         # 2. Fetch the countries from the database
#         countries = request.env['res.country'].sudo().search([])
#         degrees = request.env['hr.recruitment.degree'].sudo().search([])
#         # 3. Inject the 'countries' variable into the template's context
#         response.qcontext['countries'] = countries
#         response.qcontext['degrees'] = degrees
#         return response
#
#
# class PortalDependentDropdowns(http.Controller):
#     # 2. JSON Route to fetch provinces based on country
#     @http.route(['/get_provinces'], type='json', auth="public", methods=['POST'], website=True)
#     def get_provinces(self, country_id):
#         provinces = request.env['res.country.state'].sudo().search_read(
#             [('country_id', '=', int(country_id))],
#             ['id', 'name']
#         )
#         return provinces
#
#     # 3. JSON Route to fetch districts based on province
#     @http.route(['/get_districts'], type='json', auth="public", methods=['POST'], website=True)
#     def get_districts(self, province_id):
#         districts = request.env['employee.district'].sudo().search_read(
#             [('province_id', '=', int(province_id))],
#             ['id', 'name']
#         )
#         return districts


import base64
import json
import logging
import mimetypes
import os
import re

from odoo import http, fields
from odoo.http import request
from odoo.exceptions import ValidationError, UserError

from odoo.addons.website_hr_recruitment.controllers.main import WebsiteHrRecruitment
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.addons.http_routing.models.ir_http import slug


_logger = logging.getLogger(__name__)


# =========================================================
# SIGNUP: ADD PHONE FIELD
# =========================================================

class AuthSignupHomeInherit(AuthSignupHome):

    def get_auth_signup_qcontext(self):
        qcontext = super().get_auth_signup_qcontext()
        qcontext['phone'] = request.params.get('phone')
        return qcontext

    def do_signup(self, qcontext):
        values = {
            'login': qcontext.get('login'),
            'name': qcontext.get('name'),
            'phone': qcontext.get('phone'),
            'password': qcontext.get('password'),
        }

        if values.get('password') != qcontext.get('confirm_password'):
            raise ValueError(
                "Passwords do not match; please retype them."
            )

        self._signup_with_values(qcontext.get('token'), values)


# =========================================================
# WEBSITE RECRUITMENT
# =========================================================

class CustomHrRecruitment(WebsiteHrRecruitment):

    MAX_FILE_SIZE = 10 * 1024 * 1024
    MAX_TOTAL_FILE_SIZE = 25 * 1024 * 1024

    ALLOWED_EXTENSIONS = {
        '.pdf',
        '.doc',
        '.docx',
        '.jpg',
        '.jpeg',
        '.png',
    }

    # =====================================================
    # APPLICATION FORM
    # =====================================================

    @http.route(
        ['/jobs/apply/<model("hr.job"):job>'],
        type='http',
        auth='public',
        website=True
    )
    def jobs_apply(self, job, **kwargs):

        response = super().jobs_apply(job, **kwargs)

        countries = request.env['res.country'].sudo().search([])
        degrees = request.env['hr.recruitment.degree'].sudo().search([])

        if hasattr(response, 'qcontext'):
            response.qcontext['countries'] = countries
            response.qcontext['degrees'] = degrees

        return response

    # =====================================================
    # FIELD VALUE HELPERS
    # =====================================================

    def _get_posted_value(self, post, field_name):
        value = post.get(field_name)

        if value is None:
            return ''

        return str(value).strip()

    def _get_many2one_value(self, model, field_name, value):

        if not value:
            return False

        try:
            record_id = int(value)
        except (TypeError, ValueError):
            raise ValidationError(
                "Invalid value submitted for %s." % field_name
            )

        field = model._fields.get(field_name)

        if not field or field.type != 'many2one':
            raise ValidationError(
                "Invalid Many2one field configuration: %s."
                % field_name
            )

        record = request.env[field.comodel_name].sudo().browse(
            record_id
        ).exists()

        if not record:
            raise ValidationError(
                "The selected value for %s does not exist."
                % field_name
            )

        return record.id

    def _get_selection_value(self, model, field_name, value):

        if not value:
            return False

        field = model._fields.get(field_name)

        if not field or field.type != 'selection':
            raise ValidationError(
                "Invalid selection field: %s." % field_name
            )

        selection = field._description_selection(request.env)

        allowed_values = [
            str(item[0]) for item in selection
        ]

        if value not in allowed_values:
            raise ValidationError(
                "Invalid selection value submitted for %s."
                % field_name
            )

        return value

    def _get_boolean_value(self, value):

        return str(value or '').lower() in (
            '1',
            'true',
            'yes',
            'on',
        )

    def _add_posted_field(
        self,
        applicant_model,
        vals,
        post,
        field_name
    ):
        """
        Read a submitted value and convert it according
        to the actual Odoo field type.
        """

        if field_name not in applicant_model._fields:
            return

        field = applicant_model._fields[field_name]
        value = self._get_posted_value(post, field_name)

        if field.type == 'many2one':

            if value:
                vals[field_name] = self._get_many2one_value(
                    applicant_model,
                    field_name,
                    value
                )

        elif field.type == 'date':

            if value:
                try:
                    converted_date = fields.Date.to_date(value)

                    if not converted_date:
                        raise ValueError

                    vals[field_name] = converted_date

                except (TypeError, ValueError):
                    raise ValidationError(
                        "Invalid date submitted for %s."
                        % field_name
                    )

        elif field.type == 'datetime':

            if value:
                try:
                    converted_datetime = fields.Datetime.to_datetime(
                        value
                    )

                    if not converted_datetime:
                        raise ValueError

                    vals[field_name] = converted_datetime

                except (TypeError, ValueError):
                    raise ValidationError(
                        "Invalid date and time submitted for %s."
                        % field_name
                    )

        elif field.type == 'boolean':

            vals[field_name] = self._get_boolean_value(value)

        elif field.type == 'integer':

            if value:
                try:
                    vals[field_name] = int(value)

                except (TypeError, ValueError):
                    raise ValidationError(
                        "Invalid number submitted for %s."
                        % field_name
                    )

        elif field.type == 'float':

            if value:
                try:
                    vals[field_name] = float(value)

                except (TypeError, ValueError):
                    raise ValidationError(
                        "Invalid number submitted for %s."
                        % field_name
                    )

        elif field.type == 'selection':

            if value:
                vals[field_name] = self._get_selection_value(
                    applicant_model,
                    field_name,
                    value
                )

        elif field.type in ('char', 'text', 'html'):

            if value:
                vals[field_name] = value

    # =====================================================
    # RELATIONSHIP VALIDATION
    # =====================================================

    def _validate_related_field(
        self,
        model,
        vals,
        child_field_name,
        parent_field_name
    ):
        """
        Validate a relationship when both fields are Many2one
        and the child model contains the parent relationship.
        """

        if (
            child_field_name not in model._fields
            or parent_field_name not in model._fields
        ):
            return

        child_field = model._fields[child_field_name]
        parent_field = model._fields[parent_field_name]

        if child_field.type != 'many2one':
            return

        if parent_field.type != 'many2one':
            return

        if child_field_name not in vals:
            return

        if parent_field_name not in vals:
            return

        child_record = request.env[
            child_field.comodel_name
        ].sudo().browse(vals[child_field_name])

        if not child_record.exists():
            raise ValidationError(
                "The selected %s does not exist."
                % child_field_name
            )

        if parent_field_name not in child_record._fields:
            return

        actual_parent = child_record[parent_field_name]

        if actual_parent.id != vals[parent_field_name]:
            raise ValidationError(
                "The selected %s does not belong to the selected %s."
                % (
                    child_field_name,
                    parent_field_name
                )
            )

    def _validate_address_relationships(self, Applicant, vals):

        # Permanent province must belong to the selected country.
        self._validate_related_field(
            Applicant,
            vals,
            'province_id',
            'country_id'
        )

        # Permanent district must belong to the selected province.
        self._validate_related_field(
            Applicant,
            vals,
            'district_id',
            'province_id'
        )

        # Current district must belong to the current province.
        self._validate_related_field(
            Applicant,
            vals,
            'current_district_id',
            'current_province_id'
        )

        # Education province must belong to education country,
        # if both fields are Many2one and the relationship exists.
        self._validate_related_field(
            Applicant,
            vals,
            'education_province_id',
            'education_country'
        )

    # =====================================================
    # IDENTIFICATION NUMBER
    # =====================================================

    def _format_identification_number(self, value):

        digits = re.sub(r'\D', '', value or '')

        if len(digits) != 13:
            raise ValidationError(
                "Identification number must contain exactly 13 digits."
            )

        return (
            digits[:4] + '-' +
            digits[4:8] + '-' +
            digits[8:]
        )

    # =====================================================
    # COMPUTER SKILLS
    # =====================================================

    def _get_computer_skill_ids(self, post):

        raw_value = post.get('computer_skill_ids')

        if not raw_value:
            return []

        try:
            data = json.loads(raw_value)

            # Expected JavaScript format:
            # [[6, 0, [1, 2, 3]]]

            if (
                isinstance(data, list)
                and data
                and isinstance(data[0], list)
                and len(data[0]) == 3
                and data[0][0] == 6
            ):
                skill_ids = data[0][2]

            # Also support a simple list of IDs.
            elif isinstance(data, list):
                skill_ids = data

            else:
                raise ValueError

            if not isinstance(skill_ids, list):
                raise ValueError

            skill_ids = list(set(
                int(item) for item in skill_ids
            ))

        except (ValueError, TypeError, json.JSONDecodeError):
            raise ValidationError(
                "Invalid computer skills submitted."
            )

        if not skill_ids:
            return []

        Skill = request.env['applicant.skill'].sudo()

        existing_skills = Skill.search([
            ('id', 'in', skill_ids)
        ])

        if set(existing_skills.ids) != set(skill_ids):
            raise ValidationError(
                "One or more selected computer skills are invalid."
            )

        return existing_skills.ids

    # =====================================================
    # FILE UPLOADS
    # =====================================================

    def _read_uploaded_files(self, field_name):

        uploaded_files = request.httprequest.files.getlist(
            field_name
        )

        result = []

        for uploaded_file in uploaded_files:

            if not uploaded_file or not uploaded_file.filename:
                continue

            filename = os.path.basename(
                uploaded_file.filename.strip()
            )

            if not filename:
                continue

            extension = ''

            if '.' in filename:
                extension = '.' + filename.rsplit(
                    '.', 1
                )[-1].lower()

            if extension not in self.ALLOWED_EXTENSIONS:
                raise ValidationError(
                    "Unsupported file format: %s. "
                    "Allowed formats: PDF, DOC, DOCX, JPG, JPEG and PNG."
                    % filename
                )

            file_content = uploaded_file.read()

            if not file_content:
                continue

            file_size = len(file_content)

            if file_size > self.MAX_FILE_SIZE:
                raise ValidationError(
                    "File %s exceeds the 10 MB limit."
                    % filename
                )

            mimetype = (
                uploaded_file.mimetype
                or mimetypes.guess_type(filename)[0]
                or 'application/octet-stream'
            )

            result.append({
                'name': filename,
                'datas': base64.b64encode(file_content),
                'mimetype': mimetype,
                'size': file_size,
            })

        return result

    def _validate_total_file_size(
        self,
        main_files,
        experience_files,
        education_files
    ):

        all_files = (
            main_files +
            experience_files +
            education_files
        )

        total_size = sum(
            file_data['size']
            for file_data in all_files
        )

        if total_size > self.MAX_TOTAL_FILE_SIZE:
            raise ValidationError(
                "The total size of all uploaded documents "
                "must not exceed 25 MB."
            )

    # =====================================================
    # CREATE APPLICANT ATTACHMENTS
    # =====================================================

    def _create_applicant_attachments(self, applicant, files):

        Attachment = request.env['ir.attachment'].sudo()

        attachment_ids = []

        for file_data in files:

            attachment = Attachment.create({
                'name': file_data['name'],
                'datas': file_data['datas'],
                'mimetype': file_data['mimetype'],
                'res_model': 'hr.applicant',
                'res_id': applicant.id,
            })

            attachment_ids.append(attachment.id)

        return attachment_ids

    def _link_custom_attachments(
        self,
        applicant,
        field_name,
        attachment_ids
    ):

        if not attachment_ids:
            return

        if field_name not in applicant._fields:
            raise ValidationError(
                "The applicant model does not contain the field %s."
                % field_name
            )

        field = applicant._fields[field_name]

        if field.type != 'many2many':
            raise ValidationError(
                "The field %s must be a Many2many field."
                % field_name
            )

        if field.comodel_name != 'ir.attachment':
            raise ValidationError(
                "The field %s must be related to ir.attachment."
                % field_name
            )

        applicant.write({
            field_name: [(6, 0, attachment_ids)]
        })

    # =====================================================
    # SUBMIT APPLICATION
    # =====================================================

    @http.route(
        [
            '/jobs/apply/submit/<model("hr.job"):job>'
        ],
        type='http',
        auth='public',
        methods=['POST'],
        website=True,
        csrf=True
    )
    def submit_job_application(self, job, **post):

        try:

            # -------------------------------------------------
            # 1. CHECK JOB
            # -------------------------------------------------

            job = job.sudo()

            if not job.exists():
                raise ValidationError(
                    "The selected job position does not exist."
                )

            if not job.active or not job.website_published:
                raise ValidationError(
                    "This job position is no longer accepting applications."
                )

            # -------------------------------------------------
            # 2. REQUIRED FORM VALUES
            # -------------------------------------------------

            required_fields = {
                'partner_name': 'First name',
                'father_name': 'Father name',
                'grand_father_name': 'Grandfather name',
                'identification_no': 'Identification number',
                'date_of_birth': 'Date of birth',
                'gender': 'Gender',
                'partner_phone': 'Phone number',
                'partner_mobile': 'WhatsApp number',
                'partner_email': 'Email address',
                'country_id': 'Permanent country',
                'province_id': 'Permanent province',
                'current_province_id': 'Current province',
                'education_country': 'Education country',
                'education_faculty_id': 'Education faculty',
            }

            for field_name, label in required_fields.items():

                if not self._get_posted_value(
                    post,
                    field_name
                ):
                    raise ValidationError(
                        "%s is required." % label
                    )

            # Declaration validation.
            if not self._get_boolean_value(
                post.get('declaration_check')
            ):
                raise ValidationError(
                    "You must accept the declaration before submitting."
                )

            # Email validation.
            email = self._get_posted_value(
                post,
                'partner_email'
            )

            if not re.match(
                r'^[^@\s]+@[^@\s]+\.[^@\s]+$',
                email
            ):
                raise ValidationError(
                    "Please enter a valid email address."
                )

            # -------------------------------------------------
            # 3. READ UPLOADED FILES
            # -------------------------------------------------

            main_files = self._read_uploaded_files(
                'attachment_ids'
            )

            experience_files = self._read_uploaded_files(
                'experience_attachment_ids'
            )

            education_files = self._read_uploaded_files(
                'education_attachment_ids'
            )

            # Main application documents are mandatory.
            if not main_files:
                raise ValidationError(
                    "Please upload at least one application document."
                )

            # Enforce the combined 25 MB limit.
            self._validate_total_file_size(
                main_files,
                experience_files,
                education_files
            )

            # -------------------------------------------------
            # 4. PREPARE APPLICANT VALUES
            # -------------------------------------------------

            Applicant = request.env['hr.applicant'].sudo()

            first_name = self._get_posted_value(
                post,
                'partner_name'
            )

            last_name = self._get_posted_value(
                post,
                'last_name'
            )

            full_name = ' '.join(
                filter(None, [first_name, last_name])
            ).strip()

            identification_no = (
                self._format_identification_number(
                    self._get_posted_value(
                        post,
                        'identification_no'
                    )
                )
            )

            vals = {
                'name': full_name,
                'partner_name': full_name,
                'job_id': job.id,
                'company_id': (
                    job.company_id.id
                    or request.env.company.id
                ),
                'email_from': email,
                'partner_phone': self._get_posted_value(
                    post,
                    'partner_phone'
                ),
                'partner_mobile': self._get_posted_value(
                    post,
                    'partner_mobile'
                ),
                'identification_no': identification_no,
            }

            # Department comes from the selected job.
            if job.department_id:
                vals['department_id'] = job.department_id.id

            # -------------------------------------------------
            # 5. PERSONAL INFORMATION
            # -------------------------------------------------

            personal_fields = [
                'last_name',
                'father_name',
                'grand_father_name',
                'date_of_birth',
                'gender',
            ]

            for field_name in personal_fields:
                self._add_posted_field(
                    Applicant,
                    vals,
                    post,
                    field_name
                )

            # -------------------------------------------------
            # 6. ADDRESS INFORMATION
            # -------------------------------------------------

            address_fields = [
                'country_id',
                'province_id',
                'district_id',
                'village',
                'permanent_streets',
                'permanent_home_number',
                'current_province_id',
                'current_district_id',
                'current_village',
                'current_streets',
                'current_home_number',
            ]

            for field_name in address_fields:
                self._add_posted_field(
                    Applicant,
                    vals,
                    post,
                    field_name
                )

            # -------------------------------------------------
            # 7. EDUCATION INFORMATION
            # -------------------------------------------------

            education_fields = [
                'education_country',
                'education_province_id',
                'education_degree_id',
                'education_university_id',
                'education_society_id',
                'education_faculty_id',
                'education_major_id',
                'education_duration',
                'education_type',
                'education_in_service',
                'education_start_date',
                'education_end_date',
                'education_batch_no',
                'is_document_approved',
            ]

            for field_name in education_fields:
                self._add_posted_field(
                    Applicant,
                    vals,
                    post,
                    field_name
                )

            # -------------------------------------------------
            # 8. EXPERIENCE INFORMATION
            # -------------------------------------------------

            experience_fields = [
                'organization_id',
                'job_position',
                'department',
                'grade_id',
                'step_id',
                'experience_type',
                'job_start_date',
                'job_end_date',
                'organization_type',
                'status_id',
            ]

            for field_name in experience_fields:
                self._add_posted_field(
                    Applicant,
                    vals,
                    post,
                    field_name
                )

            # -------------------------------------------------
            # 9. OTHER APPLICATION INFORMATION
            # -------------------------------------------------

            if 'type_of_application' in Applicant._fields:
                vals['type_of_application'] = 'online'

            if 'computer_skill_ids' in Applicant._fields:

                skill_field = Applicant._fields[
                    'computer_skill_ids'
                ]

                if skill_field.type != 'many2many':
                    raise ValidationError(
                        "computer_skill_ids must be a Many2many field."
                    )

                skill_ids = self._get_computer_skill_ids(post)

                vals['computer_skill_ids'] = [
                    (6, 0, skill_ids)
                ]

            # -------------------------------------------------
            # 10. VALIDATE RELATIONSHIPS
            # -------------------------------------------------

            self._validate_address_relationships(
                Applicant,
                vals
            )

            # -------------------------------------------------
            # 11. CREATE APPLICANT AND ATTACHMENTS
            # -------------------------------------------------

            with request.env.cr.savepoint():

                applicant = Applicant.create(vals)

                # Main documents:
                # These are automatically linked through the
                # standard ir.attachment res_model/res_id fields.
                self._create_applicant_attachments(
                    applicant,
                    main_files
                )

                # Experience documents.
                experience_attachment_ids = (
                    self._create_applicant_attachments(
                        applicant,
                        experience_files
                    )
                )

                self._link_custom_attachments(
                    applicant,
                    'experience_attachment_ids',
                    experience_attachment_ids
                )

                # Education documents.
                education_attachment_ids = (
                    self._create_applicant_attachments(
                        applicant,
                        education_files
                    )
                )

                self._link_custom_attachments(
                    applicant,
                    'education_attachment_ids',
                    education_attachment_ids
                )

            # -------------------------------------------------
            # 12. SUCCESS
            # -------------------------------------------------

            return request.redirect(
                '/job-thank-you?application_submitted=1'
            )

        except Exception as exc:

            _logger.exception(
                "Website job application submission failed."
            )

            if isinstance(
                exc,
                (ValidationError, UserError, ValueError)
            ):
                message = str(exc)
            else:
                message = (
                    "Your application could not be submitted. "
                    "Please check your information and try again."
                )

            request.session['website_hr_recruitment_error'] = {
                'submit': message
            }

            return request.redirect(
                '/jobs/apply/%s' % slug(job)
            )


# =========================================================
# DEPENDENT DROPDOWNS
# =========================================================

class PortalDependentDropdowns(http.Controller):

    @http.route(
        ['/get_provinces'],
        type='json',
        auth='public',
        methods=['POST'],
        website=True
    )
    def get_provinces(self, country_id):

        try:
            country_id = int(country_id)
        except (TypeError, ValueError):
            return []

        provinces = request.env[
            'res.country.state'
        ].sudo().search_read(
            [('country_id', '=', country_id)],
            ['id', 'name']
        )

        return provinces

    @http.route(
        ['/get_districts'],
        type='json',
        auth='public',
        methods=['POST'],
        website=True
    )
    def get_districts(self, province_id):

        try:
            province_id = int(province_id)
        except (TypeError, ValueError):
            return []

        districts = request.env[
            'employee.district'
        ].sudo().search_read(
            [('province_id', '=', province_id)],
            ['id', 'name']
        )

        return districts
