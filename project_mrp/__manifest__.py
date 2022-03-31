# Copyright 2022 2022
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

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
        'mrp_bom_multi',
        'mrp_bom_multi_mgmt',
        'mrp_bom_component_menu',
        'inputmask_widget',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/project_mrp_bom_type_views.xml',
        'views/project_mrp_bom_views.xml',
        'views/product_template_views.xml',
        'views/mrp_bom_view.xml',
        'views/report_project_bom_views.xml',
        'wizards/bom_manage_variant_view.xml',
    ],
    'demo': [
    ],
}
