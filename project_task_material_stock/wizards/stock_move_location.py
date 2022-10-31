# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging

_logger = logging.getLogger(__name__)


class StockMoveLocationWizard(models.TransientModel):
    _inherit = "wiz.stock.move.location"

    task_ids = fields.Many2many('project.task', string='Project tasks')

    @api.model
    def default_get(self, fields_list):
        res = super(StockMoveLocationWizard, self).default_get(fields_list)
        # _logger.info("CONTEXT %s" % self._context)
        if self._context.get('task_ids'):
            task_ids = self.env['project.task'].browse(self._context['task_ids'])

            warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.env.user.company_id.id)],
                                                           limit=1)
            picking_type_id = self.env['stock.picking.type'].search([
                ('code', '=', 'internal'), ('warehouse_id', '=', warehouse.id)
            ], limit=1).id
            res.update({
                'task_ids': [(6, False, task_ids.ids)],
                'picking_type_id': picking_type_id,
                'origin_location_id': warehouse.lot_stock_id.id,
            })
            # _logger.info("TEASK %s" % task_ids.material_ids)
            for record in task_ids:
                res.update({
                    'destination_location_id': record.location_source_id.id,
                    'stock_move_location_line_ids': [(0, False, {
                        'product_id': move.product_id.id,
                        'move_quantity': move.quantity,
                        'max_quantity': move.quantity,
                        'origin_location_id': warehouse.lot_stock_id.id,
                        'destination_location_id': record.location_source_id.id,
                        # 'lot_id': move.lot_id.id,
                        'product_uom_id': move.product_uom_id.id,
                        'custom': False,
                    }) for move in record.material_ids]
                })
        _logger.info("RES %s" % res)
        return res

    def _create_picking(self):
        res = super(StockMoveLocationWizard, self)._create_picking()
        if self.task_ids:
            res.task_ids = [(6, False, self.task_ids.ids)]
        return res
