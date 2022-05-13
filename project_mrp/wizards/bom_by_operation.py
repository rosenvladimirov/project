# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from itertools import groupby

from odoo import api, models, fields, _
from odoo.addons import decimal_precision as dp

import logging

_logger = logging.getLogger(__name__)


class BomByOperation(models.TransientModel):
    _name = 'bom.by.operation'
    _description = "Create bom by operation wizard"

    project_mrp_bom_id = fields.Many2one('project.mrp.bom', 'Project Bom')
    bom_id = fields.Many2one('mrp.bom', 'Bom')
    group_by_product = fields.Boolean('Group materials', help='Group material if possible '
                                                              'by product and used variant production.')
    bom_line_ids = fields.One2many('bom.by.operation.lines', 'bom_by_operation_id', string='Bom lines')

    @api.model
    def default_get(self, fields_list):
        res = super(BomByOperation, self).default_get(fields_list)

        if self._context.get('active_id') and self._context.get('active_model') == 'project.mrp.bom':
            operation_ids = self.env['project.mrp.bom.operation']
            bom_line_ids = []
            project_mrp_bom_id = self.env['project.mrp.bom'].browse([self._context['active_id']])
            if project_mrp_bom_id:
                if not project_mrp_bom_id.bom_id:
                    project_mrp_bom_id.action_create_bom()
                bom_id = project_mrp_bom_id.bom_id.id
                res.update({
                    'project_mrp_bom_id': project_mrp_bom_id.id,
                    'bom_id': bom_id,
                })
                for line in project_mrp_bom_id.project_bom_line_ids:
                    operation_ids |= line.mapped('operation_ids')

                for bom_line in operation_ids.sorted(lambda r: r.operation_id.sequence):
                    operation_id = bom_line.operation_id
                    routing_id = False
                    if operation_id:
                        routing_id = operation_id.routing_id.id
                    bom_line_ids.append((0, False, {
                        'product_id': bom_line.product_id.id,
                        'product_qty': bom_line.product_qty,
                        'product_uom_id': bom_line.product_uom_id.id,
                        'operation_id': operation_id.id,
                        'bom_id': bom_id,
                        'attribute_value_ids': len(bom_line.attribute_value_ids.ids) > 0 and [(6, False, bom_line.attribute_value_ids.ids)] or False,
                        'routing_id': routing_id,
                    }))
                res.update({
                    'bom_line_ids': bom_line_ids,
                })
                _logger.info("BOM %s" % res)
        return res

    def _group_id(self, line):
        attributes = ''
        if line.attribute_value_ids:
            attributes = '-%s' % '-'.join(map(str, line.attribute_value_ids.ids))
        return "%s-%s%s" % (line.operation_id.sequence, line.product_id.id, attributes)

    @api.multi
    def action_create_bom(self):
        for record in self:
            if record.bom_id:
                bom_line_ids = []
                if record.group_by_product:
                    for group, lines in groupby(record.bom_line_ids.sorted(lambda r: r.operation_id.sequence),
                                                lambda r: record._group_id(r)):
                        group_lines = list(lines)
                        product_qty = sum([x.product_qty for x in group_lines])
                        bom_line_ids.append((0, False, {
                            'product_id': group_lines[0].product_id.id,
                            'product_qty': product_qty,
                            'product_uom_id': group_lines[0].product_uom_id.id,
                            'routing_id': group_lines[0].routing_id and group_lines[0].routing_id.id or False,
                            # 'bom_id': record.bom_id.id,
                            'attribute_value_ids': group_lines[0].attribute_value_ids and
                                                    [(6, False, group_lines[0].attribute_value_ids.ids)] or False,
                            'operation_id': group_lines[0].operation_id and group_lines[0].operation_id.id or False,
                        }))
                else:
                    for line in record.bom_line_ids:
                        bom_line_ids.append((0, False, {
                            'product_id': line.product_id.id,
                            'product_qty': line.product_qty,
                            'product_uom_id': line.product_uom_id.id,
                            'routing_id': line.routing_id and line.routing_id.id or False,
                            # 'bom_id': record.bom_id.id,
                            'attribute_value_ids': [(6, False, line.attribute_value_ids.ids)],
                            'operation_id': line.operation_id and line.operation_id.id or False,
                        }))
                if bom_line_ids:
                    record.bom_id.bom_line_ids = [(6, False, [])]
                    record.bom_id.write({
                        'bom_line_ids': bom_line_ids,
                    })
                    for group, lines in groupby(record.bom_id.bom_line_ids.
                                                sorted(lambda r: r.product_id.product_tmpl_id.id),
                                                lambda r: r.product_id.product_tmpl_id):
                        bom_line_ids = self.env['mrp.bom.line']
                        for line in list(lines):
                            bom_line_ids |= line
                        for line in record.project_mrp_bom_id.project_bom_line_ids.\
                                filtered(lambda r: r.product_tmpl_id == group):
                            line.bom_line_ids |= bom_line_ids
        return

    @api.model_cr
    def _transient_clean_rows_older_than(self, seconds):
        assert self._transient, "Model %s is not transient, it cannot be vacuumed!" % self._name
        # Never delete rows used in last 5 minutes
        seconds = max(seconds, 300)
        query = ("SELECT id FROM " + self._table + " WHERE"
                                                   " COALESCE(write_date, create_date, (now() at time zone 'UTC'))::timestamp"
                                                   " < ((now() at time zone 'UTC') - interval %s)")
        self._cr.execute(query, ("%s seconds" % seconds,))
        ids = [x[0] for x in self._cr.fetchall()]
        # Remove before it the rows in bom.by.operation.lines
        if self._table == 'bom.by.operation':
            for line in self.sudo().browse(ids):
                for bom_line in line.sudo().bom_line_ids:
                    bom_line.unlink()
        self.sudo().browse(ids).unlink()


class BomByOperationLines(models.TransientModel):
    _name = 'bom.by.operation.lines'
    _description = "Create bom by operation lines wizard"

    bom_by_operation_id = fields.Many2one('bom.by.operation', required=True)
    product_id = fields.Many2one(
        'product.product', 'Product')
    product_qty = fields.Float(
        'Product Quantity', default=1.0,
        digits=dp.get_precision('Product Unit of Measure'))
    product_uom_id = fields.Many2one(
        'product.uom', 'Product Unit of Measure',
        help="Unit of Measure (Unit of Measure) is the unit of measurement for the inventory control")
    routing_id = fields.Many2one(
        'mrp.routing', 'Routing')
    bom_id = fields.Many2one(
        'mrp.bom', 'Parent BoM')
    attribute_value_ids = fields.Many2many(
        'product.attribute.value', string='Variants',
        help="BOM Product Variants needed form apply this line.")
    operation_id = fields.Many2one(
        'mrp.routing.workcenter', 'Consumed in Operation',
        help="The operation where the components are consumed, or the finished products created.")
