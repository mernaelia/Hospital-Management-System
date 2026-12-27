from odoo import Command, api, fields, models
from odoo.exceptions import ValidationError


class AccountMove(models.Model):
    _inherit = 'account.move'

    is_hospital_bill = fields.Boolean(string='Hospital Bill')
    hospital_service_type = fields.Selection(
        [('consultation', 'Consultation'), ('lab', 'Laboratory'),
         ('surgery', 'Surgery'), ('other', 'Other')],
        string='Service Type')
    patient_id = fields.Many2one('hospital_system.patient', string='Patient')
    doctor_id = fields.Many2one('hospital_system.doctor', string='Doctor')
    admission_id = fields.Many2one(
        'hospital_system.admission', string='Admission')
    # TODO: uncomment when teammates push surgery & lab models (and import lab in models/__init__.py)
    # surgery_id = fields.Many2one('hospital_system.surgery', string='Surgery')  # guess: no surgery model file yet
    # lab_test_id = fields.Many2one('hospital.diagnostic.test', string='Lab Test')

    consultation_fee = fields.Float(
        related='doctor_id.consultation_product_id.lst_price', string='Consultation Fee')
    patient_phone = fields.Char(
        related='patient_id.phone', string='Phone')
    amount_paid = fields.Monetary(
        compute='_compute_amount_paid', store=True, string='Paid')

    @api.depends('amount_total', 'amount_residual', 'move_type')
    def _compute_amount_paid(self):
        for rec in self:
            if rec.move_type == 'out_invoice':
                rec.amount_paid = rec.amount_total - rec.amount_residual
            else:
                rec.amount_paid = 0.0

    @api.onchange('patient_id')
    def _onchange_patient_id(self):
        if self.patient_id:
            self.partner_id = self.patient_id.partner_id

    @api.onchange('doctor_id', 'hospital_service_type')
    def _onchange_doctor_id(self):
        consultation_products = self.env['hospital_system.doctor'].search(
            [('consultation_product_id', '!=', False)]
        ).mapped('consultation_product_id')
        commands = [
            Command.unlink(line.id)
            for line in self.invoice_line_ids
            if line.product_id in consultation_products
        ]
        product = self.doctor_id.consultation_product_id
        if product and self.hospital_service_type == 'consultation':
            commands.append(Command.create(
                {'product_id': product.id, 'quantity': 1}))
        if commands:
            self.invoice_line_ids = commands

    @api.constrains('patient_id', 'partner_id')
    def _check_patient_partner(self):
        for rec in self:
            if rec.patient_id and rec.partner_id != rec.patient_id.partner_id:
                raise ValidationError(
                    'Customer must match the selected patient.')

    @api.constrains('is_hospital_bill', 'hospital_service_type', 'doctor_id')
    def _check_doctor(self):
        for rec in self:
            if rec.is_hospital_bill and rec.hospital_service_type == 'consultation' and not rec.doctor_id:
                raise ValidationError('A consultation bill needs a doctor.')
