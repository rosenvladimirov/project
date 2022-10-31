# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, tools, _
import logging

_logger = logging.getLogger(__name__)


class ProductCategory(models.Model):
    _inherit = "product.category"

    product_type_id = fields.Many2one('project.product.types', 'Product Type')

    @api.multi
    def get_product_type_id(self):
        product_type_id = False
        for record in self:
            product_type_id = record.product_type_id
            parent_id = record.parent_id
            # _logger.info("CATEG-1 %s" % parent_id)
            while parent_id:
                # _logger.info("CATEG %s" % parent_id)
                product_type_id = parent_id.product_type_id and parent_id.product_type_id or product_type_id
                parent_id = parent_id.parent_id
        return product_type_id


class ProductTemplate(models.Model):
    _inherit = "product.template"

    product_type_id = fields.Many2one('project.product.types', 'Product Type')
