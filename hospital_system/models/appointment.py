from datetime import timedelta

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError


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
    start = fields.Datetime(string='Start', required=True, tracking=True)
    duration = fields.Float(string='Duration (Hours)', default=0.5, required=True)
    end = fields.Datetime(string='End', compute='_compute_end', store=True)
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

    @api.depends('start', 'duration')
    def _compute_end(self):
        for rec in self:
            rec.end = rec.start + timedelta(hours=rec.duration) if rec.start else False

    @api.constrains('doctor_id', 'patient_id', 'start', 'duration', 'state')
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

    @api.constrains('start')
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