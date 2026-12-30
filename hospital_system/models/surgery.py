from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
from datetime import timedelta


class Surgery(models.Model):
    _name = 'hospital_system.surgery'
    _description = 'Hospital Surgery'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Main Fields
    surgery_name = fields.Char(
        string='Surgery Name',
        required=True,
        index=True,
        tracking=True
    )

    patient_id = fields.Many2one(
        'hospital_system.patient',
        string='Patient',
        required=True
    )

    surgeon_id = fields.Many2one(
        'hospital_system.doctor',
        string='Surgeon',
        required=True
    )

    nurse_id = fields.Many2one(
        'res.users',
        string='Nurse',
        domain=[('is_nurse', '=', True)]
    )

    # Surgery Information
    description = fields.Text(
        string='Description',
        tracking=True
    )

    surgery_type = fields.Selection([
        ('general', 'General Surgery'),
        ('cardiac', 'Cardiac Surgery'),
        ('neurosurgery', 'Neurosurgery'),
        ('orthopedic', 'Orthopedic Surgery'),
        ('plastic', 'Plastic Surgery'),
        ('ophthalmic', 'Ophthalmic Surgery'),
        ('ent', 'ENT Surgery'),
        ('gynecological', 'Gynecological Surgery'),
        ('urological', 'Urological Surgery'),
        ('vascular', 'Vascular Surgery'),
    ], string='Surgery Type', required=True, tracking=True)

    # Scheduling Information

    start_datetime = fields.Datetime(
        string='Start Date Time',
        required=True,
        tracking=True
    )

    surgery_date = fields.Date(
        string='Surgery Date',
        compute='_compute_surgery_date',
        store=True,
        tracking=True
    )

    start_time = fields.Float(
        string='Start Time',
        compute='_compute_start_time',
        store=True
    )

    duration = fields.Integer(
        string='Duration (Minutes)',
        required=True,
        tracking=True
    )

    end_datetime = fields.Datetime(
        string='Expected End Time',
        compute='_compute_end_datetime',
        store=True
    )

    # Status Information
    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='scheduled',
       required=True, tracking=True)

    cancellation_reason = fields.Text(
        string='Cancellation Reason'
    )

    notes = fields.Text(
        string='Notes',
        tracking=True
    )

    reminder_sent = fields.Boolean(
        string='Reminder Sent',
        default=False,
        copy=False
    )

    # Compute Methods

    @api.depends('start_datetime')
    def _compute_surgery_date(self):
        for rec in self:
            if rec.start_datetime:
                local_datetime = fields.Datetime.context_timestamp(
                    rec, rec.start_datetime
                )
                rec.surgery_date = local_datetime.date()
            else:
                rec.surgery_date = False

    @api.depends('start_datetime')
    def _compute_start_time(self):
        for rec in self:
            if rec.start_datetime:
                local_datetime = fields.Datetime.context_timestamp(
                    rec, rec.start_datetime
                )
                rec.start_time = (
                    local_datetime.hour
                    + local_datetime.minute / 60.0
                )
            else:
                rec.start_time = 0.0

    @api.depends('start_datetime', 'duration')
    def _compute_end_datetime(self):
        for rec in self:
            if rec.start_datetime and rec.duration:
                rec.end_datetime = (
                    rec.start_datetime
                    + timedelta(minutes=rec.duration)
                )
            else:
                rec.end_datetime = False

    # Action Methods

    def action_start(self):
        now = fields.Datetime.now()

        for rec in self:
            if rec.status != 'scheduled':
                raise UserError(
                    'Only scheduled surgeries can be started!'
                )

            if rec.start_datetime > now:
                raise UserError(
                    'You cannot start this surgery before its scheduled time!'
                )

            rec.status = 'in_progress'

    def action_complete(self):
        for rec in self:
            if rec.end_datetime > fields.Datetime.now():
                raise UserError(
                    'Surgery time has not finished yet!'
                )

            rec.status = 'completed'

    def action_cancel(self):
        for rec in self:
            if rec.status in ('completed', 'cancelled'):
                raise UserError(
                    'Completed or cancelled surgeries cannot be cancelled!'
                )

            if not rec.cancellation_reason:
                raise UserError(
                    'Please enter the cancellation reason first.'
                )

            rec.status = 'cancelled'

    def action_reschedule(self):
        for rec in self:
            if rec.status == 'completed':
                raise UserError(
                    'Completed surgeries cannot be rescheduled!'
                )

            rec.write({
                'status': 'scheduled',
                'cancellation_reason': False,
            })

    # Constraints

    @api.constrains('surgery_date')
    def _check_surgery_date(self):
        for rec in self:
            if rec.surgery_date and rec.surgery_date < fields.Date.today():
                raise ValidationError(
                    'Surgery date cannot be in the past!'
                )

    @api.constrains('duration')
    def _check_duration(self):
        for rec in self:
            if rec.duration <= 0:
                raise ValidationError(
                    'Duration must be greater than 0 minutes!'
                )

    @api.constrains('status', 'cancellation_reason')
    def _cancellation_reason(self):
        for rec in self:
            if rec.status == 'cancelled' and not rec.cancellation_reason:
                raise ValidationError(
                    'Please enter the cancellation reason first.'
                )

    # Doctor Availability

    @api.constrains(
        'surgeon_id',
        'start_datetime',
        'duration',
        'status'
    )
    def _check_doctor_availability(self):
        for rec in self:

            if not rec.surgeon_id or not rec.start_datetime:
                continue

            if rec.status == 'cancelled':
                continue

            overlapping_surgeries = self.search([
                ('id', '!=', rec.id),
                ('surgeon_id', '=', rec.surgeon_id.id),
                ('status', '!=', 'cancelled'),
                ('start_datetime', '<', rec.end_datetime),
                ('end_datetime', '>', rec.start_datetime),
            ])

            if overlapping_surgeries:
                raise ValidationError(
                    'This surgeon is already assigned to another surgery '
                    'during this time!'
                )
        # Doctor Appointment Availability

    @api.constrains(
        'surgeon_id',
        'start_datetime',
        'duration',
        'status'
    )
    def _check_doctor_appointment_availability(self):
        for rec in self:

            if not rec.surgeon_id or not rec.start_datetime or not rec.end_datetime:
                continue

            if rec.status == 'cancelled':
                continue

            overlapping_appointments = self.env[
                'hospital_system.appointment'
            ].search([
                ('doctor_id', '=', rec.surgeon_id.id),
                ('state', 'not in', ['cancelled', 'done']),
                ('start', '<', rec.end_datetime),
                ('end', '>', rec.start_datetime),
            ])

            if overlapping_appointments:
                raise ValidationError(
                    'This surgeon already has an appointment '
                    'during this surgery time!'
                )
    # Patient Availability

    @api.constrains(
        'patient_id',
        'start_datetime',
        'duration',
        'status'
    )
    def _check_patient_availability(self):
        for rec in self:

            if not rec.patient_id or not rec.start_datetime:
                continue

            if rec.status == 'cancelled':
                continue

            overlapping_surgeries = self.search([
                ('id', '!=', rec.id),
                ('patient_id', '=', rec.patient_id.id),
                ('status', '!=', 'cancelled'),
                ('start_datetime', '<', rec.end_datetime),
                ('end_datetime', '>', rec.start_datetime),
            ])

            if overlapping_surgeries:
                raise ValidationError(
                    'This patient is already assigned to another surgery '
                    'during this time!'
                )

    # Cron Job: Surgery Reminders
    @api.model
    def _cron_send_surgery_reminders(self):

     tomorrow = fields.Date.today() + timedelta(days=1)

     surgeries = self.search([
        ('status', '=', 'scheduled'),
        ('surgery_date', '=', tomorrow),
        ('reminder_sent', '=', False),
    ])

     patient_template = self.env.ref(
        'hospital_system.patient_surgery_email_template',
        raise_if_not_found=False
    )

     doctor_template = self.env.ref(
        'hospital_system.doctor_surgery_email_template',
        raise_if_not_found=False
    )

     for surgery in surgeries:

        email_sent = False

        if patient_template and surgery.patient_id.email:
            patient_template.send_mail(
                surgery.id,
                force_send=True
            )
            email_sent = True

        if doctor_template and surgery.surgeon_id.email:
            doctor_template.send_mail(
                surgery.id,
                force_send=True
            )
            email_sent = True

        if email_sent:
            surgery.reminder_sent = True

    # wizard surgery details
    def action_open_details_wizard(self):
     self.ensure_one()

     return {
        'type': 'ir.actions.act_window',
        'name': 'Surgery Details',
        'res_model': 'hospital_system.surgery.details.wizard',
        'view_mode': 'form',
        'target': 'new',
        'context': {
            'active_id': self.id,
            'active_model': 'hospital_system.surgery',
        },
    }