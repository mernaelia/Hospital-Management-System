from odoo import models, fields


class SurgeryDetailsWizard(models.TransientModel):
    _name = 'hospital_system.surgery.details.wizard'
    _description = 'Surgery Details Wizard'

    surgery_name = fields.Char(
        string='Surgery Name',
        readonly=True
    )

    patient_id = fields.Many2one(
        'hospital_system.patient',
        string='Patient',
        readonly=True
    )

    doctor_id = fields.Many2one(
        'hospital_system.doctor',
        string='Doctor',
        readonly=True
    )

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
    ], string='Surgery Type', readonly=True)

    surgery_date = fields.Date(
        string='Surgery Date',
        readonly=True
    )

    start_time = fields.Float(
        string='Start Time',
        readonly=True
    )

    duration = fields.Integer(
        string='Duration (Minutes)',
        readonly=True
    )

    room_number = fields.Char(
        string='Operating Room',
        readonly=True
    )

    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', readonly=True)