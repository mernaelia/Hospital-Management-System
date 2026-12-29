from odoo import http
from odoo.http import request
from odoo.exceptions import AccessDenied


class HospitalAPI(http.Controller):

    @http.route(
        '/api/doctor/surgeries',
        type='http',
        auth='public',
        methods=['GET'],
        csrf=False
    )
    def get_doctor_surgeries(self, **kwargs):

        # 1. Get Token from Header
        auth_header = request.httprequest.headers.get('Authorization')

        if not auth_header or not auth_header.startswith('Bearer '):
            return request.make_json_response({
                'success': False,
                'message': 'Authorization token is required'
            }, status=401)

        token = auth_header.split(' ', 1)[1].strip()

        # 2. Validate Odoo API Key
        try:
            user_id = request.env['res.users.apikeys']._check_credentials(
                scope='rpc',
                key=token
            )
        except AccessDenied:
            return request.make_json_response({
                'success': False,
                'message': 'Invalid API Token'
            }, status=401)

        # 3. Get Odoo User
        user = request.env['res.users'].sudo().browse(user_id).exists()

        if not user:
            return request.make_json_response({
                'success': False,
                'message': 'User not found'
            }, status=401)

        # 4. Find Doctor linked to this User
        doctor = request.env['hospital_system.doctor'].sudo().search([
            ('user_id', '=', user.id)
        ], limit=1)

        if not doctor:
            return request.make_json_response({
                'success': False,
                'message': 'No Doctor profile is linked to this user'
            }, status=403)

        # 5. Get only this Doctor's Surgeries
        surgeries = request.env['hospital_system.surgery'].sudo().search([
            ('surgeon_id', '=', doctor.id)
        ], order='surgery_date asc, start_time asc')

        # 6. Prepare JSON Response
        surgery_data = []

        for surgery in surgeries:
            surgery_data.append({
                'id': surgery.id,
                'surgery_name': surgery.surgery_name,
                'patient': surgery.patient_id.display_name,
                'surgeon': surgery.surgeon_id.name,
                'nurse': surgery.nurse_id.display_name or False,
                'surgery_type': surgery.surgery_type,
                'description': surgery.description,
                'surgery_date': str(surgery.surgery_date),
                'start_time': surgery.start_time,
                'duration': surgery.duration,
                'start_datetime': str(surgery.start_datetime or ''),
                'end_datetime': str(surgery.end_datetime or ''),
                'status': surgery.status,
                'cancellation_reason': surgery.cancellation_reason,
                'notes': surgery.notes,
            })

        return request.make_json_response({
            'success': True,
            'doctor': {
                'id': doctor.id,
                'name': doctor.name,
                'doctor_code': doctor.doctor_code,
            },
            'total_surgeries': len(surgery_data),
            'surgeries': surgery_data
        }, status=200)