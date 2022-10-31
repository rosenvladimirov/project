# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class Picking(models.Model):
    _inherit = "stock.picking"

    task_ids = fields.Many2many(
        comodel_name='project.task',
        relation='project_task_stock_picking_rel',
        column1='stock_picking_id',
        column2='project_task_id',
        string='Project tasks')
