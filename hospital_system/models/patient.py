from odoo import models, fields, api
from odoo.exceptions import UserError


class Patient(models.Model):
    _name = "hospital_system.patient"
    _description = "Hospital System Patient"
    _inherits = {"res.partner": "partner_id"}
    _inherit = ["mail.thread", "mail.activity.mixin"]

    partner_id = fields.Many2one('res.partner', required=True, ondelete='cascade')
    patient_code = fields.Char(
        string="Patient ID", readonly=True, copy=False,
        default=lambda self: self.env['ir.sequence'].next_by_code('hospital_system.patient'))
    date_of_birth = fields.Date(string="Date of Birth", tracking=True)
    age = fields.Integer(string="Age", compute="_compute_age")
    gender = fields.Selection([
        ("male", "Male"),
        ("female", "Female")
    ], tracking=True)
    blood_type = fields.Selection([
        (x, x) for x in ['A+', 'A-', 'B+', "B-", "AB+", "AB-", "O+", "O-"]
    ], tracking=True)
    allergies = fields.Text(tracking=True)
    chronic_diseases = fields.Text(tracking=True)

    state = fields.Selection([
        ('registered', 'Registered'),
        ('treatment', 'Under Treatment'),
        ('admitted', 'Admitted'),
        ('discharged', 'Discharged'),
    ], string="Status", default='registered', tracking=True)

    def action_treat(self):
        self.write({'state': 'treatment'})

    def action_admit(self):
        self.write({'state': 'admitted'})
        return self._open_admission()

    def action_discharge(self):
        self.write({'state': 'discharged'})
        return self._open_admission()

    def _open_admission(self):
        self.ensure_one()
        admission = self.env['hospital_system.admission'].search([
            ('patient_id', '=', self.id),
            ('state', '!=', 'discharged'),
        ], order='admission_date desc', limit=1)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Admission',
            'res_model': 'hospital_system.admission',
            'view_mode': 'form',
            'res_id': admission.id,
            'context': {'default_patient_id': self.id},
        }

    def action_grant_portal_access(self):
        self.ensure_one()
        if not self.email:
            raise UserError('Add an email to the patient first.')
        return self.env['portal.wizard'].with_context(
            default_partner_ids=self.partner_id.ids).action_open_wizard()

    @api.depends('date_of_birth')
    def _compute_age(self):
        today = fields.Date.today()
        for record in self:
            dob = record.date_of_birth
            if dob:
                record.age = today.year - dob.year - (
                    (today.month, today.day) < (dob.month, dob.day))
            else:
                record.age = 0

    # ------------------------------- billing fields

    invoice_ids = fields.One2many(
        'account.move', 'patient_id', string='Bills', groups="account.group_account_invoice")
    invoice_count = fields.Integer(
        compute='_compute_billing', groups="account.group_account_invoice")
    outstanding_balance = fields.Float(
        compute='_compute_billing', groups="account.group_account_invoice")

    @api.depends('invoice_ids.amount_residual', 'invoice_ids.state', 'invoice_ids.move_type')
    def _compute_billing(self):
        for rec in self:
            bills = rec.invoice_ids.filtered(
                lambda m: m.move_type == 'out_invoice')
            rec.invoice_count = len(bills)
            posted = bills.filtered(lambda m: m.state == 'posted')
            rec.outstanding_balance = sum(posted.mapped('amount_residual'))

    # ------------------------------- buttons

    def action_create_bill(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'New Bill',
            'res_model': 'account.move',
            'view_mode': 'form',
            'context': {
                'default_move_type': 'out_invoice',
                'default_patient_id': self.id,
                'default_partner_id': self.partner_id.id,
            },
        }

    def action_view_bills(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Bills',
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': [('patient_id', '=', self.id), ('move_type', '=', 'out_invoice')],
            'context': {
                'default_move_type': 'out_invoice',
                'default_patient_id': self.id,
                'default_partner_id': self.partner_id.id,
            },
        }