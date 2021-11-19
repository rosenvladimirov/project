# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import _, api, exceptions, fields, models
from odoo.exceptions import ValidationError


class Task(models.Model):
    _inherit = "project.task"

    material_tmpl_ids = fields.One2many('project.task.tmpl.material', 'task_id', string='Material template used')


class ProjectTaskTmplMaterial(models.Model):
    _name = "project.task.tmpl.material"
    _description = "Task Material Used"

    task_id = fields.Many2one(
        comodel_name='project.task', string='Task', ondelete='cascade',
        required=True)
    product_tmpl_id = fields.Many2one(
        comodel_name='product.template', string='Product Template', required=True)

    _sql_constraints = [
        ('product_tmpl_id_uniq', 'unique(product_tmpl_id)', 'The product template need to be unique'),
    ]


class ProjectTaskMaterial(models.Model):
    _inherit = "project.task.material"

    def _get_default_product_uom_id(self):
        return self.env['product.uom'].search([], limit=1, order='id').id

    attribute_value_ids = fields.Many2many(
        'product.attribute.value', string='Variants',
        help="BOM Product Variants needed form apply this line.")
    product_uom_id = fields.Many2one(
        'product.uom', 'Product Unit of Measure',
        default=_get_default_product_uom_id,
        oldname='product_uom', required=True,
        help="Unit of Measure (Unit of Measure) is the unit of measurement for the inventory control")
