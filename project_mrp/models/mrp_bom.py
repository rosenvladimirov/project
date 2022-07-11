# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import statistics
from itertools import groupby

from odoo import api, fields, models, _
import logging

_logger = logging.getLogger(__name__)


class MrpBom(models.Model):
    _inherit = 'mrp.bom'

    project_bom_id = fields.Many2one('project.mrp.bom', 'Project BOM')
    version = fields.Char('Version', default='1.0')
    copy_from_bom_id = fields.Many2one('mrp.bom', 'Copy from BOM')

    # @api.multi
    # def copy(self, default=None):
    #     self.ensure_one()
    #     default['copy_from_bom_id'] = self.id
    #     return super(MrpBom, self).copy(default)

    @api.multi
    def name_get(self):
        res = super(MrpBom, self).name_get()
        for record in self:
            for inx, line in enumerate(res):
                if res[inx][0] == record.id:
                    version = ''
                    if record.version:
                        version = '[%s] ' % record.version
                    # _logger.info("BOM INFO %s:%s:%s:[%s]%s" % (inx, line, record, version, res[inx][1]))
                    res[inx] = (record.id, '%s%s' % (version, res[inx][1]))
        return res

    @api.multi
    def export_to_project(self):
        for record in self:
            bom_ids = record.product_tmpl_id.bom_ids.sorted(lambda r: r.sequence)
            project_bom_id = self.env['project.mrp.bom'].search([('product_tmpl_id', '=', record.product_tmpl_id.id)])
            if not project_bom_id:
                bom_lines_ids = []
                for product_tmpl_id, lines in groupby(
                    record.bom_line_ids.sorted(lambda r: r.product_id.product_tmpl_id.id),
                    lambda r: r.product_id.product_tmpl_id):
                    copy_lines = list(lines)
                    bom_line_ids = self.env['mrp.bom.line']
                    operation_ids = []
                    for bom_line in sorted(copy_lines, key=lambda r: r.operation_id.name and r.operation_id.name or ''):
                        bom_line_ids |= bom_line
                        operation_ids.append((0, False, {
                            'name': "%s: %s" % (bom_line.operation_id.name, bom_line.product_id.display_name),
                            # 'product_tmpl_id': bom_line.product_id.product_tmpl_id.id,
                            'product_id': bom_line.product_id.id,
                            'product_qty': bom_line.product_qty,
                            'product_uom_id': bom_line.product_uom_id.id,
                            'operation_id': bom_line.operation_id.id,
                            'attribute_value_ids': [(6, False, bom_line.attribute_value_ids.ids)],
                        }))
                    product_type_id = product_tmpl_id.categ_id.get_product_type_id()
                    if product_tmpl_id.product_type_id:
                        product_type_id = product_tmpl_id.product_type_id
                    # _logger.info("PRODUCT TYPE %s:%s" % (product_type_id, product_tmpl_id.display_name))
                    # product_qty = statistics.mean([x.product_qty for x in bom_line_ids])
                    product_qty = sum([x.product_qty for x in bom_line_ids])
                    bom_lines_ids.append((0, False, {
                        'product_tmpl_id': product_tmpl_id.id,
                        'product_type_id': product_type_id and product_type_id.id or False,
                        'product_uom_id': product_tmpl_id.uom_id.id,
                        'bom_line_ids': [(6, False, bom_line_ids.ids)],
                        'product_qty': product_qty,
                        'operation_ids': operation_ids,
                    }))
                project_bom_id = self.env['project.mrp.bom']. \
                    with_context(dict(self._context, block_by_import=True)).create({
                    'sequence': record.sequence,
                    'bom_id': record.id,
                    'routing_id': record.routing_id.id,
                    'product_tmpl_id': record.product_tmpl_id.id,
                    'product_id': record.product_id and record.product_id.id or False,
                    'code': record.code,
                    # 'type': 'normal',
                    'company_id': record.company_id.id,
                    'product_qty': record.product_qty,
                    'project_bom_line_ids': bom_lines_ids,
                })
                for opr_line in project_bom_id.project_bom_line_ids:
                    for operation in opr_line.operation_ids:
                        operation.project_bom_id = project_bom_id
                for line in bom_ids:
                    line.project_bom_id = project_bom_id
                    line.sequence = int(line.version.split('.')[0]) * 1000 + int(line.version.split('.')[1]) * 10
            # for project_bom_line in project_bom_id.project_bom_line_ids:
            #     for line_bom in project_bom_line.bom_line_ids:
            #         line_bom.project_bom_line_id = project_bom_line.id

    @api.multi
    def unlink(self):
        for record in self:
            if record.project_bom_id and record.project_bom_id.bom_id != record:
                bom_ids = record.project_bom_id.bom_ids.filtered(lambda r: r.id != record.id)
                if len(bom_ids.ids) >= 1:
                    record.project_bom_id.bom_id = bom_ids[-1]
        return super(MrpBom, self).unlink()

# class MrpBomLine(models.Model):
#     _inherit = 'mrp.bom.line'
#
#     project_bom_line_id = fields.Many2one('project.mrp.bom.line', 'Project Bom Line')
