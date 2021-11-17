# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    stage_id = fields.Many2one('project.task.type', string='Stage', copy=False)

    @api.onchange('stage_id')
    def _onchange_stage_id(self):
        for record in self:
            if record.stage_id and len(record.product_variant_ids.ids) > 1:
                for product in record.product_variant_ids:
                    product.stage_id = record.stage_id


class ProductProduct(models.Model):
    _inherit = 'product.product'

    stage_id = fields.Many2one('project.task.type', string='Stage', copy=False)
