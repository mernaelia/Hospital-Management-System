from email.policy import default

from odoo import models, fields, api
from odoo.exceptions import ValidationError
# from odoo.exceptions import UserError
# from odoo.exceptions import AccessError, AccessError


class Doctor(models.Model):
    _name = 'hospital_system.doctor'
    _description = 'Hospital System Doctor'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    # === Constraints ===
    _sql_constraints = [
        ('unique_doctor_user', 'UNIQUE(user_id)',
         'A user can only be linked to one doctor.'),
        ('unique_doctor_license', 'UNIQUE(license_number)',
         'The license number must be unique.'),
    ]

    # === CORE FIELDS ===
    name = fields.Char(string='Doctor Name', required=True,
                       index=True, tracking=True)
    image_1920 = fields.Image(string="Doctor Image",
                              max_width=1920, max_height=1920)
    email = fields.Char(string='Email',
                        index=True, tracking=True)
    phone = fields.Char(string='Phone Number', tracking=True)
    mobile = fields.Char(string='Mobile Number', tracking=True)
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female')
    ], string='Gender', required=True)
    date_of_birth = fields.Date(string='Date of Birth', tracking=True)
    age = fields.Integer(
        string='Age', compute='_compute_age', readonly=True, store=True)
    address = fields.Char(string='Address', tracking=True)
    city = fields.Char(string='City', tracking=True)
    license_number = fields.Char(
        string="Doctor's License Number", required=True)
    date_joined = fields.Date(string='Date Joined',
                              default=fields.Date.today, readonly=True)

    notes = fields.Text(string='Notes')
    active = fields.Boolean(string='Active', default=True)

    years_of_experience = fields.Integer(
        string='Years of Experience ', required=True, tracking=True)
    qualification = fields.Char(
        string='Medical Qualifications', required=True, tracking=True)
    user_id = fields.Many2one(
        'res.users', string='Related User', index=True, required=True, ondelete='restrict')
    schedule_ids = fields.One2many(
        'hospital_system.doctor.schedule',
        'doctor_id',
        string='Schedule'
    )
    doctor_code = fields.Char(
        string='Doctor ID',
        readonly=True,
        copy=False,
        default='New'
    )

    nurse_id = fields.Many2one(
        'res.users',
        string='Assigned Nurse',
        domain=[('is_nurse', '=', True)],
        ondelete='set null'
    )

    surgery_ids = fields.One2many(
        'hospital_system.surgery',
        'surgeon_id',
        string='Surgeries'
    )

    surgery_count = fields.Integer(
        string='Surgeries',
        compute='_compute_surgery_count'
    )
# -------------------------------billing fields
    consultation_product_id = fields.Many2one(
        'product.product', string='Consultation Service')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('doctor_code', 'New') == 'New':
                vals['doctor_code'] = self.env['ir.sequence'].next_by_code(
                    'hospital_system.doctor'
                )

        return super().create(vals_list)

    @api.constrains('nurse_id')
    def _check_assigned_nurse(self):
        for rec in self:
            if rec.nurse_id and not rec.nurse_id.is_nurse:
                raise ValidationError(
                    'The assigned user must be a nurse.'
                )

    @api.depends('date_of_birth')
    def _compute_age(self):
        for record in self:
            if record.date_of_birth:
                today = fields.Date.today()
                record.age = (today.year - record.date_of_birth.year - ((today.month,
                              today.day) < (record.date_of_birth.month, record.date_of_birth.day)))
            else:
                record.age = 0

    @api.depends('surgery_ids')
    def _compute_surgery_count(self):
        for rec in self:
            rec.surgery_count = len(rec.surgery_ids)


    def action_view_surgeries(self):
        self.ensure_one()

        surgeries = self.surgery_ids

        if len(surgeries) == 1:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Surgeries',
                'res_model': 'hospital_system.surgery',
                'view_mode': 'form',
                'res_id': surgeries.id,
                'target': 'current',
            }

        return {
            'type': 'ir.actions.act_window',
            'name': 'Surgeries',
            'res_model': 'hospital_system.surgery',
            'view_mode': 'tree,form',
            'domain': [('surgeon_id', '=', self.id)],
            'target': 'current',
        }