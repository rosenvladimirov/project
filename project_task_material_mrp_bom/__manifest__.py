# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Project Task Material Mrp Bom',
    'summary': """
        Task ro create BOM for MRP""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/project',
    'depends': [
        'product',
        'project_task_material',
        'mrp',
        'web_widget_x2many_2d_matrix',
    ],
    'data': [
    ],
    'demo': [
    ],
}
