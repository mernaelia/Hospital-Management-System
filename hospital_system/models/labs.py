
from odoo import models, fields, api


class HospitalLab(models.Model):
    _name = 'hospital_system.lab'
    _description = 'Hospital Laboratory'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'test_date desc'

    name = fields.Char(
        string='Test Name',
        required=True,
        tracking=True
    )

    test_type = fields.Selection([
        ('lab', 'Laboratory Test'),
        ('radiology', 'Radiology'),
        ('other', 'Other'),
    ], string='Test Type', required=True, default='lab', tracking=True)

    # patient_id = fields.Many2one(
    #     'hospital_system.patient',
    #     string='Patient',
    #     required=True,
    #     tracking=True
    # )

    # doctor_id = fields.Many2one(
    #     'hospital_system.doctor',
    #     string='Doctor',
    #     required=True,
    #     tracking=True
    # )

    test_date = fields.Date(
        string='Test Date',
        required=True,
        default=fields.Date.today
    )

    # Laboratory Information
    normal_range = fields.Char(
        string='Normal Range'
    )

    unit = fields.Char(
        string='Unit'
    )

    result = fields.Text(
        string='Test Result',
        tracking=True
    )

    # Radiology Information
    body_part = fields.Selection([
        ('head', 'Head'),
        ('chest', 'Chest'),
        ('abdomen', 'Abdomen'),
        ('pelvis', 'Pelvis'),
        ('spine', 'Spine'),
        ('limbs', 'Limbs'),
        ('other', 'Other'),
    ], string='Body Part')

    imaging_type = fields.Selection([
        ('xray', 'X-Ray'),
        ('ct', 'CT Scan'),
        ('mri', 'MRI'),
        ('ultrasound', 'Ultrasound'),
    ], string='Imaging Type')

    radiology_report = fields.Text(
        string='Radiology Report'
    )

    state = fields.Selection([
        ('requested', 'Requested'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='requested', tracking=True)

    notes = fields.Text(string='Notes')

    def action_start(self):
        for record in self:
            record.state = 'in_progress'

    def action_done(self):
        for record in self:
            record.state = 'done'

    def action_cancel(self):
        for record in self:
            record.state = 'cancelled'
