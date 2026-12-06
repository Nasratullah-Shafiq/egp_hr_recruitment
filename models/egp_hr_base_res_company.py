from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    # company's description
    about = fields.Html(string='About the Company', help='A detailed description of the company.')

    organization_type = fields.Selection([
        ('Civil', 'Civil'),
        ('Military', 'Military'),
        ('NGO', 'NGO'),
        ('international_organization', 'International Organization'),
        ('united_nations', 'United Nations'),
    ], string='Organization Type')

