
from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, timedelta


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
        string='Surgeon'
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
    surgery_date = fields.Date(
        string='Surgery Date',
        required=True,
        tracking=True
    )

    start_time = fields.Float(
        string='Start Time',
        required=True,
        tracking=True
    )

    duration = fields.Integer(
        string='Duration (Minutes)',
        required=True,
        tracking=True
    )

    start_datetime = fields.Datetime(
        string='Start Date Time',
        compute='_compute_start_datetime',
        store=True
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
    ], string='Status', default='scheduled', required=True, tracking=True)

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

    # Compute Methods
    @api.depends('surgery_date', 'start_time')
    def _compute_start_datetime(self):
        for rec in self:

            if rec.surgery_date and rec.start_time is not False:

                rec.start_datetime = datetime.combine(
                    rec.surgery_date,
                    datetime.min.time()
                ) + timedelta(hours=rec.start_time)

            else:
                rec.start_datetime = False

    @api.depends('surgery_date', 'start_time', 'duration')
    def _compute_end_datetime(self):
        for rec in self:

            if (
                rec.surgery_date
                and rec.duration
                and rec.start_time is not False
            ):

                start_datetime = datetime.combine(
                    rec.surgery_date,
                    datetime.min.time()
                ) + timedelta(hours=rec.start_time)

                rec.end_datetime = start_datetime + timedelta(
                    minutes=rec.duration
                )

            else:
                rec.end_datetime = False

    # Constraints
    @api.constrains('surgery_date')
    def _check_surgery_date(self):
        for rec in self:

            if rec.surgery_date and rec.surgery_date < fields.Date.today():
                raise ValidationError(
                    'Surgery date cannot be in the past!'
                )

    @api.constrains('start_time')
    def _check_start_time(self):
        for rec in self:

            if rec.start_time <= 0 or rec.start_time >= 24:
                raise ValidationError(
                    'Start time must be greater than 0 and less than 24!'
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
        'surgery_date',
        'start_time',
        'duration',
        'status'
    )
    def _check_doctor_availability(self):
        for rec in self:

            if not rec.surgeon_id or rec.status == 'cancelled':
                continue

            overlapping_surgeries = self.search([
                ('id', '!=', rec.id),
                ('surgeon_id', '=', rec.surgeon_id.id),
                ('surgery_date', '=', rec.surgery_date),
                ('status', '!=', 'cancelled'),
            ])

            new_start = rec.start_time
            new_end = new_start + (rec.duration / 60)

            for surgery in overlapping_surgeries:

                existing_start = surgery.start_time
                existing_end = existing_start + (surgery.duration / 60)

                if new_start < existing_end and new_end > existing_start:
                    raise ValidationError(
                        'This surgeon is already assigned to another surgery '
                        'during this time!'
                    )

    # Patient Availability
    @api.constrains(
        'patient_id',
        'surgery_date',
        'start_time',
        'duration',
        'status'
    )
    def _check_patient_availability(self):
        for rec in self:

            if not rec.patient_id or rec.status == 'cancelled':
                continue

            overlapping_surgeries = self.search([
                ('id', '!=', rec.id),
                ('patient_id', '=', rec.patient_id.id),
                ('surgery_date', '=', rec.surgery_date),
                ('status', '!=', 'cancelled'),
            ])

            new_start = rec.start_time
            new_end = new_start + (rec.duration / 60)

            for surgery in overlapping_surgeries:

                existing_start = surgery.start_time
                existing_end = existing_start + (surgery.duration / 60)

                if new_start < existing_end and new_end > existing_start:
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

        template = self.env.ref(
            'hospital_system.patient_surgery_email_template'
        )

        for surgery in surgeries:

            if surgery.patient_id.email:
                template.send_mail(
                    surgery.id,
                    force_send=True
                )

                surgery.reminder_sent = True
    