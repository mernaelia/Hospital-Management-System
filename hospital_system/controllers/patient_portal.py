from odoo import http
from odoo.http import request


class PatientPortal(http.Controller):

    @http.route('/my/patient', type='http', auth='user', website=True)
    def my_patient(self, **kwargs):
        patient = request.env['hospital_system.patient'].sudo().search(
            [('partner_id', '=', request.env.user.partner_id.id)], limit=1)
        return request.render('hospital_system.portal_my_patient', {
            'page_name': 'patient',
            'patient': patient,
        })