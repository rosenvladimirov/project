# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
# from odoo.exceptions import UserError


class ProcurementRule(models.Model):
    _inherit = 'procurement.rule'

    @api.multi
    def _get_matching_bom(self, product_id, values):
        res = super(ProcurementRule, self)._get_matching_bom(product_id, values)
        for record in res:
            if record.state != 'assigned' and values.get('user_id'):
                user_id = self.env['res.users'].browse(values['user_id'])
                user_id.notify_warning(_('Using non approved BOM for %s') % product_id.display_name, sticky=True)
        return res
