from datetime import datetime, time, timedelta

import pytz

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class TimeSlot(models.Model):
    _name = 'hospital_system.time.slot'
    _description = 'Appointment Time Slot'
    _order = 'hour'

    name = fields.Char(required=True)
    hour = fields.Float(required=True)

    @api.model
    def _generate_slots(self):
        if not self.search_count([]):
            self.create([
                {'name': '%02d:%02d' % divmod(i * 30, 60), 'hour': i / 2}
                for i in range(48)
            ])


class Appointment(models.Model):
    _name = 'hospital_system.appointment'
    _description = 'Hospital System Appointment'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start desc, id desc'

    name = fields.Char(string='Reference', default='New', readonly=True, copy=False)
    patient_id = fields.Many2one(
        'hospital_system.patient', string='Patient',
        required=True, ondelete='restrict', tracking=True)
    doctor_id = fields.Many2one(
        'hospital_system.doctor', string='Doctor',
        required=True, ondelete='restrict', tracking=True)
    appointment_date = fields.Date(
        string='Date', required=True, default=fields.Date.context_today, tracking=True)
    slot_id = fields.Many2one(
        'hospital_system.time.slot', string='Time', required=True, tracking=True)
    available_slot_ids = fields.Many2many(
        'hospital_system.time.slot', compute='_compute_available_slot_ids')
    start = fields.Datetime(
        string='Start', compute='_compute_start', store=True,
        precompute=True, readonly=True, tracking=True)
    duration = fields.Float(string='Duration (Hours)', default=0.5, required=True)
    end = fields.Datetime(
        string='End', compute='_compute_end', store=True, precompute=True)
    reason = fields.Text(string='Reason for Visit')
    notes = fields.Text(string='Doctor Notes')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', required=True, copy=False, tracking=True)
    invoice_id = fields.Many2one(
        'account.move', string='Invoice', readonly=True, copy=False)
    invoice_state = fields.Selection(related='invoice_id.state', string='Invoice Status')
    google_event_id = fields.Char(string='Google Calendar Event ID', readonly=True, copy=False)

    # ------------------------------------------------------------ availability
    def _to_utc(self, day, hour):
        """Hospital local date + float hour -> UTC datetime."""
        tz = pytz.timezone(self.env.company.partner_id.tz or 'Africa/Cairo')
        local = datetime.combine(day, time.min) + timedelta(minutes=round(hour * 60))
        return tz.localize(local).astimezone(pytz.utc).replace(tzinfo=None)

    def _works_at(self, doctor, day, hour, duration):
        """True if the whole visit is inside the doctor's working hours."""
        return any(
            line.day_of_week == str(day.weekday())
            and line.start_time <= hour
            and hour + duration <= line.end_time + 0.001
            for line in doctor.schedule_ids)

    def _has_surgery(self, record, start, end, field='surgeon_id'):
        """True if the doctor (surgeon_id) or the patient (patient_id) has a surgery then."""
        surgeries = self.env['hospital_system.surgery'].search([
            (field, '=', record.id),
            ('status', '!=', 'cancelled'),
            ('surgery_date', '>=', start.date() - timedelta(days=1)),
            ('surgery_date', '<=', end.date() + timedelta(days=1)),
        ])
        for surgery in surgeries:
            s_start = self._to_utc(surgery.surgery_date, surgery.start_time)
            s_end = s_start + timedelta(minutes=surgery.duration)
            if start < s_end and end > s_start:
                return True
        return False

    @api.depends('doctor_id', 'appointment_date', 'duration')
    def _compute_available_slot_ids(self):
        slots = self.env['hospital_system.time.slot'].search([])
        now = fields.Datetime.now()
        for rec in self:
            free = self.env['hospital_system.time.slot']
            if rec.doctor_id and rec.appointment_date:
                for slot in slots:
                    if not rec._works_at(rec.doctor_id, rec.appointment_date,
                                         slot.hour, rec.duration):
                        continue
                    start = rec._to_utc(rec.appointment_date, slot.hour)
                    end = start + timedelta(hours=rec.duration)
                    booked = self.search_count([
                        ('id', '!=', rec._origin.id),
                        ('doctor_id', '=', rec.doctor_id.id),
                        ('state', '!=', 'cancelled'),
                        ('start', '<', end),
                        ('end', '>', start),
                    ])
                    if (start >= now and not booked
                            and not rec._has_surgery(rec.doctor_id, start, end)):
                        free |= slot
            rec.available_slot_ids = free

    @api.onchange('doctor_id', 'appointment_date', 'duration')
    def _onchange_clear_slot(self):
        if self.slot_id and self.slot_id not in self.available_slot_ids:
            self.slot_id = False

    # ------------------------------------------------------------ computes
    @api.depends('appointment_date', 'slot_id')
    def _compute_start(self):
        for rec in self:
            if rec.appointment_date and rec.slot_id:
                rec.start = rec._to_utc(rec.appointment_date, rec.slot_id.hour)
            else:
                rec.start = False

    @api.depends('start', 'duration')
    def _compute_end(self):
        for rec in self:
            rec.end = rec.start + timedelta(hours=rec.duration) if rec.start else False

    # ------------------------------------------------------------ constraints
    @api.constrains('doctor_id', 'appointment_date', 'slot_id', 'duration')
    def _check_working_hours(self):
        for rec in self:
            if not rec._works_at(rec.doctor_id, rec.appointment_date,
                                 rec.slot_id.hour, rec.duration):
                raise ValidationError('This time is outside the doctor\'s working hours.')

    @api.constrains('doctor_id', 'patient_id', 'appointment_date', 'slot_id',
                    'duration', 'state')
    def _check_conflicts(self):
        for rec in self:
            if rec.duration <= 0:
                raise ValidationError('Duration must be greater than zero.')
            if rec.state == 'cancelled':
                continue
            same_time = [
                ('id', '!=', rec.id),
                ('state', '!=', 'cancelled'),
                ('start', '<', rec.end),
                ('end', '>', rec.start),
            ]
            if self.search_count(same_time + [('doctor_id', '=', rec.doctor_id.id)]):
                raise ValidationError('This doctor is busy at this time.')
            if self.search_count(same_time + [('patient_id', '=', rec.patient_id.id)]):
                raise ValidationError('This patient has another appointment at this time.')
            if rec._has_surgery(rec.doctor_id, rec.start, rec.end):
                raise ValidationError('This doctor has a surgery at this time.')
            if rec._has_surgery(rec.patient_id, rec.start, rec.end, 'patient_id'):
                raise ValidationError('This patient has a surgery at this time.')

    @api.constrains('appointment_date', 'slot_id')
    def _check_start_not_past(self):
        # 5 minutes of grace so that walk-in patients can be booked "now"
        limit = fields.Datetime.now() - timedelta(minutes=5)
        for rec in self:
            if rec.start < limit:
                raise ValidationError(_('You cannot book an appointment in the past.'))

    @api.ondelete(at_uninstall=False)
    def _unlink_except_done_or_invoiced(self):
        if any(rec.state == 'done' or rec.invoice_id for rec in self):
            raise UserError(_('You cannot delete a completed or invoiced appointment.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'hospital_system.appointment') or 'New'
        return super().create(vals_list)

    # ------------------------------------------------------------ actions
    def _change_state(self, allowed, new_state):
        for rec in self:
            if rec.state not in allowed:
                raise UserError(_('This action is not allowed in the current status.'))
        self.write({'state': new_state})

    def action_confirm(self):
        # a draft may have become outdated since it was booked
        self._check_start_not_past()
        self._change_state(('draft',), 'confirmed')

    def action_done(self):
        if any(rec.start > fields.Datetime.now() for rec in self):
            raise UserError(_('You cannot complete an appointment before its start time.'))
        self._change_state(('confirmed',), 'done')

    def action_cancel(self):
        if any(rec.invoice_id and rec.invoice_id.state != 'cancel' for rec in self):
            raise UserError(_('Cancel the invoice before cancelling the appointment.'))
        self._change_state(('draft', 'confirmed'), 'cancelled')

    def action_reset_draft(self):
        self._change_state(('cancelled',), 'draft')

    def action_view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
        }

    def action_create_invoice(self):
        self.ensure_one()
        if self.state not in ('confirmed', 'done'):
            raise UserError(_('Confirm the appointment before invoicing it.'))
        if self.invoice_id and self.invoice_id.state != 'cancel':
            raise UserError(_('This appointment is already invoiced.'))
        product = self.doctor_id.consultation_product_id
        if not product:
            raise UserError(_('Set a consultation service on the doctor first.'))
        self.invoice_id = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.patient_id.partner_id.id,
            'patient_id': self.patient_id.id,
            'doctor_id': self.doctor_id.id,
            'is_hospital_bill': True,
            'hospital_service_type': 'consultation',
            'invoice_line_ids': [Command.create({'product_id': product.id, 'quantity': 1})],
        })
        return self.action_view_invoice()