from odoo import http
from odoo.http import request

from .appointment_api import AppointmentAPI


class PatientAPI(http.Controller):
    @http.route('/api/patient/<int:patient_id>', type='http', auth='public',
                methods=['GET'], csrf=False)
    def get_patient(self, patient_id, **kwargs):
        # reuse the key check and error format of the appointment API
        if not AppointmentAPI._authorized(self):
            return AppointmentAPI._error(self, 'Invalid or missing key', 401)
        patient = request.env['hospital_system.patient'].sudo().browse(
            patient_id).exists()
        if not patient:
            return AppointmentAPI._error(self, 'Patient not found', 404)
        return request.make_json_response({'success': True, 'patient': {
            'id': patient.id,
            'patient_code': patient.patient_code,
            'name': patient.name,
            'phone': patient.phone or False,
            'email': patient.email or False,
            'date_of_birth': str(patient.date_of_birth) if patient.date_of_birth else False,
            'age': patient.age,
            'gender': patient.gender or False,
            'blood_type': patient.blood_type or False,
            'allergies': patient.allergies or False,
            'status': patient.state,
        }})