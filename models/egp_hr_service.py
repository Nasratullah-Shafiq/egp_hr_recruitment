from odoo import models, fields, api
from odoo.exceptions import ValidationError


class EmployeeService(models.Model):
    _name = 'employee.service'
    _description = 'Employee Service'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    # -------------------------------------------------
    # Employee Basic Information
    # -------------------------------------------------

    employee_id = fields.Many2one(
        'hr.employee',
        string='Employee',
        required=True,
        tracking=True
    )

    job_id = fields.Many2one(
        'hr.job',
        string='Current Job',
        related='employee_id.job_id',
        store=True,
        readonly=True,
        tracking=True
    )

    department_id = fields.Many2one(
        'hr.department',
        string='Current Department',
        related='employee_id.department_id',
        store=True,
        readonly=True,
        tracking=True
    )

    father_name = fields.Char(
        string='Father Name',
        related='employee_id.father_name',
        store=True,
        readonly=True
    )

    grand_father_name = fields.Char(
        string='Grand Father Name',
        related='employee_id.grand_father_name',
        store=True,
        readonly=True
    )

    # -------------------------------------------------
    # Service Information
    # -------------------------------------------------

    letter_number = fields.Char(
        string='Letter Number',
        tracking=True
    )

    letter_date = fields.Date(
        string='Letter Date',
        tracking=True
    )

    country_id = fields.Many2one(
        'res.country',
        string='Country',
        tracking=True,
        default=lambda self: self.env.ref(
            'base.af',
            raise_if_not_found=False
        ),
        groups='egp_hr.group_employee_officers,egp_hr.group_employee_expert'
    )

    province_id = fields.Many2one(
        'res.country.state',
        string='Province',
        ondelete='restrict',
        domain="[('country_id', '=?', country_id)]",
        tracking=True
    )

    district_id = fields.Many2one(
        'employee.district',
        string='District',
        ondelete='restrict',
        tracking=True,
        domain="[('province_id', '=?', province_id)]"
    )

    court_level = fields.Selection([
        ('مرکز', 'مرکز'),
        ('تمیز مرکزی', 'تمیز مرکزی'),
        ('تمیز زون قندهار', 'تمیز زون قندهار'),
        ('مرافعه', 'مرافعه'),
        ('ابتداییه', 'ابتداییه'),
        ('نظامی', 'نظامی'),
    ],
        default='مرکز',
        string='Court Level',
        tracking=True
    )

    # Service Job and Department
    service_job_id = fields.Many2one(
        'hr.job',
        string='Job',
        tracking=True
    )

    service_department_id = fields.Many2one(
        'hr.department',
        string='Department',
        tracking=True
    )

    job_status = fields.Selection(
        related='employee_id.job_status',
        string='Job Status',
        store=True,
        readonly=True,
        tracking=True
    )

    experience_type = fields.Selection([
        ('formal', 'Formal'),
        ('service', 'Service'),
    ],
        string='Employment Type',
        required=True,
        default='service',
        tracking=True
    )

    position_title = fields.Char(
        string='Position Title',
        tracking=True
    )

    start_date = fields.Date(
        string='Start Date',
        tracking=True
    )

    end_date = fields.Date(
        string='End Date',
        tracking=True
    )

    # -------------------------------------------------
    # Workflow Status
    # -------------------------------------------------

    status = fields.Selection([
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('approved', 'Approved'),
    ],
        string='Status',
        default='draft',
        tracking=True,
        required=True,
        copy=False
    )

    # -------------------------------------------------
    # Attachments and Remarks
    # -------------------------------------------------

    attachment_ids = fields.Many2many(
        'ir.attachment',
        string='Attachments',
        tracking=True
    )

    notes = fields.Text(
        string='Remarks',
        tracking=True
    )

    # -------------------------------------------------
    # Experience Link
    # -------------------------------------------------

    experience_id = fields.Many2one(
        'employee.experience',
        string='Employee Experience',
        readonly=True,
        copy=False,
        tracking=True
    )

    # -------------------------------------------------
    # Service Duration
    # -------------------------------------------------

    duration_days = fields.Integer(
        string='Duration (Days)',
        compute='_compute_duration',
        store=True,
        tracking=True
    )

    # -------------------------------------------------
    # Compute Methods
    # -------------------------------------------------

    @api.depends('start_date', 'end_date')
    def _compute_duration(self):
        for rec in self:
            if rec.start_date and rec.end_date:
                rec.duration_days = (
                    rec.end_date - rec.start_date
                ).days + 1
            else:
                rec.duration_days = 0

    # -------------------------------------------------
    # Constraints
    # -------------------------------------------------

    @api.constrains('start_date', 'end_date')
    def _check_service_dates(self):
        for rec in self:
            if rec.start_date and rec.end_date:
                if rec.end_date < rec.start_date:
                    raise ValidationError(
                        'End Date cannot be earlier than Start Date.'
                    )

    # -------------------------------------------------
    # Workflow: Automatically Move to In Progress
    # -------------------------------------------------

    def write(self, vals):
        result = super().write(vals)

        service_fields = {
            'employee_id',
            'service_job_id',
            'service_department_id',
            'court_level',
            'letter_number',
            'letter_date',
            'country_id',
            'province_id',
            'district_id',
            'position_title',
            'start_date',
            'end_date',
            'attachment_ids',
            'notes',
        }

        if service_fields.intersection(vals):
            for record in self:
                if record.status in ('draft', 'approved'):
                    super(EmployeeService, record).write({
                        'status': 'in_progress'
                    })

        return result

    # -------------------------------------------------
    # Prepare Employee Experience Values
    # -------------------------------------------------

    def _prepare_experience_values(self):
        self.ensure_one()

        employee = self.employee_id

        if not employee:
            raise ValidationError(
                'Please select an employee.'
            )

        if not self.start_date:
            raise ValidationError(
                'Please enter the Service Start Date.'
            )

        if not self.end_date:
            raise ValidationError(
                'Please enter the Service End Date.'
            )

        if not employee.job_status:
            raise ValidationError(
                'The selected employee does not have a Job Status.'
            )

        # Find or create employee status
        status = self.env['employee.status'].search([
            ('name', '=', employee.job_status)
        ], limit=1)

        if not status:
            status = self.env['employee.status'].create({
                'name': employee.job_status
            })

        # Find or create organization
        organization = False

        if employee.company_id:
            organization = self.env['employee.organization'].search([
                ('name', '=', employee.company_id.name)
            ], limit=1)

            if not organization:
                organization = self.env['employee.organization'].create({
                    'name': employee.company_id.name
                })

        return {
            # Experience Type
            'experience_type': 'service',

            # Employee
            'employee_id': employee.id,

            # Organization
            'organization_id': organization.id if organization else False,
            'organization_type': (
                employee.company_id.organization_type
                if employee.company_id else False
            ),

            # Service Job and Department
            'job_id': self.service_job_id.id,
            'department_id': self.service_department_id.id,

            # Court Level
            'court_level': self.court_level,

            # Position
            'position_title': self.position_title,

            # Letter Information
            'letter_number': self.letter_number,
            'letter_date': self.letter_date,

            # Location
            'country_id': self.country_id.id,
            'province_id': self.province_id.id,
            'district': self.district_id.id,

            # Service Dates
            'job_start_date': self.start_date,
            'job_end_date': self.end_date,

            # Status and Remarks
            'status_id': status.id,
            'job_remarks': self.notes,

            # Attachments
            'attachments': [
                (6, 0, self.attachment_ids.ids)
            ],
        }

    # -------------------------------------------------
    # Approve Service and Create Employee Experience
    # -------------------------------------------------

    def action_send_to_employee(self):
        for record in self:

            if record.status == 'approved':
                continue

            experience_vals = record._prepare_experience_values()

            # Update existing experience or create a new one
            if record.experience_id:
                record.experience_id.write(experience_vals)
            else:
                experience = self.env['employee.experience'].create(
                    experience_vals
                )

                record.write({
                    'experience_id': experience.id
                })

            # Change service status to approved
            record.write({
                'status': 'approved'
            })

        return True

    # -------------------------------------------------
    # Set Service Back to Draft
    # -------------------------------------------------

    def action_set_to_draft(self):
        for record in self:
            record.write({
                'status': 'draft'
            })

        return True
