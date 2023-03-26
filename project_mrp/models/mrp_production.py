# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging

from odoo.tools import safe_eval

_logger = logging.getLogger(__name__)


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    @api.multi
    def _create_analytic_account(self, prefix=None):
        for prodcution in self:
            name = prodcution.name
            if prefix:
                name = prefix + ": " + prodcution.name
            analytic = self.env['account.analytic.account'].sudo().create({
                'name': name,
                'code': prodcution.origin,
                'company_id': prodcution.company_id.id,
                'partner_id': prodcution.partner_id and prodcution.partner_id.id or False
            })
            prodcution.analytic_account_id = analytic

    def _timesheet_find_project(self):
        self.ensure_one()
        Project = self.env['project.project'].sudo()
        # find the project corresponding to the analytic account of the sales order
        account = self.analytic_account_id
        if not account:
            self._create_analytic_account(prefix=self.product_id.default_code or None)
            account = self.analytic_account_id
        project = Project.search([('analytic_account_id', '=', account.id)], limit=1)
        if not project:
            project_name = '%s (%s)' % (account.name, self.origin) if self.origin else account.name
            project = Project.create({
                'name': project_name,
                'allow_timesheets': 'timesheet',
                'analytic_account_id': account.id,
            })
        return project

    @api.multi
    def action_view_project_ids(self):
        self.ensure_one()
        project_ids = self._timesheet_find_project()
        if len(project_ids) == 1:
            if self.env.user.has_group("hr_timesheet.group_hr_timesheet_user"):
                action = project_ids.action_view_timesheet_plan()
            else:
                action = self.env.ref("project.act_project_project_2_project_task_all").read()[0]
                action['context'] = safe_eval(action.get('context', '{}'), {'active_id': project_ids.id, 'active_ids': project_ids.ids})
        else:
            view_form_id = self.env.ref('project.edit_project').id
            view_kanban_id = self.env.ref('project.view_project_kanban').id
            action = {
                'type': 'ir.actions.act_window',
                'domain': [('id', 'in', self.project_ids.ids)],
                'views': [(view_kanban_id, 'kanban'), (view_form_id, 'form')],
                'view_mode': 'kanban,form',
                'name': _('Projects'),
                'res_model': 'project.project',
            }
        return action
