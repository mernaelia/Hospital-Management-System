from odoo import models,fields,api

class Patient(models.Model):
    _inherits = {"res.users" : "user_id"}

    _name = "hospital_system.patient"
    _description = "Hospital System Patient"

    user_id = fields.Many2one('res.users',required=True)
    date_of_birth = fields.Date(string="Date of Birth")
    age = fields.Integer(string="Age",compute="_compute_age")
    gender = fields.Selection([
        ("male","Male"),
        ("female","Female")
    ])
    blood_type = fields.Selection([
        (x,x) for x in ['A+','A-','B+',"B-","AB+","AB-","O+","O-"]
    ])
    allergies = fields.Text()
    chronic_diseases = fields.Text()

    @api.depends('date_of_birth')
    def _compute_age(self):
        today = fields.Date.today()
        for record in self:
            if record.date_of_birth:
                temp_age = today.year - record.date_of_birth.year
                if (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day):
                    temp_age -= 1
                    record.age = temp_age
            else: record.age = 0
        return age




