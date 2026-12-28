from odoo import models, fields, api
from odoo.exceptions import ValidationError

class DoctorSchedule(models.Model):
    _name = 'hospital_system.doctor.schedule'
    _description = 'Doctor Weekly Schedule'
    _order = 'day_of_week, start_time'

    doctor_id = fields.Many2one(
        'hospital_system.doctor',
        string='Doctor',
        required=True,
        ondelete='cascade',
        index=True
    )

    day_of_week = fields.Selection([
        ('0', 'Monday'),
        ('1', 'Tuesday'),
        ('2', 'Wednesday'),
        ('3', 'Thursday'),
        ('4', 'Friday'),
        ('5', 'Saturday'),
        ('6', 'Sunday'),
    ], string='Day', required=True)

    start_time = fields.Float(string='Start Time', required=True)
    end_time = fields.Float(string='End Time', required=True)

    @api.constrains('day_of_week', 'start_time', 'end_time', 'doctor_id')
    def _check_schedule_time(self):
        for record in self:

            if record.start_time < 0 or record.start_time >= 24:
                raise ValidationError(
                    'Start time must be between 00:00 and 24:00.'
                )

            if record.end_time <= 0 or record.end_time > 24:
                raise ValidationError(
                    'End time must be after 00:00 and no later than 24:00.'
                )

            if record.start_time >= record.end_time:
                raise ValidationError(
                    'End time must be after start time.'
                )

            overlapping = self.search_count([
                ('id', '!=', record.id),
                ('doctor_id', '=', record.doctor_id.id),
                ('day_of_week', '=', record.day_of_week),
                ('start_time', '<', record.end_time),
                ('end_time', '>', record.start_time),
            ])

            if overlapping:
                raise ValidationError(
                    'This doctor already has an overlapping schedule on this day.'
                )