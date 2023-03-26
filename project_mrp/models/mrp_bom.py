# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import statistics
from itertools import groupby

from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class MrpBom(models.Model):
    _inherit = 'mrp.bom'

    project_bom_id = fields.Many2one('project.mrp.bom', 'Project BOM')
    version = fields.Char('Version', default='1.0')
    copy_from_bom_id = fields.Many2one('mrp.bom', 'Copy from BOM')
    # product_type_id = fields.Many2one('project.product.types', related='product_tmpl_id.product_type_id')
    # sequence_product_type_id = fields.Many2one('project.product.types',
    #                                            related='product_tmpl_id.product_type_id.sequence')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('waiting', 'Waiting Another Operation'),
        ('confirmed', 'Waiting'),
        ('assigned', 'Approved'),
        ('cancel', 'Cancelled'),
    ], string='Status', default='draft',
        copy=False, index=True, readonly=False, track_visibility='onchange',
        help=" * Draft: not confirmed yet and will not be scheduled until confirmed.\n"
             " * Waiting Another Operation: waiting for another creator to make basic changes.\n"
             " * Waiting: To creates all changes before to mark approved.\n"
             " * Approve: Approve this bom from authorised peoples.\n"
             " * Cancelled: has been cancelled, can't be confirmed anymore.")

    @api.multi
    def sort_by_operation(self):
        super(MrpBom, self).sort_by_operation()
        for record in self:
            # _logger.info("SORT BEFORE %s" % record.bom_line_ids)
            if len(record.bom_line_ids.ids) > 0:
                for operation_id, group_line in groupby(record.bom_line_ids, lambda r: r.operation_id):
                    new_lines = list(group_line)
                    for line in new_lines:
                        if line.operation_id:
                            get_product_type_id = line.product_id.product_tmpl_id.categ_id.get_product_type_id()
                            if get_product_type_id.code:
                                minor_version = int(get_product_type_id.code.replace('.', ''))
                            else:
                                minor_version = 0
                            line.sequence = \
                                line.operation_id.sequence * 1000 + minor_version
                        else:
                            line.sequence = 999999999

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

    @api.onchange('sequence')
    def onchange_sequence(self):
        if self.sequence != 0 and self.state in ['waiting', 'assigned']:
            self.state = 'confirmed'

    @api.onchange('bom_line_ids')
    def onchange_bom_line_ids(self):
        if len(self.bom_line_ids.ids) > 0 and self.state == 'draft':
            self.state = 'waiting'

    @api.multi
    def action_approve(self):
        for record in self:
            record.state = 'assigned'

    @api.multi
    def action_confirmed(self):
        for record in self:
            record.state = 'confirmed'

    @api.multi
    def action_waiting(self):
        for record in self:
            record.state = 'waiting'

    @api.multi
    def action_cancel(self):
        for record in self:
            production_ids = self.env['mrp.production'].search([('bom_id', '=', record.id)])
            if production_ids:
                raise UserError(_('Not possible то cancel used in production Bom'))
            else:
                record.state = 'cancel'

    @api.multi
    def _export_to_project(self, mrp_project_ids):
        manufacture_route = self.env.ref('mrp.route_warehouse0_manufacture', raise_if_not_found=False)
        for record in self:
            bom_ids = record.product_tmpl_id.bom_ids.sorted(lambda r: r.sequence)
            project_bom_id = self.env['project.mrp.bom'].search([('product_tmpl_id', '=', record.product_tmpl_id.id)])
            if not project_bom_id:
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
                    # 'project_bom_line_ids': bom_lines_ids,
                })
                mrp_project_ids |= project_bom_id
                mrp_project_child_ids = self.env['project.mrp.bom']

                bom_lines_ids = []
                for product_tmpl_id, lines in groupby(
                    record.bom_line_ids.sorted(lambda r: r.product_id.product_tmpl_id.id),
                    lambda r: r.product_id.product_tmpl_id):
                    copy_lines = list(lines)
                    bom_line_ids = self.env['mrp.bom.line']
                    operation_ids = []
                    for bom_line in sorted(copy_lines, key=lambda r: r.operation_id.name and r.operation_id.name or ''):
                        if manufacture_route.id in bom_line.product_id.mapped('route_ids').ids:
                            bom = self.env['mrp.bom']._bom_find(product=bom_line.product_id,
                                                                company_id=record.company_id.id)
                            if not bom:
                                bom = self.env['mrp.bom']._bom_find(product_tmpl=bom_line.product_id.product_tmpl_id,
                                                                    company_id=record.company_id.id)

                            mrp_project_child_ids |= bom._export_to_project(mrp_project_ids)
                        bom_line_ids |= bom_line
                        if bom_line.operation_id:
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
                    if not product_type_id:
                        raise UserError(_("The product template %s not have definitions for type") % product_tmpl_id.name)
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
                # project place
                project_bom_id.with_context(dict(self._context, block_by_import=True)).write({
                    'project_bom_line_ids': bom_lines_ids,
                    # 'parent_ids': [(6, False, mrp_project_ids.ids)],
                    # 'child_ids': [(6, False, mrp_project_child_ids.ids)],
                })
                if len((mrp_project_ids - project_bom_id).ids) > 0:
                    project_bom_id.with_context(dict(self._context, block_by_import=True)).write({
                        'parent_ids': [(6, False, (mrp_project_ids - project_bom_id).ids)],
                    })
                # if len(mrp_project_child_ids.ids) > 0:
                #     project_bom_id.with_context(dict(self._context, block_by_import=True)).write({
                #         'child_ids': [(6, False, mrp_project_child_ids.ids)],
                #     })

                for opr_line in project_bom_id.project_bom_line_ids:
                    for operation in opr_line.operation_ids:
                        operation.project_bom_id = project_bom_id
                for line in bom_ids:
                    line.project_bom_id = project_bom_id
                    line.sequence = int(line.version.split('.')[0]) * 1000 + int(line.version.split('.')[1]) * 10
            # for project_bom_line in project_bom_id.project_bom_line_ids:
            #     for line_bom in project_bom_line.bom_line_ids:
            #         line_bom.project_bom_line_id = project_bom_line.id
        return mrp_project_ids

    @api.multi
    def export_to_project(self):
        mrp_project_ids = self.env['project.mrp.bom']
        self._export_to_project(mrp_project_ids)

    @api.multi
    def unlink(self):
        for record in self:
            if record.project_bom_id and record.project_bom_id.bom_id != record:
                bom_ids = record.project_bom_id.bom_ids.filtered(lambda r: r.id != record.id)
                if len(bom_ids.ids) >= 1:
                    record.project_bom_id.bom_id = bom_ids[-1]
        return super(MrpBom, self).unlink()


class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    product_id = fields.Many2one(track_visibility='onchange')
