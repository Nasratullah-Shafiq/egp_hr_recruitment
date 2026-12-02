# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request

from odoo.addons.website_hr_recruitment.controllers.main import WebsiteHrRecruitment
from odoo.addons.auth_signup.controllers.main import AuthSignupHome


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


class CustomHrRecruitment(WebsiteHrRecruitment):

    @http.route(
        ['/jobs/apply/<model("hr.job"):job>'],
        type='http',
        auth='public',
        website=True
    )
    def jobs_apply(self, job, **kwargs):

        response = super(
            CustomHrRecruitment,
            self
        ).jobs_apply(job, **kwargs)

        if hasattr(response, 'qcontext'):
            response.qcontext.update({
                'countries': request.env['res.country'].sudo().search([]),

                # Keep this for lecturer_level if it uses hr.recruitment.degree.
                'degrees': request.env[
                    'hr.recruitment.degree'
                ].sudo().search([]),

                # Education degree uses employee.degree.
                'education_degrees': request.env[
                    'employee.degree'
                ].sudo().search([]),
            })

        return response


class PortalDependentDropdowns(http.Controller):

    @http.route(
        ['/get_provinces'],
        type='json',
        auth='public',
        methods=['POST'],
        website=True
    )
    def get_provinces(self, country_id):

        provinces = request.env['res.country.state'].sudo().search_read(
            [('country_id', '=', int(country_id))],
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

        districts = request.env['employee.district'].sudo().search_read(
            [('province_id', '=', int(province_id))],
            ['id', 'name']
        )

        return districts

# from odoo import http
# from odoo.addons.portal.controllers.portal import CustomerPortal
#
#
# class EgpHrRecruitmentController(http.Controller):
#     @http.route('/hrJob/', auth='public', website=True)
#     def index(self, **km):
#         # return "Hello world"
#         # return template data
#         return http.request.render('egp_hr_recruitment.subjects', {
#             'subjects':
#                 ["Maths", "Programing", "Networking", "Arabic"],
#         })
#
#     # display model data on website
#     #     hrJob = http.request.env['hr.job'].search([('state', 'in', ('position_active'))])
#     #     return http.request.render('hr.job', {
#     #         'courses': hrJob,
#     #     })
#
#     # passing route name with string value
#     @http.route('/job/<name>', auth='public', website=True)
#     def display_route_name(self, name):
#         return '<h1>{}</h1>'.format(name)
#
#     # passing route name with integer value
#     @http.route('/job/id/<int:id>', auth='public', website=True)
#     def display_route_name_integer(self, id):
#         return '<h1>{}</h1>'.format(type(id).__name__)
#
#     # display model data in route
#     @http.route('/academy/<model("hr.job"):course>', auth='public', website=True)
#     def display_job_details(self,course):
#         return http.request.render('egp_hr_recruitment.course_detail', {'course':course})
#
#
# # add class for available vacancies in my account menu
# class EgpHrRecruitmentCustomerPortal(CustomerPortal):
#
#     def _prepare_home_portal_values(self, counters):
#         values = super(EgpHrRecruitmentCustomerPortal, self)._prepare_home_portal_values(counters)
#         vacancies = http.request.env['hr.job'].search_count([])  # Count the available vacancies
#         values.update({
#             'vacancies': vacancies,
#         })
#         return values
#
#
#
