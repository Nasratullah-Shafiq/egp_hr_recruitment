import re
import urllib
from datetime import datetime

from dateutil.relativedelta import relativedelta
from odoo import fields, models, api, _, Command
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError


class HrApplicant(models.Model):
    _inherit = "hr.applicant"
    _order = "total_marks desc"

    father_name = fields.Char(string='Father Name', required=True)
    last_name = fields.Char(string='Last Name')
    grand_father_name = fields.Char(string='Grand Father Name', required=True)
    partner_name = fields.Char(string="Applicant's Name", required=True)
    date_of_birth = fields.Date(string="Date of birth", required=True)

    # P2 Information
    execution_type = fields.Selection(
        selection=lambda self: self.env['hr.employee']._fields['execution_type'].selection,
        string='Execution Type',
        default='جدیدالتقرر'
    )
    p2_form_no = fields.Char(string='P2 Form No',required=True)
    p2_approval_date = fields.Date(string='P2 Approval Date',required=True)
    organizer = fields.Char(string='Organizer',tracking=True,required=True)
    arranger_id = fields.Char(string='Agreed By', tracking=True,required=True)
    approver = fields.Char(string='Approver',tracking=True,required=True)

    # address information
    country_id = fields.Many2one(
        'res.country',
        string="Country",
        default=lambda self: self.env.ref('base.af', raise_if_not_found=False),
    )
    # Permanent Address
    province_id = fields.Many2one('res.country.state', string="Province", ondelete='cascade')
    district_id = fields.Many2one(
        "employee.district", string='District', ondelete='restrict', tracking=True,
    )
    permanent_village_id = fields.Many2one(
        'employee.village',
        string='Village',
        ondelete='restrict',
    )
    permanent_streets = fields.Char(string='Street', tracking=True)
    permanent_home_number = fields.Integer(string='Home No', tracking=True)

    # Current (Temporary) Address
    current_province_id = fields.Many2one('res.country.state', string="Province", ondelete='cascade')
    current_district_id = fields.Many2one(
        "employee.district", string='District', ondelete='restrict', tracking=True,
    )
    current_village_id = fields.Many2one(
        'employee.village',
        string='Village',
        ondelete='restrict',
    )
    current_streets = fields.Char(string='Street', tracking=True)
    current_home_number = fields.Integer(string='Home No', tracking=True)

    stage_sequence = fields.Integer(
        string='Stage Sequence',
        related='stage_id.sequence',
        store=True,
    )
    comment = fields.Text(string="Comment", help="Add comments specific to this applicant",
                          groups="egp_hr_recruitment.group_recruitment_amir,egp_hr_recruitment.group_recruitment_expert")

    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
    ], default="male", tracking=True)
    language_id = fields.Many2one('employee.language.master', string='Language', tracking=True)


    type_of_application = fields.Selection([
        ('online', 'Online'),
        ('offline', 'Offline')
    ], default="offline", string='Type of application')
    written_test_marks = fields.Float(string="Written Test Marks")
    interview_marks = fields.Float(string="Interview Marks")
    total_marks = fields.Float(string="Total Marks", compute="_compute_total_marks", store=True)

    sequence_number = fields.Integer(string="Sequence Number", related='stage_id.sequence')
    sequence_number1 = fields.Integer(string="Sequence Number", related='stage_id.sequence')

    website_published = fields.Boolean(help='Set if the application is published on the website of the company.',
                                       tracking=True, default=0)
    salary_proposed_extra = fields.Char("Proposed Salary Extra",
                                        help="Salary Proposed by the Organisation, extra advantages", tracking=True,
                                        groups="hr_recruitment.group_hr_recruitment_user,egp_hr_recruitment.group_recruitment_amir,egp_hr_recruitment.group_recruitment_expert")

    salary_expected_extra = fields.Char("Expected Salary Extra", help="Salary Expected by Applicant, extra advantages",
                                        tracking=True,
                                        groups="hr_recruitment.group_hr_recruitment_user,egp_hr_recruitment.group_recruitment_amir,egp_hr_recruitment.group_recruitment_expert")
    salary_proposed = fields.Float("Proposed Salary", group_operator="avg", help="Salary Proposed by the Organisation",
                                   tracking=True,
                                   groups="hr_recruitment.group_hr_recruitment_user,egp_hr_recruitment.group_recruitment_amir,egp_hr_recruitment.group_recruitment_expert")
    salary_expected = fields.Float("Expected Salary", group_operator="avg", help="Salary Expected by Applicant",
                                   tracking=True,
                                   groups="hr_recruitment.group_hr_recruitment_user,egp_hr_recruitment.group_recruitment_amir,egp_hr_recruitment.group_recruitment_expert")
    # Job Applied for Information
    job_id = fields.Many2one('hr.job', "Applied Job")
    position_rank_id = fields.Many2one(related='job_id.rank_id', string='Position Rank', store=True,
        readonly=True
    )

    department_province = fields.Many2one(related='job_id.department_id.department_province',
        string='Province', store=True, readonly=True,
    )

    department_district = fields.Many2one(related='job_id.department_id.department_district',
        string='District', store=True, readonly=True,
    )
    position_type = fields.Selection(related='job_id.position_type', string='Position Type', store=True, readonly=True)
    position_code = fields.Char(related='job_id.code', string='Job Code', store=True)
    work_location_id = fields.Many2one(related='job_id.work_location_id', string='Work Location')
    job_department_id = fields.Many2one(related='job_id.department_id', string='Department')
    recruitment_date = fields.Date(string="Recruitment Date", readonly=True)
    court_level = fields.Selection(related='job_id.department_id.court_level', string='Court Level', store=True,
                                   readonly=True)

    # =====================================================
    # EDUCATION INFORMATION
    # =====================================================

    education_province_id = fields.Many2one('res.country.state', string='Province',
                                            ondelete='restrict', domain="[('country_id', '=', education_country)]"
                                            )
    education_degree_id = fields.Many2one('employee.degree', string='Degree')
    education_university_id = fields.Many2one('employee.university', string='University')
    education_society_id = fields.Many2one('employee.society', string='Society')
    education_faculty_id = fields.Many2one('employee.faculty', string='Faculty')
    education_major_id = fields.Many2one('employee.major', string='Major')
    education_duration = fields.Selection(
        [
            ('continued', 'Continued'),
            ('interval_type', 'Interval Type')
        ],
        string='Duration',
        default='continued'
    )

    education_type = fields.Selection(
        [
            ('military_education', 'Military Education'),
            ('islamic_education', 'Islamic Education'),
            ('modern_education', 'Modern Education')
        ],
        string='Education Type',
        default='modern_education'
    )

    education_in_service = fields.Selection([('yes', 'Yes'), ('no', 'No')], string='In-Service', default='no')
    education_start_date = fields.Date(string='Start Date')
    education_end_date = fields.Date(string='End Date')
    education_batch_no = fields.Integer(string='Batch No')

    education_attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_applicant_experience_attachment_rel',
        'applicant_id',
        'attachment_id',
        string='Attachments'
    )

    # =====================================================
    # PREVIOUS EMPLOYMENT / EXPERIENCE INFORMATION
    # =====================================================

    organization_id = fields.Many2one('employee.organization', string="Organization", tracking=True)
    job_position = fields.Char(string='Job', tracking=True)
    department = fields.Char(string='Department', tracking=True)
    grade_id = fields.Many2one('employee.grade', string="Grade", tracking=True)
    step_id = fields.Many2one('employee.step', string="Step", tracking=True)
    experience_type = fields.Selection([
        ('formal', 'Formal'),
        ('service', 'Service'),
    ],
        string='Employment Type',
        required=True,
        default='formal',
        tracking=True
    )

    job_start_date = fields.Date(string='Start Date', tracking=True)
    job_end_date = fields.Date(string='End Date', tracking=True)
    organization_type = fields.Selection([
        ('Civil', 'Civil'),
        ('Military', 'Military'),
        ('NGO', 'NGO'),
        ('international_organization', 'International Organization'),
        ('united_nations', 'United Nations'),
    ],
        string="Organization Type",
        tracking=True
    )
    status_id = fields.Many2one(
        'employee.status',
        string="Status",
        tracking=True,
        required=True
    )

    duration_human_readable = fields.Char(
        string="Service Duration",
        compute="_compute_duration_human_readable",
        store=True,
        tracking=True
    )
    experience_attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_applicant_education_attachment_rel',
        'applicant_id',
        'attachment_id',
        string='Attachments'
    )

    @api.depends('job_start_date', 'job_end_date')
    def _compute_duration_human_readable(self):
        for record in self:
            if record.job_start_date:
                start_date = record.job_start_date
                end_date = record.job_end_date or fields.Date.today()

                years = end_date.year - start_date.year
                months = end_date.month - start_date.month
                days = end_date.day - start_date.day

                if days < 0:
                    months -= 1
                    # Borrow the number of days from the previous month.
                    from calendar import monthrange
                    previous_month = end_date.month - 1 or 12
                    previous_year = end_date.year if end_date.month > 1 else end_date.year - 1
                    days += monthrange(previous_year, previous_month)[1]

                if months < 0:
                    years -= 1
                    months += 12

                record.duration_human_readable = (
                    f"{years} Years, {months} Months, {days} Days"
                )
            else:
                record.duration_human_readable = False


    committee_members = fields.Many2many('hr.employee', string='Committee Members', tracking=True)
    committee_chief = fields.Many2one('hr.employee', string='Committee Chief', tracking=True)

    # hr.applicant relation with committee team
    committee_team_id = fields.Many2one('egp.recruitment.committee', string="Committee Team")

    committee_member_positions = fields.Char(compute="_compute_committee_member_positions", string="Positions")
    email_from = fields.Char("Email", size=128, compute='_compute_partner_phone_email',
                             inverse='_inverse_partner_email', store=True, index='trigram')

    partner_phone = fields.Char("Phone", size=15, store=True, readonly=False, index='btree_not_null')

    whatsapp_sent = fields.Boolean(string="WhatsApp Sent", default=False)

    attachment_ids = fields.Many2many('ir.attachment', string='Attachments', required=True)

    identification_no = fields.Char(
        string="Identification No",
        required=True,
        copy=False,
        index=True,
    )

    education_country = fields.Many2one(
        'res.country',
        string="Education Country",
        default=lambda self: self.env.ref('base.af', raise_if_not_found=False),
    )

    # graduation_year = fields.Char("Graduation Year", store=True, required=True)
    is_document_approved = fields.Boolean(string="Is Document Approved?")

    # job information and Lecturer fields
    previous_job = fields.Char(string="Previous Job")
    current_job = fields.Char(string="Current Job")
    lecturer_level = fields.Many2one('hr.recruitment.degree', string="Lecturer level")
    computer_skill_ids = fields.Many2many(
        'applicant.skill',
        string='Computer Skills'
    )
    lecturer_time = fields.Date(string="Lecturer Start Date")
    lecturer_end_date = fields.Date(string="Lecturer End Date")
    is_currently_lecturer = fields.Boolean(string="Currently Working as Lecturer")

    lecturer_duration_display = fields.Char(
        string="Lecturer Duration",
        compute='_compute_lecturer_duration',
        store=True
    )

    @api.constrains('partner_phone')
    def _check_partner_phone(self):
        for record in self:
            if record.partner_phone:
                phone = record.partner_phone.strip()

                if not re.fullmatch(r'[0-9]{1,13}', phone):
                    raise ValidationError(
                        _("Phone number must contain only digits and cannot exceed 13 numbers.")
                    )

    @api.onchange('identification_no')
    def _onchange_identification_no(self):
        for record in self:
            if record.identification_no:
                value = record.identification_no.replace('-', '')
                value = ''.join(c for c in value if c.isdigit())
                value = value[:13]

                if len(value) > 8:
                    record.identification_no = f"{value[:4]}-{value[4:8]}-{value[8:]}"
                elif len(value) > 4:
                    record.identification_no = f"{value[:4]}-{value[4:]}"
                else:
                    record.identification_no = value

    @api.constrains('identification_no', 'job_id')
    def _check_unique_identification_no_per_job(self):
        for record in self:
            if record.identification_no and record.job_id:
                # Check if another applicant with same Id Card No exists for this job
                existing = self.search([
                    ('identification_no', '=', record.identification_no),
                    ('job_id', '=', record.job_id.id),
                    ('id', '!=', record.id)  # Exclude current record when editing
                ])
                if existing:
                    raise ValidationError(_(
                        'An application with Tazkira Number %s already exists for this position.\n'
                        'Duplicate applications are not allowed.' % record.identification_no
                    ))

    @api.depends('lecturer_time', 'lecturer_end_date', 'is_currently_lecturer')
    def _compute_lecturer_duration(self):
        for record in self:

            if not record.lecturer_time:
                record.lecturer_duration_display = ''
                continue

            if record.is_currently_lecturer:
                end_date = fields.Date.today()
                is_present = True
            else:
                if not record.lecturer_end_date:
                    record.lecturer_duration_display = ''
                    continue
                end_date = record.lecturer_end_date
                is_present = False

            if record.lecturer_time > end_date:
                record.lecturer_duration_display = 'Invalid dates (Start after End)'
                continue

            delta = relativedelta(end_date, record.lecturer_time)

            parts = []
            if delta.years:
                parts.append(f"{delta.years} year{'s' if delta.years != 1 else ''}")
            if delta.months:
                parts.append(f"{delta.months} month{'s' if delta.months != 1 else ''}")
            if delta.days and not delta.years and not delta.months:
                parts.append(f"{delta.days} day{'s' if delta.days != 1 else ''}")

            duration = ' '.join(parts) if parts else 'Less than a day'

            if is_present:
                duration += ' (Present)'

            record.lecturer_duration_display = duration

    @api.constrains('lecturer_time', 'lecturer_end_date', 'is_currently_lecturer')
    def _check_dates(self):
        for rec in self:
            if rec.lecturer_time and rec.lecturer_end_date and not rec.is_currently_lecturer:
                if rec.lecturer_time > rec.lecturer_end_date:
                    raise ValidationError("Start Date cannot be after End Date.")

    # method to get current date
    def get_current_date(self):
        return datetime.now().strftime('%Y-%m-%d')

    def get_current_datetime(self):
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def get_current_year(self):
        return datetime.now().year

    def get_age(self):
        if self.date_of_birth:
            today = datetime.now().date()
            age = today.year - self.date_of_birth.year
            if today.month < self.date_of_birth.month or (
                    today.month == self.date_of_birth.month and today.day < self.date_of_birth.day):
                age -= 1
            return age
        return 0

    age_display = fields.Char(string='Age', compute='_compute_age_display', store=False)

    age_display = fields.Char(
        string='Age',
        compute='_compute_age_display',
        store=False
    )

    @api.depends('date_of_birth')
    def _compute_age_display(self):
        today = datetime.now().date()

        for record in self:
            if record.date_of_birth:
                age = today.year - record.date_of_birth.year

                if (
                        today.month < record.date_of_birth.month
                        or (
                        today.month == record.date_of_birth.month
                        and today.day < record.date_of_birth.day
                )
                ):
                    age -= 1

                record.age_display = (
                    f"{age} year{'s' if age != 1 else ''}"
                )
            else:
                record.age_display = False

    # ---------------------------------------------------------
    # IMMEDIATE VALIDATION WHEN SELECTING DATE OF BIRTH
    # ---------------------------------------------------------

    @api.onchange('date_of_birth')
    def _onchange_date_of_birth(self):
        if self.date_of_birth:
            today = datetime.now().date()

            age = today.year - self.date_of_birth.year

            if (
                    today.month < self.date_of_birth.month
                    or (
                    today.month == self.date_of_birth.month
                    and today.day < self.date_of_birth.day
            )
            ):
                age -= 1

            if age < 18:
                raise ValidationError(_(
                    "Invalid Date of Birth!\n\n"
                    "The employee must be at least 18 years old.\n"
                    "The calculated age is %s years."
                ) % age)

    # ---------------------------------------------------------
    # SERVER-SIDE VALIDATION BEFORE SAVING
    # ---------------------------------------------------------

    @api.constrains('date_of_birth')
    def _check_minimum_age(self):
        today = datetime.now().date()

        for record in self:
            if record.date_of_birth:
                age = today.year - record.date_of_birth.year

                if (
                        today.month < record.date_of_birth.month
                        or (
                        today.month == record.date_of_birth.month
                        and today.day < record.date_of_birth.day
                )
                ):
                    age -= 1

                if age < 18:
                    raise ValidationError(_(
                        "Invalid Date of Birth!\n\n"
                        "The employee must be at least 18 years old.\n"
                        "The calculated age is %s years."
                    ) % age)

    def action_send_stage_notification(self):
        for rec in self:

            if not rec.email_from:
                raise UserError("Applicant email is missing!")

            stage_seq = rec.stage_id.sequence

            # AFTER SHORT LIST → SEND WRITTEN TEST
            if stage_seq == 1:
                template = self.env.ref('egp_hr_recruitment.email_template_written_test')

            #  AFTER WRITTEN TEST → SEND INTERVIEW
            elif stage_seq == 2:
                template = self.env.ref('egp_hr_recruitment.email_template_interview')

            else:
                raise UserError("Only allowed for Short List and Written Test stages!")

            #  SEND EMAIL
            template.with_context(force_send=True).send_mail(rec.id, force_send=True)

            #  SEND WHATSAPP (OPEN URL)
            return rec._send_whatsapp_message()

        return True

    def _send_whatsapp_message(self):
        self.ensure_one()

        if not self.partner_phone:
            raise UserError(_("Phone number is missing!"))

        message = f"""
    Dear {self.partner_name},

    You are selected for next stage.

    Stage: {self.stage_id.name}
    Job: {self.job_id.name}
    Location: {self.work_location_id.name}

    Regards,
    {self.company_id.name}
    """

        #  ENCODE MESSAGE (IMPORTANT FIX)
        encoded_msg = urllib.parse.quote(message)

        phone = self.partner_phone.replace('+', '').replace(' ', '')

        url = f"https://wa.me/{phone}?text={encoded_msg}"

        #  LOG MESSAGE
        self.message_post(body=f"WhatsApp Message:<br/>{message}")
        self.whatsapp_sent = True

        # ✅ OPEN WHATSAPP IN BROWSER
        return {
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'new',
        }

    # automatic send email into applicant
    def write(self, vals):
        vals = dict(vals)

        # Check whether the recruitment stage is changing
        if 'stage_id' in vals:
            new_stage = self.env['hr.recruitment.stage'].browse(vals['stage_id'])

            # When the applicant reaches the Hired stage (sequence 4),
            # automatically set the recruitment date.
            if new_stage.exists() and new_stage.sequence == 4:
                for rec in self:
                    if not rec.recruitment_date:
                        rec_vals = dict(vals)
                        rec_vals['recruitment_date'] = fields.Date.context_today(rec)
                        super(HrApplicant, rec).write(rec_vals)

                # Send stage-related emails after updating the records.
                for rec in self:
                    if rec.stage_id.sequence == 1:
                        template = self.env.ref(
                            'egp_hr_recruitment.email_template_written_test',
                            raise_if_not_found=False
                        )
                    elif rec.stage_id.sequence == 2:
                        template = self.env.ref(
                            'egp_hr_recruitment.email_template_interview',
                            raise_if_not_found=False
                        )
                    else:
                        template = False

                    if template and rec.email_from:
                        template.send_mail(rec.id, force_send=True)

                return True

        # Normal write operation for all other stage changes or field updates
        result = super().write(vals)

        # Send emails when the stage changes
        if 'stage_id' in vals:
            for rec in self:
                if rec.stage_id.sequence == 1:
                    template = self.env.ref(
                        'egp_hr_recruitment.email_template_written_test',
                        raise_if_not_found=False
                    )
                elif rec.stage_id.sequence == 2:
                    template = self.env.ref(
                        'egp_hr_recruitment.email_template_interview',
                        raise_if_not_found=False
                    )
                else:
                    template = False

                if template and rec.email_from:
                    template.send_mail(rec.id, force_send=True)

        return result

    def action_set_status_short_list(self):
        self.set_stage_by_sequence(1)

    def action_set_status_written_test(self):
        self.set_stage_by_sequence(2)

    def action_set_status_interview(self):
        for record in self:
            # Check if written_test_marks is filled
            if record.written_test_marks == 0.00:
                raise UserError(_("Please enter the written test marks before moving to the Interview stage."))
        self.set_stage_by_sequence(3)


    def action_set_status_hired(self):
        for record in self:
            # Check if written_test_marks is filled
            if record.interview_marks == 0.00:
                raise UserError(_("Please enter the Interview mark before moving to the Hired stage."))

            if record.job_id:
                record.job_id.write({
                    'no_of_hired_employee': record.job_id.no_of_hired_employee + 1
                })
        self.set_stage_by_sequence(4)

    def action_move_to_next_stage(self):
        for applicant in self:
            # Find the next stage
            current_stage = applicant.stage_id
            next_stage = self.env['hr.recruitment.stage'].search(
                [('sequence', '>', current_stage.sequence)],
                order='sequence asc',
                limit=1
            )
            if next_stage:
                applicant.stage_id = next_stage.id
            else:
                pass

    def action_move_to_previous_stage(self):
        for applicant in self:
            current_stage = applicant.stage_id
            previous_stage = self.env['hr.recruitment.stage'].search(
                [('sequence', '<', current_stage.sequence)],
                order='sequence desc',
                limit=1
            )
            if previous_stage:
                applicant.stage_id = previous_stage.id

    @api.onchange('sequence_number')
    def onchange_sequence_number(self):
        self.sequence_number1 = self.sequence_number;

    @api.depends('written_test_marks', 'interview_marks')
    def _compute_total_marks(self):
        for record in self:
            record.total_marks = record.written_test_marks + record.interview_marks;

    @api.onchange('stage_id')
    def onchange_stage_id(self):
        for record in self:
            if record.sequence_number > 2 and record.written_test_marks == 0.00:
                raise ValidationError("Please Enter the written test marks to go further !!!")

            if record.sequence_number > 3 and record.interview_marks == 0.00:
                raise ValidationError("Please Enter the Interview marks to go further !!!")



    def _get_employee_create_vals(self):
        self.ensure_one()

        # Get standard Odoo employee values first.
        employee_vals = super(HrApplicant, self)._get_employee_create_vals()

        # =====================================================
        # 1. PERSONAL INFORMATION
        # =====================================================

        employee_vals.update({
            # Personal Information
            'name': self.partner_name or self.name,
            'father_name': self.father_name or False,
            'grand_father_name': self.grand_father_name or False,
            # Transfer DOB, not age
            'emp_date_of_birth': self.date_of_birth or False,
            'emp_gender': self.gender or False,
            'identification_no': self.identification_no or False,
            'work_email': self.email_from or False,
            'mobile_phone': self.partner_phone or False,
            'language_id': self.language_id.id if self.language_id else False,
            'recruitment_date': self.recruitment_date or False,

            # P2 Information
            'p2_form_no': self.p2_form_no or False,
            'p2_approval_date': self.p2_approval_date or False,
            'organizer': self.organizer or False,
            'arranger_id': self.arranger_id or False,
            'approver': self.approver or False,

            # Employee Execution Type
            'execution_type': self.execution_type or False,

            # Recruitment and Job Information
            'job_id': self.job_id.id if self.job_id else False,
            'grade_id': self.env['employee.grade'].search([
                ('name', '=', self.job_id.rank_id.name),
                ('position_type', '=', self.position_type),
            ], limit=1).id if self.job_id and self.job_id.rank_id else False,
            'position_type': self.position_type or False,
            'work_location_id': self.work_location_id.id if self.work_location_id else False,
            'department_id': self.job_department_id.id if self.job_department_id else False,
            'court_level': self.court_level or False,
            # Department Location Information
            'job_province': self.department_province.id if self.department_province else False,
            'job_district': self.department_district.id if self.department_district else False,
        })

        # =====================================================
        # 2. PERMANENT ADDRESS
        # =====================================================

        employee_vals.update({
            'country_id': self.country_id.id or False,
            'permanent_province_id': self.province_id.id or False,
            'permanent_district_id': self.district_id.id or False,
            'permanent_village_id': self.permanent_village_id.id or False,
            'permanent_street': self.permanent_streets or False,
            'permanent_home_number': self.permanent_home_number or False,
        })

        # =====================================================
        # 3. CURRENT / TEMPORARY ADDRESS
        # =====================================================

        employee_vals.update({
            'current_province_id': self.current_province_id.id or False,
            'current_district_id': self.current_district_id.id or False,
            'current_village_id': self.current_village_id.id or False,
            'private_streets': self.current_streets or False,
            'current_home_number': self.current_home_number or False,
        })

        # =====================================================
        # 4. EDUCATION INFORMATION
        # =====================================================

        education_has_data = any([
            self.education_province_id,
            self.education_degree_id,
            self.education_university_id,
            self.education_society_id,
            self.education_faculty_id,
            self.education_major_id,
            self.education_start_date,
            self.education_end_date,
            self.education_batch_no,
            self.education_attachment_ids,
        ])

        if education_has_data:

            education_type = self.education_type or 'modern_education'

            education_vals = {
                'country_id': self.education_country.id or False,
                'province_id': self.education_province_id.id or False,
                'degree_id': self.education_degree_id.id or False,
                'university_id': self.education_university_id.id or False,
                'society_id': self.education_society_id.id or False,
                'faculty_id': self.education_faculty_id.id or False,
                'major_id': self.education_major_id.id or False,
                'education_duration': self.education_duration or 'continued',
                'education_type': education_type,
                'in_service': self.education_in_service or 'no',
                'education_start_date': self.education_start_date or False,
                'education_end_date': self.education_end_date or False,
                'batch_no': self.education_batch_no or False,
                # Education attachments
                'attachments': [
                    Command.set(self.education_attachment_ids.ids)
                ],
            }

            education_field_map = {
                'modern_education': 'modern_education_ids',
                'islamic_education': 'islamic_education_ids',
                'military_education': 'military_education_ids',
            }

            education_field = education_field_map.get(education_type)

            if education_field:
                employee_vals[education_field] = [
                    Command.create(education_vals)
                ]

        # =====================================================
        # 5. EXPERIENCE INFORMATION
        # =====================================================

        experience_has_data = any([
            self.organization_id,
            self.job_position,
            self.department,
            self.grade_id,
            self.step_id,
            self.job_start_date,
            self.job_end_date,
            self.organization_type,
            self.experience_attachment_ids,
        ])

        if experience_has_data:

            experience_type = self.experience_type or 'formal'

            # Applicant department is Char, while employee.experience
            # department is a Many2one field.
            experience_department_id = False

            if self.department:
                department_record = self.env[
                    'employee.experience.department'
                ].search([
                    ('name', '=', self.department.strip())
                ], limit=1)

                if not department_record:
                    department_record = self.env[
                        'employee.experience.department'
                    ].create({
                        'name': self.department.strip()
                    })

                experience_department_id = department_record.id

            experience_vals = {
                'organization_id': self.organization_id.id or False,
                'position_title': self.job_position or False,
                'department': experience_department_id or False,
                'grade_id': self.grade_id.id or False,
                'step_id': self.step_id.id or False,
                'experience_type': experience_type,
                'organization_type': self.organization_type or False,
                'job_start_date': self.job_start_date or False,
                'job_end_date': self.job_end_date or False,
                'country_id': self.country_id.id or False,
                'province_id': self.province_id.id or False,
                'status_id': self.status_id.id if self.status_id else False,
                'district': self.district_id.id or False,

                # Experience attachments
                'attachments': [
                    Command.set(self.experience_attachment_ids.ids)
                ],

                # status_id intentionally omitted.
            }

            experience_field_map = {
                'formal': 'formal_experience_ids',
                'service': 'service_experience_ids',
            }

            experience_field = experience_field_map.get(experience_type)

            if experience_field:
                employee_vals[experience_field] = [
                    Command.create(experience_vals)
                ]

        return employee_vals

    def get_province_name(self):
        """Return the name of the province if set; otherwise, return an empty string."""
        for rec in self:
            return rec.province.name if rec.province else ""


    @api.depends('committee_members')
    def _compute_committee_member_positions(self):
        for record in self:
            record.committee_member_positions = ', '.join(record.committee_members.mapped('job_id.name'))

    @api.constrains('email_from')
    def _check_email_from(self):
        # Define a regex pattern for validating email addresses
        email_pattern = r'^[\w\.-]+@[a-zA-Z\d-]+\.[a-zA-Z]{2,}$'

        for applicant in self:
            # Check if email is empty or does not match the pattern
            if not applicant.email_from:
                raise ValidationError(_("Email cannot be empty. Please enter a valid email address."))
            elif not re.match(email_pattern, applicant.email_from):
                raise ValidationError(
                    _("The email '%s' is not valid. Please enter a valid email address.") % applicant.email_from)

    def set_stage_by_sequence(self, sequence):
        """Set the stage based on the sequence number."""
        stage = self.env['hr.recruitment.stage'].search([('sequence', '=', sequence)], limit=1)
        if stage:
            self.stage_id = stage.id
        else:
            raise ValidationError(f"No stage found with sequence {sequence}")
