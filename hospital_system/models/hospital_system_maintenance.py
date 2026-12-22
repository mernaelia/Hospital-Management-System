
from odoo import models, fields, api


class HospitalMaintenance(models.Model):
    _name = 'hospital.maintenance'
    _description = 'Hospital Maintenance'
    _rec_name = 'name'

    name = fields.Char(
        string='Maintenance Reference',
        required=True,
        default='New'
    )

    equipment_name = fields.Char(
        string='Equipment or Facility Name',
        required=True
    )

    department_id = fields.Many2one(
        comodel_name='hospital.department',
        string='Department'
    )

    maintenance_type = fields.Selection([
        ('preventive', 'Preventive'),
        ('corrective', 'Corrective'),
    ], string='Maintenance Type', required=True)

    maintenance_category = fields.Selection([
        ('medical_equipment', 'Medical Equipment'),
        ('facility', 'Facility'),
        ('electrical', 'Electrical'),
        ('plumbing', 'Plumbing'),
    ], string='Maintenance Category', required=True)

    requested_by = fields.Many2one(
        comodel_name='res.users',
        string='Requested By',
        default=lambda self: self.env.user
    )

    assigned_to = fields.Many2one(
        comodel_name='res.users',
        string='Assigned Technician'
    )

    request_date = fields.Date(
        string='Request Date',
        default=fields.Date.today
    )

    scheduled_date = fields.Date(string='Scheduled Date')
    completion_date = fields.Date(string='Completion Date')

    description = fields.Text(string='Problem Description')

    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ], default='medium', string='Priority')

    state = fields.Selection([
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], default='new', string='Status')

    is_under_warranty = fields.Boolean(
        string='Under Warranty'
    )

    start_datetime = fields.Datetime(string='Start Date & Time')
    end_datetime = fields.Datetime(string='End Date & Time')

    duration = fields.Float(
        string='Duration (Hours)',
        compute='_compute_duration',
        store=True
    )

    cost = fields.Float(string='Maintenance Cost')

    notes = fields.Text(string='Technician Notes')

    # @api.depends('start_datetime', 'end_datetime')
    # def _compute_duration(self):
    #     for record in self:
    #         if record.start_datetime and record.end_datetime:
    #             difference = record.end_datetime - record.start_datetime
    #             record.duration = difference.total_seconds() / 3600
    #         else:
    #             record.duration = 0.0

    # def action_start(self):
    #     self.write({'state': 'in_progress'})

    # def action_done(self):
    #     self.write({
    #         'state': 'done',
    #         'completion_date': fields.Date.today()
    #     })

    # def action_cancel(self):
    #     self.write({'state': 'cancelled'})
