# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Project Mrp',
    'summary': """
        Develop BOM and manufacture technical documentations""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd., Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/project',
    'depends': [
        'mrp',
        'product',
        'project',
        'project_task_material',
        'mrp_bom_multi',
        'mrp_bom_multi_mgmt',
        'mrp_bom_component_menu',
        'inputmask_widget',
        'sale',
        'sale_product_set',
        'web_notify',
        'project_task_material_stock',
        'hr_timesheet',
    ],
    'data': [
        'security/mrp_bom_security.xml',
        'security/ir.model.access.csv',
        'views/project_mrp_bom_type_views.xml',
        'views/product_template_views.xml',
        'views/mrp_bom_view.xml',
        'views/mrp_routing_views.xml',
        'views/mrp_workorder_views.xml',
        'views/report_project_bom_views.xml',
        'views/hr_timesheet_views.xml',
        'report/mrp_production_templates.xml',
        'report/mrp_report_views_main.xml',
        # 'views/project_task_view.xml',
        'wizards/bom_manage_variant_view.xml',
        'wizards/bom_by_operation.xml',
        'wizards/purchase_prices.xml',
        'wizards/sale_order_create.xml',
        'views/project_mrp_bom_views.xml',
    ],
    'demo': [
    ],
}
