from odoo import models, fields, api


class Patient(models.Model):
    _inherits = {"res.users": "user_id"}

    _name = "hospital_system.patient"
    _description = "Hospital System Patient"

    user_id = fields.Many2one('res.users', required=True)
    date_of_birth = fields.Date(string="Date of Birth")
    age = fields.Integer(string="Age", compute="_compute_age")
    gender = fields.Selection([
        ("male", "Male"),
        ("female", "Female")
    ])
    blood_type = fields.Selection([
        (x, x) for x in ['A+', 'A-', 'B+', "B-", "AB+", "AB-", "O+", "O-"]
    ])
    allergies = fields.Text()
    chronic_diseases = fields.Text()

    @api.depends('date_of_birth')
    def _compute_age(self):
        today = fields.Date.today()
        for record in self:
            if record.date_of_birth:
                temp_age = today.year - record.date_of_birth.year
                if (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day):
                    temp_age -= 1
                    record.age = temp_age
            else:
                record.age = 0
        return record.age

# -------------------------------billing fields

    invoice_ids = fields.One2many('account.move', 'patient_id', string='Bills')
    invoice_count = fields.Integer(compute='_compute_billing')
    outstanding_balance = fields.Float(compute='_compute_billing')

    @api.depends('invoice_ids.amount_residual', 'invoice_ids.state', 'invoice_ids.move_type')
    def _compute_billing(self):
        for rec in self:
            bills = rec.invoice_ids.filtered(
                lambda m: m.move_type == 'out_invoice')
            rec.invoice_count = len(bills)
            posted = bills.filtered(lambda m: m.state == 'posted')
            rec.outstanding_balance = sum(posted.mapped('amount_residual'))
