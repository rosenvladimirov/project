# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    workorder_id = fields.Many2one('mrp.workorder', 'Work order')
    date_start = fields.Datetime('Start date')
    unit_amount_minutes = fields.Float('Quantity in minutes')
