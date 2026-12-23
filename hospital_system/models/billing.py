from odoo import fields, models


class HospitalBilling(models.Model):
    _name = 'hospital_system.billing'
    _description = 'Billing & Accounting'

    move_id = fields.Many2one(
        'account.move', string='Invoice', required=True,
        domain=[('move_type', '=', 'out_invoice')])
    service_type = fields.Selection(
        [('consultation', 'Consultation'),
         ('lab', 'Laboratory'),
         ('surgery', 'Surgery'),
         ('other', 'Other')],
        string='Service Type')