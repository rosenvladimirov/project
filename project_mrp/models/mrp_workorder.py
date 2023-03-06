# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.tools import plaintext2html


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    task_id = fields.Many2one('project.task', 'Project Task')
    path = fields.Char('Path/Program', related='operation_id.path', store=True)
    timesheet_ids = fields.One2many('account.analytic.line', 'workorder_id', 'Timesheets')

    def _timesheet_create_task_prepare_values(self):
        self.ensure_one()
        project = self.production_id._timesheet_find_project()
        planned_hours = self.duration_expected
        return {
            'name': '%s-%s:%s' % (self.production_id.name or '', self.name.split('\n')[0] or self.product_id.name, self.operation_id.task_id.name),
            'planned_hours': planned_hours,
            'remaining_hours': planned_hours,
            'partner_id': self.production_id.partner_id.id,
            'description': plaintext2html(self.name) if self.name else False,
            'project_id': project.id,
            'workorder_id': self.id,
            'company_id': self.company_id.id,
            'email_from': self.order_id.partner_id.email,
            'user_id': False, # force non assigned task, as created as sudo()
        }

    @api.model
    def _post_record_production(self):
        res = super(MrpWorkorder, self)._post_record_production()
        project = self.production_id._timesheet_find_project()
        # start_time = self.production_id.mapped('finished_move_line_ids').sorted(lambda r: r.date)
        # if start_time:
        #     start_time = start_time[-1]
        # else:
        start_time = self._context.get('start_time') or self.date_start
        end_time_old = self._context.get('end_time') or fields.Datetime.now()
        end_time = fields.Datetime.from_string(end_time_old)
        time_duration = divmod((end_time - start_time).total_seconds(), 60)[0]
        self.timesheet_ids |= self.env['account.analytic.line'].create({
            'workorder_id': self.id,
            'employee_id': self.employee_id.id,
            'name': "%s%s" % (self.product_id.display_name, self.final_lot_id and ":%s" % self.final_lot_id.name or ''),
            'project_id': project.id,
            'unit_amount': "%02d:%02d" % (divmod(time_duration, 60))
        })
        self.date_start = end_time_old
        return res
