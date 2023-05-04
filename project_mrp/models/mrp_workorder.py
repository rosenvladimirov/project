# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging

from odoo import api, fields, models, _
from odoo.tools import plaintext2html

_logger = logging.getLogger(__name__)


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    task_id = fields.Many2one('project.task', 'Project Task')
    path = fields.Char('Path/Program', related='operation_id.path', store=True)
    timesheet_ids = fields.One2many('account.analytic.line', 'workorder_id', 'Timesheets')

    def _timesheet_create_task_prepare_values(self, employee_id=False, user_id=False):
        project = self.production_id._timesheet_find_project()
        planned_hours = self.duration_expected
        description = plaintext2html(self.name) if self.name else False
        if self.operation_id.note:
            description = plaintext2html(self.operation_id.note)
        return {
            'name': '%s-%s:%s' % (
            self.production_id.name or '', self.name and self.name.split('\n')[0] or self.product_id.name,
            self.operation_id.task_id and self.operation_id.task_id.name or ''),
            'planned_hours': planned_hours,
            'remaining_hours': planned_hours,
            'partner_id': self.production_id.partner_id.id,
            'description': description,
            'project_id': project.id,
            'workorder_id': self.id,
            'company_id': self.production_id.company_id.id,
            'employee_id': employee_id,
            'user_id': user_id,  # force non assigned task, as created as sudo()
        }

    @api.model
    def _post_record_production(self):
        res = super(MrpWorkorder, self)._post_record_production()
        if self.operation_id.task_id or self.task_id:
            task_id = self.task_id
            if not task_id:
                task_id = self.env['project.task'].sudo().create(self._timesheet_create_task_prepare_values())
                self.task_id = task_id
                # task_id = self.operation_id.task_id
            project = self.production_id._timesheet_find_project()
            if task_id.project_id != project:
                task_id.project_id = project
                if self.operation_id.task_type_id:
                    project.type_ids |= self.operation_id.task_type_id

            # start_time = self.production_id.mapped('finished_move_line_ids').sorted(lambda r: r.date)
            # if start_time:
            #     start_time = start_time[-1]
            # else:
            if self.date_start:
                start_time = fields.Datetime.from_string(self.date_start)
            else:
                start_time = fields.Datetime.now()
            start_time = self._context.get('start_time') or start_time
            if isinstance(start_time, str):
                start_time = fields.Datetime.from_string(start_time)
            end_time_old = self._context.get('end_time') or fields.Datetime.now()
            if isinstance(end_time_old, str):
                end_time_old = fields.Datetime.from_string(end_time_old)
            end_time = end_time_old
            time_duration_minutes = (end_time - start_time).total_seconds()
            time_duration = divmod(time_duration_minutes, 60)[0]
            # "%02d:%02d" % (divmod(time_duration, 60))
            self.timesheet_ids |= self.env['account.analytic.line'].sudo().create({
                'workorder_id': self.id,
                'employee_id': self.employee_id.id,
                'name': "%s%s" % (self.product_id.display_name,
                                  self.final_lot_id and ":%s" %
                                  self.final_lot_id.name or ''),
                'project_id': project.id,
                'task_id': task_id.id,
                'qty_processing': self.qty_producing,
                'unit_amount': divmod(time_duration, 60)[0] + 100/60/100 * divmod(time_duration, 60)[1],
                'date': start_time,
                'date_start': start_time,
                'unit_amount_minutes':
                    divmod(time_duration_minutes, 60)[0] + 100/60/100 * divmod(time_duration_minutes, 60)[1],
            })
            self.date_start = end_time_old
        return res

    # @api.onchange('employee_id')
    # @api.depends('task_id')
    # def onchange_employee_id(self):
    #     if self.employee_id and not self.task_id:
    #         values = self._timesheet_create_task_prepare_values_no()
    #         _logger.info("VALUES:%s %s" % (values, self.employee_id))
    #         task_id = self.env['project.task'].sudo().new(values)
    #         self.task_id = task_id
    #         if self.operation_id.task_type_id:
    #             self.task_id.project_id.type_ids |= self.operation_id.task_type_id

    # @api.model
    # def create(self, vals):
    #     res = super(MrpWorkorder, self).create(vals)
    #     if 'task_id' not in vals:
    #         task = self.env['project.task'].sudo().create(res._timesheet_create_task_prepare_values())
    #         res.task_id = task
    #     return res
    #

    @api.multi
    def write(self, vals):
        res = super(MrpWorkorder, self).write(vals)
        for record in self:
            if ('task_id' not in vals or not record.task_id) and ('employee_id' in vals and vals['employee_id']):
                task = self.env['project.task'].sudo().create(record._timesheet_create_task_prepare_values(user_id=self.env.user.id))
                task.employee_id = vals['employee_id']
                record.task_id = task
                if record.operation_id.task_type_id:
                    record.task_id.project_id.type_ids |= record.operation_id.task_type_id
        return res
