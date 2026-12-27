
from odoo import models, fields


class HospitalDiagnosticTest(models.Model):
    _name = 'hospital.diagnostic.test'
    _description = 'Hospital Diagnostic Test'
    _rec_name = 'name'

    name = fields.Char(string='Test Name', required=True)
    test_id = fields.Char(
        string='Test ID',
        required=True,
        copy=False
    )
    category = fields.Selection([
        ('laboratory', 'Laboratory'),
        ('x_ray', 'X-Ray'),
        ('ultrasound', 'Ultrasound'),
        ('mri', 'MRI'),
        ('ct_scan', 'CT Scan'),
        ('other', 'Other'),
    ], string='Category', required=True)

    description = fields.Text(string='Description')
    normal_range = fields.Char(string='Normal Range')
    price = fields.Float(string='Price')
    preparation_instructions = fields.Text(
        string='Preparation Instructions'
    )
    active = fields.Boolean(default=True)
