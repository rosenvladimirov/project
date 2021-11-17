# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def unlink(self):
        if self.tasks_count > 0:
            stage_ids = [l.product_id.stage_id and l.product_id.stage_id.id or l.product_id.product_tmpl_id.stage_id
                         and l.product_id.product_tmpl_id.stage_id.id for l in self.order_line
                         if l.product_id.stage_id or l.product_id.product_tmpl_id.stage_id]
            to_remove = self.env['project.task.type'].search([('id', 'in', stage_ids)])
            for line in to_remove:
                line.project_ids = line.project_ids - self.project_ids - self.project_project_id
        return super(SaleOrder, self).unlink()


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _timesheet_create_task_prepare_values(self):
        res = super(SaleOrderLine, self)._timesheet_create_task_prepare_values()
        if self.product_id.stage_id or self.product_id.product_tmpl_id.stage_id:
            project = self.env['project.project'].browse(res['project_id'])
            stage_id = self.product_id.stage_id
            if not stage_id:
                stage_id = self.product_id.product_tmpl_id.stage_id
            stage_id.project_ids |= project
            res.update({
                'stage_id': stage_id.id
            })
            _logger.info("RES %s:%s:%s" % (res, stage_id.project_ids, project))
        return res
