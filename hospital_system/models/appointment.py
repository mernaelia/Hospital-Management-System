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
        self._change_state(('draft',), 'confirmed')

    def action_done(self):
        self._change_state(('confirmed',), 'done')

    def action_cancel(self):
        if any(rec.invoice_id and rec.invoice_id.state != 'cancel' for rec in self):
            raise UserError(_('Cancel the invoice before cancelling the appointment.'))
        self._change_state(('draft', 'confirmed'), 'cancelled')

    def action_reset_draft(self):
        self._change_state(('cancelled',), 'draft')

    def action_create_invoice(self):
        self.ensure_one()
        if self.state not in ('confirmed', 'done'):
            raise UserError(_('Confirm the appointment before invoicing it.'))

    def action_view_invoice(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.invoice_id.id,
            'view_mode': 'form',
        }