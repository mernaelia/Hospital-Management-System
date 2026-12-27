from email.policy import default

from odoo import models, fields, api
# from odoo.exceptions import UserError
# from odoo.exceptions import AccessError, AccessError
# from odoo.exceptions import ValidationError


class Doctor(models.Model):
    _name = 'hospital_system.doctor'
    _description = 'Hospital System Doctor'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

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
    age = fields.Integer(string='Age', readonly=True)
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
    user_id = fields.Many2one('res.users', string='Related User', index=True)
# -------------------------------billing fields
    consultation_product_id = fields.Many2one(
        'product.product', string='Consultation Service')
