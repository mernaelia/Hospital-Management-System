from odoo import models, fields, api
from odoo.exceptions import UserError, AccessError, ValidationError


class Surgery(models.Model):
    _name = 'hospital_system.surgery'
    _description = 'Hospital Surgery'

    # Main Fields
    surgery_name = fields.Char(string='Surgery Name', required=True, index=True)
    description = fields.Text(string='Description')

    surgery_type = fields.Selection([
        ('general', 'General Surgery'),
        ('cardiac', 'Cardiac Surgery'),
        ('neurosurgery', 'Neurosurgery'),
        ('orthopedic', 'Orthopedic Surgery'),
        ('plastic', 'Plastic Surgery'),
        ('ophthalmic', 'Ophthalmic Surgery'),
        ('ent', 'ENT Surgery'),
        ('gynecological', 'Gynecological Surgery'),
        ('urological', 'Urological Surgery'),
        ('vascular', 'Vascular Surgery'),
    ], string='Surgery Type', required=True)

    # Scheduling Information
    surgery_date = fields.Date(string='Surgery Date', required=True)

    start_time = fields.Float(string='Start Time', required=True)

    duration = fields.Integer(string='Duration (Minutes)', required=True)

    # Status Information
    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='scheduled', required=True)

    cancellation_reason = fields.Text(string='Cancellation Reason')

    notes = fields.Text(string='Notes')