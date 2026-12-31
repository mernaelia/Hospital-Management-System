from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class Admission(models.Model):
    _name = "hospital_system.admission"
    _description = "Hospital System Admission & Discharge"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "patient_id"

    patient_id = fields.Many2one("hospital_system.patient", string="Patient", required=True, tracking=True)
    doctor_id = fields.Many2one("hospital_system.doctor", string="Attending Doctor", required=True, ondelete="restrict", index=True, tracking=True)
    admission_date = fields.Datetime(string="Admission Date", default=fields.Datetime.now, required=True, tracking=True)
    reason = fields.Text(string="Reason for Admission")
    room_number = fields.Integer(string="Room Number", tracking=True)
    bed_number = fields.Integer(string="Bed Number", tracking=True)
    discharge_date = fields.Datetime(string="Discharge Date", copy=False, tracking=True)
    discharge_notes = fields.Text(string="Discharge Notes", copy=False)
    state = fields.Selection([
        ("draft", "Draft"),
        ("admitted", "Admitted"),
        ("discharged", "Discharged"),
    ], string="Status", default="draft", copy=False, tracking=True)

    def action_admit(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only draft admissions can be admitted."))
            rec.state = "admitted"
            rec.patient_id.state = "admitted"

    def action_discharge(self):
        for rec in self:
            if rec.state != "admitted":
                raise UserError(_("Only admitted patients can be discharged."))
            rec.write({
                "state": "discharged",
                "discharge_date": rec.discharge_date or fields.Datetime.now(),
            })
            rec.patient_id.state = "discharged"

    @api.constrains("admission_date", "discharge_date")
    def _check_dates(self):
        for rec in self:
            if rec.discharge_date and rec.discharge_date < rec.admission_date:
                raise ValidationError(_("Discharge date cannot be before admission date."))

    @api.constrains("state", "patient_id", "room_number", "bed_number")
    def _check_occupancy(self):
        for rec in self.filtered(lambda r: r.state == "admitted"):
            others = [("id", "!=", rec.id), ("state", "=", "admitted")]
            if self.search_count(others + [("patient_id", "=", rec.patient_id.id)]):
                raise ValidationError(_("This patient is already admitted."))
            if rec.room_number and rec.bed_number and self.search_count(others + [
                ("room_number", "=", rec.room_number),
                ("bed_number", "=", rec.bed_number),
            ]):
                raise ValidationError(_("This room and bed are already occupied."))