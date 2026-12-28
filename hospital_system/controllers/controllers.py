# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal


class HospitalPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)

        if 'surgery_count' in counters:
            doctor = request.env['hospital_system.doctor'].sudo().search([
                ('user_id', '=', request.env.user.id)
            ], limit=1)

            values['surgery_count'] = 0

            if doctor:
                values['surgery_count'] = request.env[
                    'hospital_system.surgery'
                ].sudo().search_count([
                    ('surgeon_id', '=', doctor.id)
                ])

        return values

    @http.route(['/my/surgeries'],type='http',auth='user',website=True)
    def portal_my_surgeries(self, **kwargs):

        doctor = request.env['hospital_system.doctor'].sudo().search([
            ('user_id', '=', request.env.user.id)
        ], limit=1)

        surgeries = request.env['hospital_system.surgery'].sudo().browse([])

        if doctor:
            surgeries = request.env['hospital_system.surgery'].sudo().search([
                ('surgeon_id', '=', doctor.id)
            ], order='surgery_date desc, start_time desc')

        return request.render(
            'hospital_system.portal_my_surgeries',
            {
                'surgeries': surgeries,
            }
        )