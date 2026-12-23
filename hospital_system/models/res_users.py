from odoo import models, fields


class ResUsers(models.Model):
    _inherit = 'res.users'

    is_nurse = fields.Boolean(string='Is Nurse')
