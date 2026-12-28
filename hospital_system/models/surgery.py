from odoo import models, fields, api
from odoo.exceptions import UserError, AccessError, ValidationError
from datetime import datetime, timedelta

class Surgery(models.Model):
    _name = 'hospital_system.surgery'
    _description = 'Hospital Surgery'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Main Fields
    surgery_name = fields.Char(string='Surgery Name', required=True, index=True, tracking=True)

    # patient_id = fields.Many2one(
    #      'hospital_system.patient',
    #      string='Patient',
    #      required=True
    # )

    surgeon_id = fields.Many2one(
         'hospital_system.doctor',
         string='Surgeon',
         required=True
    )

    # room_id = fields.Many2one(
    #      'hospital_system.room',
    #      string='Operating Room',
    #      required=True
    # )

    # Surgery Information
    description = fields.Text(string='Description', tracking=True)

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
    surgery_date = fields.Date(string='Surgery Date', required=True, tracking=True)

    start_time = fields.Float(string='Start Time', required=True, tracking=True)

    duration = fields.Integer(string='Duration (Minutes)', required=True, tracking=True)

    # Status Information
    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='scheduled', required=True, tracking=True)

    cancellation_reason = fields.Text(string='Cancellation Reason')

    notes = fields.Text(string='Notes',tracking=True)

    end_datetime = fields.Datetime(
    string='Expected End Time',
    compute='_compute_end_datetime',
    store=True
    )

    reminder_sent = fields.Boolean(
    string='Reminder Sent',
    default=False,
    copy=False
    )

    # Action methods to change the status of the surgery
    def action_start(self):
        self.write({'status': 'in_progress'})

    def action_complete(self):
        self.write({'status': 'completed'})

    def action_cancel(self):
        for rec in self:
            if not rec.cancellation_reason:
                raise UserError('Please enter the cancellation reason first.')
            rec.status = 'cancelled'

    def action_reschedule(self):
        self.write({'status': 'scheduled', 'cancellation_reason': False})

    # computed field to calculate the end datetime based on surgery_date start_time and duration 
        @api.depends('surgery_date', 'start_time', 'duration')
        def _compute_end_datetime(self):
         for rec in self:
            if rec.surgery_date and rec.duration and rec.start_time is not False:
    
                start_datetime = datetime.combine(
                    rec.surgery_date,
                    datetime.min.time()
                ) + timedelta(hours=rec.start_time)
    
                rec.end_datetime = start_datetime + timedelta(
                    minutes=rec.duration
                )
            else:
                rec.end_datetime = False
    #constraint to ensure that the surgery_date is not in the past
    @api.constrains('surgery_date')
    def _check_surgery_date(self):
     for rec in self:
        if rec.surgery_date and rec.surgery_date < fields.Date.today():
            raise ValidationError(
                'Surgery date cannot be in the past!'
            )
    #constraint to ensure that duration is a positive interger 
    @api.constrains('start_time')
    def _check_start_time(self):
     for rec in self:
        if rec.start_time <= 0 or rec.start_time >= 24:
            raise ValidationError(
                'Start time must be greater than 0 '
            )
    #constraint to ensure that duration is a positive interger 
    @api.constrains('duration')
    def _check_duration(self):
     for rec in self:
        if rec.duration <= 0:
            raise ValidationError(
                'Duration must be greater than 0 minutes'
            )
    # constraint to ensure that cancellation_reason is provided when status is cancelled
    @api.constrains('status', 'cancellation_reason')
    def _cancellation_reason(self):
     for rec in self:
        if rec.status == 'cancelled' and not rec.cancellation_reason:
            raise ValidationError(
                'Please enter the cancellation reason first.'
            )
        
    # cron job to send reminder emails for surgeries scheduled for next day and update the reminder_sent field to True 
    @api.model
    def _cron_send_surgery_reminders(self):
     tomorrow = fields.Date.today() + timedelta(days=1)

     surgeries = self.search([
        ('status', '=', 'scheduled'),
        ('surgery_date', '=', tomorrow),
        ('reminder_sent', '=', False),
     ])

     for surgery in surgeries:
        # Send email here
        pass


    def action_open_details_wizard(self):
        self.ensure_one()

        wizard = self.env['hospital_system.surgery.details.wizard'].create({
            'surgery_name': self.surgery_name,
            'patient_id': self.patient_id.id,
            'doctor_id': self.doctor_id.id,
            'surgery_type': self.surgery_type,
            'surgery_date': self.surgery_date,
            'start_time': self.start_time,
            'duration': self.duration,
            'room_number': self.room_number,
            'status': self.status,
        })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Surgery Details',
            'res_model': 'hospital_system.surgery.details.wizard',
            'view_mode': 'form',
            'res_id': wizard.id,
            'target': 'new',
        }