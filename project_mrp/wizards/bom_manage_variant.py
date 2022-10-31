# Copyright 2016-2018 Tecnativa - Pedro M. Baeza
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models, fields, _

import logging

_logger = logging.getLogger(__name__)


class BomManageVariant(models.TransientModel):
    _inherit = 'bom.manage.variant'

    project_bom_line_id = fields.Many2one('project.mrp.bom.line', 'Project Bom Line')
    name = fields.Char('Name')
    code = fields.Char('Code')
    description = fields.Char('Description')

    @api.multi
    def _post_update_transfer(self, total_bom_line_ids):
        super(BomManageVariant, self)._post_update_transfer(total_bom_line_ids)
        for record in self:
            if record.project_bom_line_id:
                # _logger.info("BOMS %s::%s" % (record.project_bom_line_id, total_bom_line_ids))
                for line in record.project_bom_line_id:
                    line.bom_line_ids = [(6, False, total_bom_line_ids.ids)]
                    line.nane = record.name
                    line.code = record.code
                    line.description = record.description

    @api.model
    def _get_line_operation_value(self, variant, product_uom_qty, operation_id, attribute_value_ids):
        res = {
            'project_bom_line_id': self._context.get('project_bom_line_id', False),
            'product_id': variant.id,
            'product_qty': product_uom_qty,
            'product_uom_id': variant.uom_id.id,
            'operation_id': operation_id.id,
        }
        if attribute_value_ids:
            res.update({
                'attribute_value_ids': [(6, False, attribute_value_ids)],
            })
        return res

    @api.multi
    def button_transfer_to_operation(self):
        for record in self:
            values = self.env['product.attribute.value']
            total_bom_line_ids = record.bom_id.bom_line_ids

            # use first by component
            for value in record.product_attribute_ids.filtered(lambda r: not r.system_all):
                values += value.value_id
            for value in record.product_attribute_ids.filtered(lambda r: r.system_all):
                values += value.attribute_id.mapped('value_ids')
            components = record.product_tmpl_id.product_variant_ids. \
                filtered(lambda x: not (values - x.attribute_value_ids))
            _logger.info("START with %s:%s:%s" % (components,
                                                  len(record.product_attribute_ids.mapped('value_id')),
                                                  len(record.product_attribute_ids)))
            # use for single component
            if not components \
                    and len(record.product_attribute_ids.mapped('value_id')) == len(record.product_attribute_ids):
                active_values = record.product_attribute_ids.filtered(lambda r: not r.system_all).mapped('value_id')
                for product in record.product_tmpl_id.product_variant_ids:
                    if not product.attribute_value_ids - active_values:
                        components |= product
                    # _logger.info("PUT NEW COMPONENT %s-%s=%s" % (
                    # product.attribute_value_ids, active_values, product.attribute_value_ids - active_values))
            # count_components = len(components)
            # mrp_product_attribute_ids = record.mrp_product_attribute_ids
            mrp_value_ids = record.mrp_product_tmpl_id.mapped('product_variant_ids').mapped('attribute_value_ids')
            # atr_mrp_product_attribute_ids = mrp_product_attribute_ids.mapped('attribute_id')
            product_uom_qty = record.product_uom_qty
            special_value = self.env.ref('mrp_bom_multi_mgmt.special_for_use_value')
            for variant in components:
                # _logger.info(
                #     "VARIANT %s" % variant)
                variant_line = record.variant_line_ids.filtered(lambda r: r.value_x and r.value_y)
                product_value_ids = variant.attribute_value_ids
                for line in record.variant_line_ids:
                    attribute_x_id = line.value_x.attribute_id
                    value_x_id = line.value_x.id
                    attribute_y_id = line.value_y.attribute_id
                    value_y_id = line.value_y.id
                    if any([x for x in product_value_ids if x.attribute_id == attribute_x_id and x.id != value_x_id]):
                        continue
                    if any([x for x in product_value_ids if x.attribute_id == attribute_y_id and x.id != value_y_id]):
                        continue
                    if line.product_uom_qty != 0.0:
                        mixed = self.env['product.attribute.value']
                        for additional in record.mrp_product_attribute_ids:
                            if additional.attribute_id.id not in (
                                    line.value_x.attribute_id + line.value_y.attribute_id).ids:
                                mixed |= additional.value_id
                        value_x = line.value_x
                        if value_x == special_value:
                            value_x = self.env['product.attribute.value']
                        value_y = line.value_y
                        if value_y == special_value:
                            value_y = self.env['product.attribute.value']
                        bom_line_ids = self.env['mrp.bom.line'].new(self._get_line_operation_value(
                            variant,
                            line.product_uom_qty,
                            record.operation_id,
                            (value_x + value_y + mixed).ids,
                        ))
                        # total_bom_line_ids += bom_line_ids
                        record.bom_id.bom_line_ids += bom_line_ids
                additional = record.mrp_product_attribute_ids.filtered(lambda r: not r.system_all).mapped('value_id')
                # _logger.info("LAST CHECK: COMPONENT -> %s: PRODUCT -> CHECKED ATTRIBUTE %s: ALL ATTRIBUTES %s" %
                #              (product_value_ids, variant_line, additional))
                if not variant_line and not additional:
                    # !!!! try to merge attributes !!!!
                    if any(x in mrp_value_ids.ids for x in product_value_ids.ids):
                        mixed = product_value_ids & mrp_value_ids
                        # _logger.info("USE DIRECT TRANSFER %s" % mixed)
                        if mixed:
                            bom_line_ids = self.env['mrp.bom.line'].new(self._get_line_operation_value(
                                variant,
                                record.product_uom_qty,
                                record.operation_id,
                                mixed.ids))
                            # total_bom_line_ids += bom_line_ids
                            record.bom_id.bom_line_ids += bom_line_ids
                    else:
                        # _logger.info("PARCE %s-%s=%s" % (product_value_ids, mrp_value_ids, product_value_ids-mrp_value_ids))
                        if len(product_value_ids.ids) > 0 \
                                and len(mrp_value_ids.ids) > 0 \
                                and product_value_ids - mrp_value_ids \
                                and product_value_ids != product_value_ids - mrp_value_ids:
                            continue
                        # {
                        #     'product_id': variant.id,
                        #     'product_qty': product_uom_qty,
                        #     'product_uom_id': variant.uom_id.id,
                        #     'operation_id': record.operation_id.id,
                        # }
                        bom_line_ids = self.env['mrp.bom.line'].new(self._get_line_operation_value(
                            variant,
                            product_uom_qty,
                            record.operation_id,
                            False))
                        # total_bom_line_ids += bom_line_ids
                        record.bom_id.bom_line_ids += bom_line_ids
                if not variant_line and additional:
                    # {
                    #     'product_id': variant.id,
                    #     'product_qty': product_uom_qty,
                    #     'product_uom_id': variant.uom_id.id,
                    #     'operation_id': record.operation_id.id,
                    #     'attribute_value_ids': [(6, False, additional.ids)],
                    # }
                    bom_line_ids = self.env['mrp.bom.line'].new(self._get_line_operation_value(
                            variant,
                            product_uom_qty,
                            record.operation_id,
                            additional.ids))
                    # total_bom_line_ids += bom_line_ids
                    record.bom_id.bom_line_ids += bom_line_ids
            # _logger.info('COMPONENT %s:%s:%s' % (component, atributes, exluse))
            record._post_update_transfer(record.bom_id.bom_line_ids - total_bom_line_ids)
        return {'type': 'ir.actions.act_window_close'}
