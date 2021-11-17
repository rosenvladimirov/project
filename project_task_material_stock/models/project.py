# Copyright 2015 Tecnativa - Sergio Teruel
# Copyright 2015 Tecnativa - Carlos Dauden
# Copyright 2016-2017 Tecnativa - Vicent Cubells
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import fields, models, api, _


class ProjectProject(models.Model):
    _inherit = 'project.project'

    location_source_id = fields.Many2one(
        comodel_name='stock.location',
        string='Source Location',
        index=True,
        help='Default location from which materials are consumed.',
    )
    location_dest_id = fields.Many2one(
        comodel_name='stock.location',
        string='Destination Location',
        index=True,
        help='Default location to which materials are consumed.',
    )
    stage_ids = fields.One2many('project.task.type', compute='_compute_stage_ids')
    material_stages = fields.Integer(compute='_compute_stage_ids')

    @api.multi
    def _compute_stage_ids(self):
        for record in self:
            stage_ids = self.env['project.task.type']
            for line in record.task_ids:
                if line.stage_id and line.stage_id.consume_material:
                    stage_ids |= line.stage_id
            record.stage_ids = stage_ids
            record.material_stages = len(stage_ids.ids)
