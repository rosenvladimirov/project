# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class MrpRoutingWorkcenter(models.Model):
    _inherit = 'mrp.routing.workcenter'

    task_id = fields.Many2one('project.task', 'Project Task')
    task_type_id = fields.Many2one('project.task.type', 'Tasks Stage')
    path = fields.Char('Path/Program')
