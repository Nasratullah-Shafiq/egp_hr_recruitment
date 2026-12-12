from odoo import models, fields


class ResCompany(models.Model):
    _inherit = 'res.company'

    organization_type = fields.Selection([
        ('Civil', 'Civil'),
        ('Military', 'Military'),
        ('NGO', 'NGO'),
        ('international_organization', 'International Organization'),
        ('united_nations', 'United Nations'),
    ], string='Organization Type')