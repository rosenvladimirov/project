# Copyright 2016-2018 Tecnativa - Pedro M. Baeza
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models, fields, _

import logging

_logger = logging.getLogger(__name__)


class BomManageVariant(models.TransientModel):
    _inherit = 'bom.manage.variant'

    project_bom_line_id = fields.Many2one('project.mrp.bom.line', 'Project Bom Line')

    @api.multi
    def _post_update_transfer(self, total_bom_line_ids):
        super(BomManageVariant, self)._post_update_transfer(total_bom_line_ids)
        for record in self:
            if record.project_bom_line_id:
                _logger.info("BOMS %s::%s" % (record.project_bom_line_id, total_bom_line_ids))
                for line in record.project_bom_line_id:
                    line.bom_line_ids = [(6, False, total_bom_line_ids.ids)]
