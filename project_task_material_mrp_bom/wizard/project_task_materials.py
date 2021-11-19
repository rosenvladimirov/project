# Copyright 2016-2018 Tecnativa - Pedro M. Baeza
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import odoo.addons.decimal_precision as dp
from odoo import api, models, fields

import logging
_logger = logging.getLogger(__name__)


class TaskMaterialManageVariant(models.TransientModel):
    _name = 'task.material.manage.variant'
    _description = "Task materials manage variant wizard"

    product_tmpl_id = fields.Many2one(
        comodel_name='product.template', string="Template", required=True)
    variant_line_ids = fields.Many2many(
        comodel_name='task.manage.variant.line', string="Variant Lines")
    # product_attribute_ids = fields.One2many('task.tmpl.configurator.attribute', 'task_manage_variant_id',
    #                                         string='Product Template configurator Attributes')
    #
    # def _get_product_variant(self, static_ids, value_x, value_y):
    #     """Filter the corresponding product for provided values."""
    #     self.ensure_one()
    #     values = self.env['product.attribute.value']
    #     for value in static_ids:
    #         values += value.value_id
    #     if value_x:
    #         values += value_x
    #     if value_y:
    #         values += value_y
    #     return self.product_tmpl_id.product_variant_ids.filtered(
    #         lambda x: not (values - x.attribute_value_ids)
    #     )[:1]

    @api.model
    def _get_task_material_values(self, value_x, template, products):
        return {
                'value_x': value_x,
                'value_y': template,
                'product_ids': products and [(4, x.id) for x in products] or False,
                }

    @api.onchange('product_tmpl_id')
    def _onchange_product_tmpl_id(self):
        self.variant_line_ids = [(6, 0, [])]

        template = self.product_tmpl_id
        context = self.env.context
        record = self.env[context['active_model']].browse(
            context['active_id'])
        if context['active_model'] == 'project.task':
            task = record.order_id
        else:
            task = record

        materials = task.material_tmpl_ids

        num_attrs = len(template.attribute_line_ids.filtered(lambda r: r.type_attribute in ['col']))
        # _logger.info("NUMS %s" % num_attrs)
        if not template or num_attrs != 1:
            return
        line_x = template.attribute_line_ids.filtered(lambda r: r.type_attribute == 'col')[0]
        line_y = materials.mapped('product_id').mapped('product_tmpl_id')
        lines = []
        for value_x in line_x.value_ids:
            for product_tmpl in line_y and line_y or [False]:
                if not product_tmpl:
                    continue
                products = task.material_ids.filtered(lambda r: r.product_id.product_tmpl_id == product_tmpl)
                lines.append((0, 0, self._get_task_material_values(value_x, product_tmpl, products)))
        self.variant_line_ids = lines

    @api.model
    def _get_new_material_line(self, task, product, attribute):
        return {
            'product_id': product.id,
            'product_uom_id': product.uom_id,
            'task_id': task.id,
            'attribute_value_ids': [(4, attribute.id)]
            }

    @api.model
    def _get_update_material_line(self, task, product, material_line, attribute):
        return {
            'attribute_value_ids': [(6, False, material_line.attribute_value_ids.ids + [attribute.id])],
        }

    @api.multi
    def button_transfer_to_materials(self):
        context = self.env.context
        record = self.env[context['active_model']].browse(context['active_id'])
        if context['active_model'] == 'project.task':
            task = record.order_id
        else:
            task = record
        MaterialLine = self.env['project.task.material']
        products = set()
        for line in self.variant_line_ids:
            for product in line.product_ids:
                if not product:
                    continue
                products.update(product.id)
                material_line = task.material_ids.filtered(
                    lambda x: x.product_id == product
                )
                if material_line:
                    for line_update in material_line:
                        line_update.write(self._get_update_material_line(task, product, line_update, line.value_y))
                else:
                    vals = MaterialLine.default_get(MaterialLine._fields.keys())
                    vals.update(self._get_new_material_line(task, product, line.value_y))
                    material_line = MaterialLine.new(vals)
                    # material_line.product_id_change()
                    material_line_vals = material_line._convert_to_write(
                        material_line._cache)
                    task.material_ids.browse().create(material_line_vals)
        lines2unlink = task.material_ids.filtered(lambda r: r.product_id.id not in list(products))
        if lines2unlink:
            lines2unlink.unlink()


class TaskManageVariantLine(models.TransientModel):
    _name = 'task.manage.variant.line'

    value_x = fields.Many2one(comodel_name='product.template')
    value_y = fields.Many2one(comodel_name='product.attribute.value')
    product_ids = fields.Many2many(comodel_name='product.product', string='Product')

