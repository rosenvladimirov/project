# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class ProjectTask(models.Model):
    _inherit = "project.task"

    workorder_id = fields.Many2one('mrp.workorder', 'Work order')
