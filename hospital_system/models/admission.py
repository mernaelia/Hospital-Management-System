from odoo import models, fields


class Admission(models.Model):
    _name = "hospital_system.admission"
    _description = "Hospital System Admission & Discharge"

    patient_id= fields.Many2one("hospital_system.patient",string="Patient Name", required=True)
    admission_date = fields.Datetime(string="Admission Date", default=fields.Datetime.now, required=True)
    reason = fields.Text(string="Reason for Admission")
    room_number = fields.Integer(string="Room Number")
    bed_number = fields.Integer(string="Bed Number")
    discharge_date = fields.Datetime(string="Discharge Date")
    discharge_notes = fields.Text(string="Discharge Notes")
    state = fields.Selection([
        ("draft", "Draft"),
        ("admitted", "Admitted"),
        ("discharged", "Discharged"),
    ], string="Status", default="draft")