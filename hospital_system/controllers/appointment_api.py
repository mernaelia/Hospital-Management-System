import json

from odoo import fields, http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request
from odoo.tools import consteq


class AppointmentAPI(http.Controller):
    """Server-to-server API (n8n). Auth: Authorization: Bearer <integration key>.

    The key is the system parameter hospital_system.integration_key.
    While the parameter is empty every request is refused.
    """

    def _authorized(self):
        key = request.env['ir.config_parameter'].sudo().get_param(
            'hospital_system.integration_key')
        header = request.httprequest.headers.get('Authorization', '')
        return bool(key) and header.startswith('Bearer ') and consteq(
            header[7:].strip().encode(), key.encode())

    def _error(self, message, status=400):
        return request.make_json_response(
            {'success': False, 'message': message}, status=status)

    def _body(self):
        data = json.loads(request.httprequest.get_data() or b'{}')
        if not isinstance(data, dict):
            raise ValueError('JSON object expected')
        return data

    def _doctor(self, value):
        return request.env['hospital_system.doctor'].sudo().browse(int(value)).exists()

    @http.route('/api/appointments/slots', type='http', auth='public',
                methods=['GET'], csrf=False)
    def slots(self, doctor_id=None, date=None, **kwargs):
        if not self._authorized():
            return self._error('Invalid or missing key', 401)
        try:
            doctor = self._doctor(doctor_id)
            day = fields.Date.to_date(date)
        except (TypeError, ValueError):
            return self._error('doctor_id and date (YYYY-MM-DD) are required')
        if not doctor or not day:
            return self._error('doctor_id and date (YYYY-MM-DD) are required')
        record = request.env['hospital_system.appointment'].sudo().new(
            {'doctor_id': doctor.id, 'appointment_date': day})
        return request.make_json_response({
            'success': True,
            'slots': [{'id': s._origin.id, 'time': s.name}
                      for s in record.available_slot_ids.sorted('hour')],
        })

    @http.route('/api/appointments', type='http', auth='public',
                methods=['POST'], csrf=False)
    def book(self, **kwargs):
        if not self._authorized():
            return self._error('Invalid or missing key', 401)
        try:
            data = self._body()
            doctor = self._doctor(data['doctor_id'])
            patient = request.env['hospital_system.patient'].sudo().browse(
                int(data['patient_id'])).exists()
            slot = request.env['hospital_system.time.slot'].sudo().browse(
                int(data['slot_id'])).exists()
            day = fields.Date.to_date(data['date'])
        except (KeyError, TypeError, ValueError):
            return self._error('patient_id, doctor_id, date and slot_id are required')
        if not (doctor and patient and slot and day):
            return self._error('Unknown patient, doctor, date or slot', 404)
        try:
            # savepoint: a refused booking must not leave a half-created record
            with request.env.cr.savepoint():
                appointment = request.env['hospital_system.appointment'].sudo().create({
                    'patient_id': patient.id,
                    'doctor_id': doctor.id,
                    'appointment_date': day,
                    'slot_id': slot.id,
                    'reason': data.get('reason'),
                })
        except (UserError, ValidationError) as error:
            return self._error(str(error), 409)
        return request.make_json_response(
            {'success': True, 'id': appointment.id, 'reference': appointment.name},
            status=201)

    @http.route('/api/calendar/events', type='http', auth='public',
                methods=['GET'], csrf=False)
    def events(self, **kwargs):
        if not self._authorized():
            return self._error('Invalid or missing key', 401)
        return request.make_json_response(
            {'success': True, 'events': self._appointment_events()})

    def _appointment_events(self):
        """Appointments from yesterday on. Drafts are left out; cancelled ones
        are returned only while they still have a Google event to delete."""
        since = fields.Datetime.subtract(fields.Datetime.now(), days=1)
        records = request.env['hospital_system.appointment'].sudo().search([
            ('start', '>=', since),
            '|', ('state', 'in', ('confirmed', 'done')),
            '&', ('state', '=', 'cancelled'), ('google_event_id', '!=', False),
        ], order='start')
        return [{
            'type': 'appointment',
            'id': rec.id,
            'reference': rec.name,
            'title': 'Appointment %s' % rec.name,
            'doctor_id': rec.doctor_id.id,
            'doctor_email': rec.doctor_id.email or rec.doctor_id.user_id.email or False,
            'start': rec.start.isoformat() + 'Z',
            'end': rec.end.isoformat() + 'Z',
            'status': rec.state,
            'google_event_id': rec.google_event_id or False,
            'updated_at': rec.write_date.isoformat() + 'Z',
        } for rec in records]

    @http.route('/api/calendar/events/link', type='http', auth='public',
                methods=['POST'], csrf=False)
    def link(self, **kwargs):
        """Body: {"type": "appointment", "id": 5, "google_event_id": "abc"}.
        Send google_event_id = null after deleting the Google event."""
        if not self._authorized():
            return self._error('Invalid or missing key', 401)
        try:
            data = self._body()
            kind, res_id = data['type'], int(data['id'])
            event_id = data['google_event_id']
        except (KeyError, TypeError, ValueError):
            return self._error('type, id and google_event_id are required')
        if kind != 'appointment':
            return self._error('Unsupported event type')
        record = request.env['hospital_system.appointment'].sudo().browse(res_id).exists()
        if not record:
            return self._error('Event not found', 404)
        record.google_event_id = event_id or False
        return request.make_json_response({'success': True})
