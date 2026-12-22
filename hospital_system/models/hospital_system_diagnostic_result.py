
from odoo import models, fields


class HospitalDiagnosticRequest(models.Model):
    _name = 'hospital.diagnostic.request'
    _description = 'Hospital Diagnostic Request'
    _rec_name = 'name'

    name = fields.Char(
        string='Request Reference',
        required=True,
        default='New'
    )

    patient_id = fields.Many2one(
        comodel_name='hospital.patient',
        string='Patient',
        required=True
    )

    doctor_id = fields.Many2one(
        comodel_name='hospital.doctor',
        string='Doctor',
        required=True
    )

    category = fields.Selection([
        ('laboratory', 'Laboratory'),
        ('x_ray', 'X-Ray'),
        ('ultrasound', 'Ultrasound'),
        ('mri', 'MRI'),
        ('ct_scan', 'CT Scan'),
        ('other', 'Other'),
    ], string='Category', required=True)

    diagnostic_test_id = fields.Many2one(
        comodel_name='hospital.diagnostic.test',
        string='Diagnostic Test',
        required=True,
        domain="[('category', '=', category)]"
    )

    request_date = fields.Date(
        string='Request Date',
        default=fields.Date.today
    )

    appointment_date = fields.Date(string='Appointment Date')

    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ], default='medium', string='Priority')

    result = fields.Text(string='Result')
    result_date = fields.Date(string='Result Date')
    result_attachment = fields.Binary(string='Result Attachment')
    result_filename = fields.Char(string='File Name')

    state = fields.Selection([
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], default='new', string='Status')

    notes = fields.Text(string='Notes')

    # def action_start(self):
    #     self.write({'state': 'in_progress'})

    # def action_done(self):
    #     self.write({
    #         'state': 'done',
    #         'result_date': fields.Date.today()
    #     })

    # def action_cancel(self):
    #     self.write({'state': 'cancelled'})
