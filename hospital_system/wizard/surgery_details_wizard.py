from odoo import models, fields, api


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

    surgeon_id = fields.Many2one(
        'hospital_system.doctor',
        string='Surgeon',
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

    start_datetime = fields.Datetime(
        string='Start Date Time',
        readonly=True
    )

    duration = fields.Integer(
        string='Duration (Minutes)',
        readonly=True
    )

    end_datetime = fields.Datetime(
        string='Expected End Time',
        readonly=True
    )

    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', readonly=True)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)

        surgery_id = self.env.context.get('active_id')

        if surgery_id:
            surgery = self.env['hospital_system.surgery'].browse(surgery_id)

            if surgery.exists():
                res.update({
                    'surgery_name': surgery.surgery_name,
                    'patient_id': surgery.patient_id.id,
                    'surgeon_id': surgery.surgeon_id.id,
                    'surgery_type': surgery.surgery_type,
                    'start_datetime': surgery.start_datetime,
                    'duration': surgery.duration,
                    'end_datetime': surgery.end_datetime,
                    'status': surgery.status,
                })

        return res