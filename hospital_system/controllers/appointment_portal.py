from odoo import fields, http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request


class AppointmentPortal(http.Controller):

    def _patient(self):
        """The patient record of the logged-in user (never taken from the URL)."""
        return request.env['hospital_system.patient'].sudo().search(
            [('partner_id', '=', request.env.user.partner_id.id)], limit=1)

    def _page(self, patient, doctor_id=None, date=None, error=None, booked=None):
        env = request.env
        doctors = env['hospital_system.doctor'].sudo().search([])
        appointments = env['hospital_system.appointment'].sudo().search(
            [('patient_id', '=', patient.id)]) if patient else []
        doctor = doctors.filtered(lambda d: str(d.id) == str(doctor_id))
        try:
            day = fields.Date.to_date(date) if date else None
        except ValueError:
            day = None
        slots = []
        if patient and doctor and day:
            record = env['hospital_system.appointment'].sudo().new(
                {'doctor_id': doctor.id, 'appointment_date': day})
            slots = [(s._origin.id, s.name)
                     for s in record.available_slot_ids.sorted('hour')]
        times = {
            a.id: fields.Datetime.context_timestamp(
                a.with_context(tz=env.company.sudo().partner_id.tz or 'Africa/Cairo'),
                a.start).strftime('%Y-%m-%d %H:%M')
            for a in appointments}
        return request.render('hospital_system.portal_my_appointments', {
            'page_name': 'appointments',
            'patient': patient,
            'appointments': appointments,
            'times': times,
            'doctors': doctors,
            'doctor': doctor,
            'date': day,
            'slots': slots,
            'error': error,
            'booked': booked,
        })

    @http.route('/my/appointments', type='http', auth='user', website=True,
                methods=['GET'])
    def my_appointments(self, doctor_id=None, date=None, booked=None, **kwargs):
        return self._page(self._patient(), doctor_id, date, booked=booked)

    @http.route('/my/appointments/book', type='http', auth='user', website=True,
                methods=['POST'])
    def book(self, doctor_id=None, date=None, slot_id=None, reason=None, **kwargs):
        patient = self._patient()
        if not patient:
            return request.redirect('/my/appointments')
        try:
            doctor = request.env['hospital_system.doctor'].sudo().browse(int(doctor_id))
            with request.env.cr.savepoint():
                if not doctor.exists() or not doctor.active:
                    raise UserError('Choose a doctor.')
                request.env['hospital_system.appointment'].sudo().create({
                    'patient_id': patient.id,
                    'doctor_id': doctor.id,
                    'appointment_date': fields.Date.to_date(date),
                    'slot_id': int(slot_id),
                    'reason': reason,
                })
        except (UserError, ValidationError) as error:
            return self._page(patient, doctor_id, date, error=str(error))
        except (TypeError, ValueError):
            return self._page(patient, doctor_id, date,
                              error='Choose a doctor, a date and a time.')
        return request.redirect('/my/appointments?booked=1')
